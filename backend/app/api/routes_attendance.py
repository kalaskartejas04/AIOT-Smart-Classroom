from datetime import date, datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.security import mask_phone_number
from backend.app.models.models import Student, Attendance, Call
from backend.app.schemas.schemas import (
    AttendanceMarkRequest,
    AttendanceRecordResponse,
    ConfirmAndContactRequest,
    ConfirmAndContactResponse,
    VoiceCommandRequest,
    VoiceCommandResponse,
    SendAbsenceSMSRequest,
    SendSMSResponse
)
from backend.app.services.attendance_service import AttendanceService
from backend.app.services.ai_voice_service import AIVoiceService
from backend.app.core.config import settings

router = APIRouter(prefix="/api/attendance", tags=["Attendance"])

@router.get("", response_model=List[AttendanceRecordResponse])
def get_attendance_records(
    target_date: Optional[str] = Query(None, description="Date in YYYY-MM-DD format"),
    db: Session = Depends(get_db)
):
    req_date = date.today()
    if target_date:
        try:
            req_date = datetime.strptime(target_date, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format, use YYYY-MM-DD")

    students = db.query(Student).filter(Student.active_status == True).order_by(Student.roll_number).all()
    results = []

    for s in students:
        att = db.query(Attendance).filter(
            Attendance.student_id == s.student_id,
            Attendance.date == req_date
        ).first()

        call = db.query(Call).filter(
            Call.student_id == s.student_id,
            Call.created_at >= datetime.combine(req_date, datetime.min.time())
        ).first()

        # Status mapping
        att_status = att.status if att else "PRESENT"
        marked_at = att.marked_at if att else datetime.utcnow()
        marked_by = att.marked_by if att else "DEFAULT"
        att_id = att.attendance_id if att else 0

        parent_call = "Not Called" if att_status == "ABSENT" else "—"
        conv_status = "—"
        reason_cat = "—"
        teacher_status = "No"

        if call:
            c_st = call.call_status.lower()
            if c_st in ["not_called", "queued"]:
                parent_call = "Queued" if c_st == "queued" else "Not Called"
                conv_status = "Not Responded"
            elif c_st in ["initiated", "ringing", "calling"]:
                parent_call = "Ringing..."
                conv_status = "Not Responded"
            elif c_st in ["in-progress"]:
                parent_call = "In Progress"
                conv_status = getattr(call, "parent_response", "In Progress")
            elif c_st in ["completed", "call_completed"]:
                parent_call = "Completed"
            elif c_st == "busy":
                parent_call = "Busy"
                conv_status = "Not Responded"
            elif c_st in ["no-answer", "no_response"]:
                parent_call = f"No Answer (x{call.retry_count})" if call.retry_count > 1 else "No Answer"
                conv_status = "Not Responded"
            elif c_st == "failed":
                parent_call = "Failed"
                conv_status = "Not Responded"
            elif c_st == "canceled":
                parent_call = "Canceled"
                conv_status = "Not Responded"
            else:
                parent_call = call.call_status.replace("_", " ").title()

            # Parent response mapping
            p_resp = getattr(call, "parent_response", None)
            if p_resp and p_resp != "Not Responded":
                conv_status = p_resp
            elif getattr(call, "teacher_requested", False) or (call.transfers and len(call.transfers) > 0):
                conv_status = "Responded - Teacher Requested"
            elif call.reason and call.reason.reason_status == "GIVEN":
                conv_status = "Responded - Reason Given"
            elif call.answered_at or call.call_status == "RESPONDED_NOT_TALKED":
                conv_status = "Answered - No Response"

            # Absence reason category
            if getattr(call, "absence_reason", None):
                reason_cat = call.absence_reason
            elif call.reason and call.reason.category:
                reason_cat = call.reason.category.capitalize()
            elif conv_status == "Answered - No Response":
                reason_cat = "Not Provided"

            # Teacher transfer status
            t_status = getattr(call, "teacher_transfer_status", "none").lower()
            if t_status in ["completed", "connected"]:
                teacher_status = "Connected"
            elif t_status in ["initiated", "connecting"]:
                teacher_status = "Connecting"
            elif t_status in ["unavailable", "no-answer", "busy", "failed"]:
                teacher_status = "Unavailable"
            elif getattr(call, "teacher_requested", False):
                teacher_status = "Yes"
            else:
                teacher_status = "No"

        results.append(AttendanceRecordResponse(
            attendance_id=att_id,
            student_id=s.student_id,
            roll_number=s.roll_number,
            student_name=s.student_name,
            date=req_date,
            status=att_status,
            marked_at=marked_at,
            marked_by=marked_by,
            parent_call_status=parent_call,
            conversation_status=conv_status,
            reason_category=reason_cat,
            teacher_escalated=teacher_status
        ))

    return results

@router.post("/mark")
def mark_attendance(req: AttendanceMarkRequest, db: Session = Depends(get_db)):
    t_date = date.today()
    if req.date_str:
        try:
            t_date = datetime.strptime(req.date_str, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format")

    records = AttendanceService.mark_attendance(
        db=db,
        roll_numbers=req.roll_numbers,
        status=req.status.upper(),
        target_date=t_date,
        marked_by=req.marked_by
    )
    return {
        "success": True,
        "count": len(records),
        "status": req.status.upper(),
        "message": f"Successfully marked {len(records)} students as {req.status.upper()}."
    }

@router.post("/voice-parse", response_model=VoiceCommandResponse)
def parse_voice_command(req: VoiceCommandRequest, db: Session = Depends(get_db)):
    """
    Parses teacher's voice input from web or ESP32 mic.
    Supports English, Hindi, and Marathi.
    """
    rolls, status, detected_lang = AIVoiceService.parse_attendance_voice_command(req.command_text)
    if not rolls:
        return VoiceCommandResponse(
            raw_command=req.command_text,
            identified_roll_numbers=[],
            status=status,
            detected_language=detected_lang,
            message="Could not identify any valid roll numbers. Please repeat."
        )

    # Automatically mark attendance (staged, awaiting confirmation)
    AttendanceService.mark_attendance(
        db=db,
        roll_numbers=rolls,
        status=status,
        marked_by="VOICE_ESP32"
    )

    rolls_str = ", ".join(str(r) for r in rolls)
    return VoiceCommandResponse(
        raw_command=req.command_text,
        identified_roll_numbers=rolls,
        status=status,
        detected_language=detected_lang,
        message=f"Identified Roll Number(s) {rolls_str} as {status}. Waiting for confirmation."
    )

@router.post("/confirm-and-contact", response_model=ConfirmAndContactResponse)
async def confirm_and_contact(req: ConfirmAndContactRequest, db: Session = Depends(get_db)):
    """
    Teacher clicks [ CONFIRM & CONTACT PARENTS ].
    Enqueues absent students and initiates telephony calls.
    """
    t_date = date.today()
    if req.date_str:
        try:
            t_date = datetime.strptime(req.date_str, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format")

    calls = await AttendanceService.confirm_and_contact_parents(
        db=db,
        target_date=t_date,
        roll_numbers=req.roll_numbers
    )

    telephony_mode = getattr(settings, "TWILIO_MODE", "mock")

    initiated_students = []
    for c in calls:
        s = c.student
        initiated_students.append({
            "call_id": c.call_id,
            "call_sid": c.call_sid,
            "student_id": s.student_id if s else None,
            "student_name": s.student_name if s else "Student",
            "roll_number": s.roll_number if s else None,
            "parent_phone": mask_phone_number(c.parent_phone),
            "call_status": c.call_status or "initiated",
            "language": c.language or "Marathi"
        })

    first_student = initiated_students[0] if initiated_students else None
    
    if first_student:
        msg = (
            f"{len(calls)} parent call initiated.\n\n"
            f"Student: {first_student['student_name']}\n"
            f"Roll: {first_student['roll_number']}\n"
            f"Phone: {first_student['parent_phone']}\n\n"
            f"Call Status: Initiated\n\n"
            f"The system will update the status when the parent answers."
        )
    else:
        msg = f"{len(calls)} parent call initiated. The system will update the status when the parent answers."

    return {
        "success": True,
        "mode": telephony_mode,
        "title": "Parent Contact Initiated",
        "calls_enqueued": len(calls),
        "initiated_students": initiated_students,
        "first_student": first_student,
        "call_status": first_student["call_status"] if first_student else "initiated",
        "message": msg
    }

@router.post("/send-absence-sms", response_model=SendSMSResponse)
async def send_absence_sms(req: SendAbsenceSMSRequest, db: Session = Depends(get_db)):
    """
    Sends an official absence notification SMS to a parent via Twilio SMS API.
    Defaults to Roll 59: Pratik Kadam (+919137421436).
    """
    res = AttendanceService.send_absence_sms(
        db=db,
        roll_number=req.roll_number,
        student_name=req.student_name,
        to_phone=req.to_phone,
        sign_off=req.sign_off or "Prof. Madhuri Desai Madam",
        custom_message=req.custom_message
    )

    try:
        from backend.app.websocket.connection_manager import manager
        await manager.broadcast_call_event("sms_notification_sent", {
            "roll_number": req.roll_number,
            "to": res.get("to"),
            "status": res.get("status"),
            "message_sid": res.get("message_sid"),
            "body": res.get("body"),
            "timestamp": datetime.utcnow().isoformat()
        })
    except Exception:
        pass

    return SendSMSResponse(
        success=res.get("success", False),
        mode=res.get("mode", "real"),
        status=res.get("status", "unknown"),
        message=res.get("message", ""),
        message_sid=res.get("message_sid"),
        to=res.get("to"),
        from_phone=res.get("from"),
        body=res.get("body"),
        error=res.get("error"),
        error_code=res.get("error_code")
    )
