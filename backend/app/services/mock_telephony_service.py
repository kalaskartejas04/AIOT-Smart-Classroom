import asyncio
from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from backend.app.models.models import (
    Call, CallTranscript, AbsenceReason, TeacherTransfer, Student, Teacher
)
from backend.app.services.ai_voice_service import AIVoiceService
from backend.app.services.iot_service import IoTService
from backend.app.websocket.connection_manager import manager
from backend.app.core.config import settings
import logging

logger = logging.getLogger("smart_classroom.mock_telephony")

class MockTelephonyService:
    """
    High-Fidelity Mock Telephony Simulation Engine.
    Simulates realistic call progression across the exact 10 call statuses with real-time WebSocket events.
    """

    @classmethod
    async def simulate_call_workflow(
        cls,
        db_factory,
        call_id: str,
        scenario: str = "RESPONDED_REASON_GIVEN",
        language: str = "English",
        custom_reason_category: str = "HEALTH",
        parent_raw_speech: Optional[str] = None,
        request_teacher: bool = False,
        transfer_result: str = "CONNECTED"  # CONNECTED or UNAVAILABLE
    ):
        """
        Executes an asynchronous, realistic step-by-step mock call lifecycle.
        Updates DB and broadcasts WebSocket events at every status transition.
        """
        db: Session = db_factory()
        try:
            call = db.query(Call).filter(Call.call_id == call_id).first()
            if not call:
                logger.error(f"Call {call_id} not found for simulation")
                return

            student = call.student
            teacher = db.query(Teacher).first()
            if not teacher:
                teacher = Teacher(
                    teacher_name=settings.CLASS_TEACHER_NAME,
                    phone_number=settings.CLASS_TEACHER_PHONE,
                    subject=settings.CLASS_TEACHER_SUBJECT,
                    class_name=settings.CLASS_TEACHER_CLASS,
                    division=settings.CLASS_TEACHER_DIVISION
                )
                db.add(teacher)
                db.commit()

            # -------------------------------------------------------------
            # STEP 1: NOT_CALLED -> CALLING
            # -------------------------------------------------------------
            call.call_status = "CALLING"
            call.started_at = datetime.utcnow()
            db.commit()

            await cls._broadcast_call_update(call, "Call initiated, phone ringing...")
            await IoTService.update_oled_and_status(
                db=db,
                status="CALLING_PARENT",
                line3=f"Calling Parent...",
                line4=f"Roll {student.roll_number}",
                operation=f"Calling {student.parent_name}",
                green_led=True,
                red_led=True
            )
            await asyncio.sleep(2)

            # -------------------------------------------------------------
            # BRANCH A: NO_RESPONSE SCENARIO (with retry loop)
            # -------------------------------------------------------------
            if scenario == "NO_RESPONSE":
                max_retries = settings.MAX_CALL_RETRIES
                for attempt in range(1, max_retries + 1):
                    call.call_status = "CALLING"
                    call.retry_count = attempt
                    db.commit()
                    await cls._broadcast_call_update(
                        call, f"Calling attempt {attempt}/{max_retries}... Ringing..."
                    )
                    await asyncio.sleep(2)

                    call.call_status = "NO_RESPONSE"
                    db.commit()
                    await cls._broadcast_call_update(
                        call, f"Attempt {attempt} failed: No answer / Line busy."
                    )
                    if attempt < max_retries:
                        await asyncio.sleep(settings.RETRY_DELAY_SECONDS)

                # Final state after max retries: NO_RESPONSE, duration: 0, no reason created
                call.ended_at = datetime.utcnow()
                call.duration = 0
                db.commit()
                await cls._broadcast_call_update(call, "Final Status: Parent could not be reached (NO_RESPONSE).")
                await IoTService.update_oled_and_status(
                    db=db,
                    status="READY",
                    line3="NO RESPONSE",
                    line4=f"Roll {student.roll_number}",
                    operation="Call ended: No response",
                    green_led=True,
                    red_led=False
                )
                return

            # -------------------------------------------------------------
            # STEP 2: PARENT ANSWERS CALL
            # -------------------------------------------------------------
            call.answered_at = datetime.utcnow()
            dialogues = AIVoiceService.get_multilingual_dialogue_templates(
                language=language,
                student_name=student.student_name,
                roll_no=student.roll_number
            )

            # AI Greeting transcript
            t1 = CallTranscript(
                call_id=call.call_id,
                speaker="AI",
                text=dialogues["greeting"],
                timestamp=datetime.utcnow()
            )
            db.add(t1)
            db.commit()
            await cls._broadcast_call_update(call, "Parent answered. AI greeting delivered.")
            await asyncio.sleep(2)

            # -------------------------------------------------------------
            # BRANCH B: RESPONDED_NOT_TALKED SCENARIO
            # -------------------------------------------------------------
            if scenario == "RESPONDED_NOT_TALKED":
                t2 = CallTranscript(
                    call_id=call.call_id,
                    speaker="Parent",
                    text="Hello? ... [Silence / Disconnected]",
                    timestamp=datetime.utcnow()
                )
                db.add(t2)
                call.call_status = "RESPONDED_NOT_TALKED"
                call.ended_at = datetime.utcnow()
                call.duration = 12

                # Create Absence Reason with reason_status = NOT_PROVIDED and category = NULL
                reason_rec = AbsenceReason(
                    call_id=call.call_id,
                    reason_status="NOT_PROVIDED",
                    category=None,
                    original_parent_response="Hello? ... [Silence / Disconnected]",
                    original_language=language,
                    AI_summary="Parent answered but disconnected before providing a reason.",
                    confidence=0.85
                )
                db.add(reason_rec)
                db.commit()

                await cls._broadcast_call_update(call, "Parent answered but hung up. Classified as RESPONDED_NOT_TALKED.")
                await IoTService.update_oled_and_status(
                    db=db,
                    status="READY",
                    line3="RESPONDED-NOT TALKED",
                    line4=f"Roll {student.roll_number}",
                    operation="Parent answered, no reason given",
                    green_led=True,
                    red_led=False
                )
                return

            # -------------------------------------------------------------
            # BRANCH C: RESPONDED_REASON_GIVEN / TEACHER ESCALATION
            # -------------------------------------------------------------
            if not parent_raw_speech:
                if language.lower() == "marathi":
                    parent_raw_speech = "त्याला काल रात्रीपासून ताप आहे म्हणून तो आज कॉलेजला आला नाही."
                elif language.lower() == "hindi":
                    parent_raw_speech = "उसे बुखार है इसलिए वह आज कॉलेज नहीं आ सका।"
                else:
                    parent_raw_speech = "He has fever since last night so he could not attend college."

            t2 = CallTranscript(
                call_id=call.call_id,
                speaker="Parent",
                text=parent_raw_speech,
                timestamp=datetime.utcnow()
            )
            db.add(t2)

            # Classify reason using NLP engine
            extracted = AIVoiceService.classify_absence_reason(parent_raw_speech, language)
            if custom_reason_category:
                extracted["category"] = custom_reason_category

            reason_rec = AbsenceReason(
                call_id=call.call_id,
                reason_status="GIVEN",
                category=extracted["category"],
                original_parent_response=extracted["original_parent_response"],
                original_language=extracted["original_language"],
                AI_summary=extracted["AI_summary"],
                confidence=extracted["confidence"]
            )
            db.add(reason_rec)
            call.call_status = "RESPONDED_REASON_GIVEN"
            db.commit()

            await cls._broadcast_call_update(call, f"Absence reason recorded: Category = {extracted['category']}")
            await asyncio.sleep(2)

            # AI Acknowledges reason
            t3 = CallTranscript(
                call_id=call.call_id,
                speaker="AI",
                text=dialogues["reason_ack"],
                timestamp=datetime.utcnow()
            )
            db.add(t3)
            db.commit()
            await asyncio.sleep(2)

            # -------------------------------------------------------------
            # TEACHER ESCALATION CHECK
            # -------------------------------------------------------------
            if request_teacher and getattr(settings, "TEACHER_TRANSFER_ENABLED", False):
                parent_teacher_speech = (
                    "मला माधुरी देशाई मॅडमशी बोलायचं आहे." if language.lower() == "marathi" else
                    "मुझे क्लास टीचर माधुरी मैम से बात करनी है।" if language.lower() == "hindi" else
                    "I want to speak with class teacher Madhuri Desai Mam."
                )
                t4 = CallTranscript(
                    call_id=call.call_id,
                    speaker="Parent",
                    text=parent_teacher_speech,
                    timestamp=datetime.utcnow()
                )
                db.add(t4)
                call.call_status = "RESPONDED_TEACHER_REQUESTED"

                transfer_rec = TeacherTransfer(
                    call_id=call.call_id,
                    teacher_id=teacher.teacher_id,
                    requested_at=datetime.utcnow(),
                    transfer_status="PENDING"
                )
                db.add(transfer_rec)
                db.commit()

                await cls._broadcast_call_update(call, "Parent requested transfer to Madhuri Desai Mam.")
                await asyncio.sleep(2)

                # AI confirms transfer
                t5 = CallTranscript(
                    call_id=call.call_id,
                    speaker="AI",
                    text=dialogues["transfer_confirm"],
                    timestamp=datetime.utcnow()
                )
                db.add(t5)
                call.call_status = "TEACHER_CONNECTING"
                transfer_rec.transfer_status = "CONNECTING"
                db.commit()

                await cls._broadcast_call_update(call, "Telephony bridging to Madhuri Desai Mam (TEACHER_CONNECTING)...")
                await IoTService.update_oled_and_status(
                    db=db,
                    status="PROCESSING",
                    line3="TEACHER CONNECTING",
                    line4="Madhuri Desai Mam",
                    operation="Bridging parent to teacher",
                    green_led=True,
                    red_led=True
                )
                await asyncio.sleep(3)

                # Provider Confirmation
                if transfer_result == "CONNECTED":
                    call.call_status = "TEACHER_CONNECTED"
                    transfer_rec.transfer_status = "CONNECTED"
                    transfer_rec.connected_at = datetime.utcnow()
                    db.commit()

                    t6 = CallTranscript(
                        call_id=call.call_id,
                        speaker="System",
                        text="Telephony provider confirmed: Parent connected to Madhuri Desai Mam.",
                        timestamp=datetime.utcnow()
                    )
                    db.add(t6)
                    db.commit()

                    await cls._broadcast_call_update(call, "Transfer confirmed: TEACHER_CONNECTED.")
                    await IoTService.update_oled_and_status(
                        db=db,
                        status="CALLING_PARENT",
                        line3="TEACHER CONNECTED",
                        line4="Madhuri Desai Mam",
                        operation="Parent in call with teacher",
                        green_led=True,
                        red_led=False
                    )
                    await asyncio.sleep(4)
                else:
                    call.call_status = "TEACHER_UNAVAILABLE"
                    transfer_rec.transfer_status = "UNAVAILABLE"
                    db.commit()
                    await cls._broadcast_call_update(call, "Teacher unavailable. Transfer failed.")
                    await asyncio.sleep(2)

            # -------------------------------------------------------------
            # STEP FINAL: CALL_COMPLETED
            # -------------------------------------------------------------
            call.call_status = "CALL_COMPLETED"
            call.ended_at = datetime.utcnow()
            call.duration = max(35, int((call.ended_at - call.started_at).total_seconds()))
            db.commit()

            await cls._broadcast_call_update(call, "Call workflow finished (CALL_COMPLETED).")
            await IoTService.update_oled_and_status(
                db=db,
                status="READY",
                line3="CALL COMPLETED",
                line4=f"Roll {student.roll_number}",
                operation="Call workflow finished",
                green_led=True,
                red_led=False
            )

        except Exception as e:
            logger.exception(f"Error in mock telephony simulation: {e}")
        finally:
            db.close()

    @classmethod
    async def _broadcast_call_update(cls, call: Call, message: str):
        payload = {
            "call_id": call.call_id,
            "student_id": call.student_id,
            "roll_number": call.student.roll_number,
            "student_name": call.student.student_name,
            "parent_name": call.student.parent_name,
            "language": call.language,
            "call_status": call.call_status,
            "duration": call.duration,
            "retry_count": call.retry_count,
            "message": message,
            "timestamp": datetime.utcnow().isoformat()
        }
        await manager.broadcast_call_event("call_status_update", payload)
