import asyncio
from datetime import datetime, date
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from backend.app.models.models import Student, Attendance, Call
from backend.app.services.ai_voice_service import AIVoiceService
from backend.app.services.iot_service import IoTService
from backend.app.services.telephony_service import TelephonyService
from backend.app.services.mock_telephony_service import MockTelephonyService
from backend.app.services.twilio_service import TwilioService
from backend.app.services.exotel_service import ExotelService
from backend.app.core.database import SessionLocal
from backend.app.core.config import settings
import logging

logger = logging.getLogger("smart_classroom.attendance")

class AttendanceService:
    @staticmethod
    def mark_attendance(
        db: Session,
        roll_numbers: List[int],
        status: str = "ABSENT",
        target_date: Optional[date] = None,
        marked_by: str = "TEACHER_DASHBOARD",
        class_name: Optional[str] = None,
        division: Optional[str] = None
    ) -> List[Attendance]:
        """
        Marks attendance for specified roll numbers.
        Method A (Dashboard) / Method B (Single Voice) / Method C (Multi Voice).
        Does NOT initiate parent calls automatically until confirmed.
        """
        if not target_date:
            target_date = date.today()

        marked_records = []
        for roll in roll_numbers:
            query = db.query(Student).filter(Student.roll_number == roll)
            if class_name:
                query = query.filter(Student.class_name == class_name)
            if division:
                query = query.filter(Student.division == division)
            student = query.first()

            if not student:
                # Direct fallback by roll number across class variations (e.g. 'TE' vs 'TE AIML')
                student = db.query(Student).filter(Student.roll_number == roll).first()

            if not student:
                logger.warning(f"Student with Roll {roll} not found")
                continue

            # Check if record already exists for today
            record = db.query(Attendance).filter(
                Attendance.student_id == student.student_id,
                Attendance.date == target_date
            ).first()

            if record:
                record.status = status
                record.marked_at = datetime.utcnow()
                record.marked_by = marked_by
            else:
                record = Attendance(
                    student_id=student.student_id,
                    date=target_date,
                    status=status,
                    marked_at=datetime.utcnow(),
                    marked_by=marked_by
                )
                db.add(record)

            marked_records.append(record)

        db.commit()

        # Update IoT OLED with new absent count
        today_absent_count = db.query(Attendance).filter(
            Attendance.date == target_date,
            Attendance.status == "ABSENT"
        ).count()

        line3, line4 = IoTService.format_oled_absent_display(roll_numbers)
        # Non-blocking OLED update if event loop is running
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(
                IoTService.update_oled_and_status(
                    db=db,
                    status="PROCESSING" if status == "ABSENT" else "READY",
                    line3=line3,
                    line4=f"Total Absent: {today_absent_count}",
                    operation=f"Marked {len(roll_numbers)} as {status}",
                    green_led=True,
                    red_led=(status == "ABSENT")
                )
            )
        except RuntimeError:
            pass

        return marked_records

    @staticmethod
    async def confirm_and_contact_parents(
        db: Session,
        target_date: Optional[date] = None,
        roll_numbers: Optional[List[int]] = None
    ) -> List[Call]:
        """
        Teacher confirms absent list: [ CONFIRM & CONTACT PARENTS ].
        Enqueues and initiates calls for all confirmed absent students.
        """
        if not target_date:
            target_date = date.today()

        query = db.query(Attendance).filter(
            Attendance.date == target_date,
            Attendance.status == "ABSENT"
        )
        if roll_numbers:
            query = query.join(Student).filter(Student.roll_number.in_(roll_numbers))

        absent_records = query.all()
        created_calls = []

        for att in absent_records:
            student = att.student
            # Check for any actively running in-flight call for this student today
            active_call = db.query(Call).filter(
                Call.student_id == student.student_id,
                Call.created_at >= datetime.combine(target_date, datetime.min.time()),
                Call.call_status.in_(["queued", "initiated", "ringing", "in-progress", "CALLING"])
            ).first()

            if active_call:
                created_calls.append(active_call)
            else:
                # Count past completed/attempted calls today to set retry_count
                past_calls_count = db.query(Call).filter(
                    Call.student_id == student.student_id,
                    Call.created_at >= datetime.combine(target_date, datetime.min.time())
                ).count()

                new_call = Call(
                    student_id=student.student_id,
                    parent_phone=student.parent_phone,
                    language=student.preferred_language or "Marathi",
                    call_status="queued",
                    attendance_status="ABSENT",
                    attendance_date=target_date,
                    retry_count=past_calls_count
                )
                db.add(new_call)
                db.commit()
                db.refresh(new_call)
                created_calls.append(new_call)

        # Trigger calling process via unified TelephonyService gateway
        for call in created_calls:
            if call.call_status in ["NOT_CALLED", "queued", "CALLING"]:
                res = TelephonyService.initiate_parent_call(
                    parent_phone=call.parent_phone,
                    student_name=call.student.student_name if call.student else "Student",
                    language=call.language or "Marathi",
                    call_id=call.call_id,
                    roll_number=call.student.roll_number if call.student else None
                )
                if res.get("success"):
                    sid = res.get("call_sid")
                    if sid:
                        call.call_sid = sid
                    call.call_status = res.get("status") or "initiated"
                    call.started_at = datetime.utcnow()
                    db.commit()

                    # Broadcast live WebSocket status immediately
                    try:
                        from backend.app.websocket.connection_manager import manager
                        from backend.app.core.security import mask_phone_number
                        await manager.broadcast_call_event("call_status_update", {
                            "call_id": call.call_id,
                            "call_sid": call.call_sid,
                            "student_id": call.student_id,
                            "roll_number": call.student.roll_number if call.student else 0,
                            "student_name": call.student.student_name if call.student else "Student",
                            "parent_name": call.student.parent_name if call.student else "",
                            "parent_phone": mask_phone_number(call.parent_phone),
                            "language": call.language,
                            "call_status": call.call_status,
                            "parent_response": "Not Responded",
                            "duration": 0,
                            "retry_count": call.retry_count,
                            "message": f"Parent call initiated for {call.student.student_name if call.student else 'student'}. Dialing...",
                            "timestamp": datetime.utcnow().isoformat()
                        })
                    except Exception as ws_err:
                        logger.warning(f"Could not broadcast call_status_update: {ws_err}")
                else:
                    # Explicit failure handling (Section 13)
                    call.call_status = "failed"
                    call.ended_at = datetime.utcnow()
                    db.commit()

        return created_calls

    @staticmethod
    def send_absence_sms(
        db: Session,
        roll_number: int = 59,
        student_name: Optional[str] = None,
        to_phone: Optional[str] = None,
        sign_off: str = "Prof. Madhuri Desai Madam",
        custom_message: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Sends an official absence notification SMS to a parent via Twilio.
        Defaults to Roll 59: Pratik Kadam (+919137421436).
        """
        student = db.query(Student).filter(Student.roll_number == roll_number).first()

        resolved_name = student_name
        if not resolved_name:
            if student:
                parts = student.student_name.strip().split()
                if len(parts) >= 2:
                    resolved_name = f"{parts[1].capitalize()} {parts[0].capitalize()}"
                else:
                    resolved_name = student.student_name.title()
            else:
                resolved_name = "Pratik Kadam" if roll_number == 59 else f"Student (Roll {roll_number})"

        resolved_phone = to_phone
        if not resolved_phone:
            if student and student.parent_phone:
                resolved_phone = student.parent_phone
            else:
                resolved_phone = "+919137421436" if roll_number == 59 else "+919137421436"

        res = TwilioService.send_absence_sms(
            to_phone=resolved_phone,
            student_name=resolved_name,
            roll_number=roll_number,
            sign_off=sign_off,
            custom_message=custom_message
        )

        # Log audit entry
        try:
            from backend.app.models.models import AuditLog
            audit = AuditLog(
                actor="Teacher / Twilio SMS Service",
                action="SMS_ABSENCE_NOTIFICATION",
                details=(
                    f"Roll: {roll_number}, Student: {resolved_name}, Recipient: {resolved_phone}, "
                    f"Success: {res.get('success')}, SID: {res.get('message_sid', 'N/A')}, "
                    f"Message: {res.get('body', '')}"
                )
            )
            db.add(audit)
            db.commit()
        except Exception as e:
            logger.warning(f"Could not record AuditLog for SMS: {e}")

        return res
