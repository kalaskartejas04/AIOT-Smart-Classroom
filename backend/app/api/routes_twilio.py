from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Request, Depends, Response
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.models.models import Call, TeacherTransfer, AbsenceReason, CallTranscript, Student
from backend.app.services.twilio_service import TwilioService
from backend.app.services.ai_voice_service import AIVoiceService
from backend.app.websocket.connection_manager import manager
from backend.app.core.config import settings, is_teacher_transfer_enabled
from backend.app.schemas.schemas import SendSMSRequest, SendAbsenceSMSRequest, SendSMSResponse
import logging

logger = logging.getLogger("smart_classroom.twilio_webhook")

router = APIRouter(prefix="/api/twilio", tags=["Twilio Webhooks"])

def find_call_record(db: Session, call_id: Optional[str], call_sid: Optional[str], phone: Optional[str]) -> Optional[Call]:
    call = None
    if call_sid:
        call = db.query(Call).filter(Call.call_sid == call_sid).first()
    if not call and call_id:
        call = db.query(Call).filter(Call.call_id == call_id).first()
    if not call and call_sid:
        call = db.query(Call).filter(Call.call_id == call_sid).first()
    if not call and phone:
        clean = "".join(c for c in phone if c.isdigit())
        if len(clean) >= 10:
            last10 = clean[-10:]
            call = db.query(Call).filter(Call.parent_phone.like(f"%{last10}")).order_by(Call.created_at.desc()).first()
        else:
            call = db.query(Call).filter(Call.parent_phone == phone).order_by(Call.created_at.desc()).first()
    return call

async def get_request_data(request: Request) -> dict:
    data = {}
    try:
        if request.method == "POST":
            form = await request.form()
            data.update(dict(form))
    except Exception:
        pass
    for k, v in request.query_params.items():
        if k not in data:
            data[k] = v
    return data

@router.api_route("", methods=["GET", "POST"])
@router.api_route("/", methods=["GET", "POST"])
@router.api_route("/voice", methods=["GET", "POST"])
@router.api_route("/voice/", methods=["GET", "POST"])
async def handle_twilio_voice(request: Request, db: Session = Depends(get_db)):
    """
    Step 1 — Initial Call Webhook:
    Returns polite, natural announcement in parent's language (Marathi / Hindi / English).
    Never speaks any technical terms, URLs, or webhooks.
    """
    try:
        data = await get_request_data(request)
        call_sid = data.get("CallSid")
        to_phone = data.get("To")
        call_id = request.query_params.get("call_id") or data.get("call_id")
        lang = request.query_params.get("lang") or data.get("lang", "mr")
        roll_param = request.query_params.get("roll") or data.get("roll")

        logger.info(f"[TWILIO VOICE WEBHOOK HIT] CallSid: {call_sid} | Path: /api/twilio/voice | Method: {request.method} | CallId: {call_id} | To: {to_phone} | Lang: {lang}")

        call = find_call_record(db, call_id, call_sid, to_phone)
        student_name = "Student"
        roll_num = None
        if call and call.student:
            student_name = call.student.student_name
            lang = call.student.preferred_language or lang
            roll_num = call.student.roll_number
        elif request.query_params.get("name"):
            student_name = request.query_params.get("name")
        
        if not roll_num and roll_param and str(roll_param).isdigit():
            roll_num = int(roll_param)
            if student_name == "Student":
                st = db.query(Student).filter(Student.roll_number == roll_num).first()
                if st:
                    student_name = st.student_name
                    lang = st.preferred_language or lang

        if call:
            call.call_sid = call_sid or call.call_sid
            call.started_at = call.started_at or datetime.utcnow()
            call.answered_at = datetime.utcnow()
            call.call_status = "in-progress"
            call.parent_response = "Not Responded"

            # Record AI greeting in transcript
            t = CallTranscript(
                call_id=call.call_id,
                speaker="AI",
                text=f"Initial Call Greeting: Absence announcement for {student_name} and reason request."
            )
            db.add(t)
            db.commit()

            # Broadcast live call status
            await manager.broadcast_call_event("call_status_update", {
                "call_id": call.call_id,
                "call_sid": call.call_sid,
                "student_id": call.student_id,
                "roll_number": call.student.roll_number if call.student else (roll_num or 0),
                "student_name": student_name,
                "parent_name": call.student.parent_name if call.student else "",
                "language": lang,
                "call_status": "in-progress",
                "parent_response": "Not Responded",
                "duration": 0,
                "retry_count": call.retry_count,
                "message": f"Call answered. Natural AI announcement playing for {student_name}.",
                "timestamp": datetime.utcnow().isoformat()
            })

        active_call_id = call.call_id if call else (call_id or call_sid or "")
        twiml = TwilioService.build_step1_initial_twiml(
            student_name=student_name,
            target_date=datetime.utcnow().date(),
            language=lang,
            call_id=active_call_id,
            roll_number=roll_num
        )
        logger.info(f"[RETURNING INITIAL TWIML] CallSid: {call_sid} | Length: {len(twiml)} bytes | Content-Type: text/xml")
        return Response(content=twiml, media_type="text/xml", headers={"Content-Type": "text/xml; charset=utf-8"})

    except Exception as e:
        logger.exception(f"[TWILIO WEBHOOK ERROR] in /voice: {str(e)}")
        twiml = TwilioService.build_fallback_apology_twiml(language="mr")
        return Response(content=twiml, media_type="text/xml", headers={"Content-Type": "text/xml; charset=utf-8"})

@router.api_route("/parent-reason", methods=["GET", "POST"])
@router.api_route("/parent-reason/", methods=["GET", "POST"])
async def handle_parent_reason(request: Request, db: Session = Depends(get_db)):
    """
    Step 2 — Capture Parent Absence Reason:
    Understands spoken speech in Marathi, Hindi, or English.
    Stores verbatim transcript and structured category, then asks Step 3 (Teacher Transfer Prompt).
    """
    try:
        data = await get_request_data(request)
        call_sid = data.get("CallSid")
        speech_result = data.get("SpeechResult")
        digits = data.get("Digits")
        to_phone = data.get("To")
        call_id = request.query_params.get("call_id") or data.get("call_id")
        lang = request.query_params.get("lang") or data.get("lang", "mr")

        logger.info(f"[TWILIO SPEECH WEBHOOK HIT] CallSid: {call_sid} | Path: /api/twilio/parent-reason | Method: {request.method} | SpeechResult: '{speech_result}' | Digits: {digits}")

        call = find_call_record(db, call_id, call_sid, to_phone)
        active_call_id = call.call_id if call else (call_id or call_sid or "")

        if speech_result or digits:
            # 1. Process parent speech
            spoken_text = speech_result or f"Pressed DTMF {digits}"
            classification = AIVoiceService.classify_absence_reason(speech_result or spoken_text, language=lang)
            category = classification.get("category", "OTHER")
            ai_summary = classification.get("AI_summary", f"Parent reported: {spoken_text}")
            confidence = classification.get("confidence", 0.95)

            closing_student_name = (call.student.student_name if (call and call.student) else "") or request.query_params.get("name") or data.get("name") or ""
            logger.info(f"[REASON SAVED] Student: {closing_student_name or 'Student'} | Category: {category} | Summary: {ai_summary}")

            if call:
                call.call_status = "in-progress"
                call.parent_response = "Responded - Reason Given"
                call.absence_reason = category.capitalize()

                # Record transcript
                transcript = CallTranscript(
                    call_id=call.call_id,
                    speaker="PARENT",
                    text=spoken_text
                )
                db.add(transcript)

                # Record or update reason
                reason = db.query(AbsenceReason).filter(AbsenceReason.call_id == call.call_id).first()
                if not reason:
                    reason = AbsenceReason(
                        call_id=call.call_id,
                        reason_status="GIVEN",
                        category=category,
                        original_parent_response=spoken_text,
                        original_language=lang,
                        AI_summary=ai_summary,
                        confidence=confidence
                    )
                    db.add(reason)
                else:
                    reason.reason_status = "GIVEN"
                    reason.category = category
                    reason.original_parent_response = spoken_text
                    reason.AI_summary = ai_summary
                    reason.confidence = confidence

                db.commit()

                # Broadcast reason extracted
                await manager.broadcast_call_event("call_reason_extracted", {
                    "call_id": call.call_id,
                    "roll_number": call.student.roll_number if call.student else 0,
                    "category": category,
                    "original_text": spoken_text,
                    "summary": ai_summary
                })

                await manager.broadcast_call_event("call_status_update", {
                    "call_id": call.call_id,
                    "student_id": call.student_id,
                    "roll_number": call.student.roll_number if call.student else 0,
                    "student_name": call.student.student_name if call.student else "",
                    "parent_name": call.student.parent_name if call.student else "",
                    "language": lang,
                    "call_status": "in-progress",
                    "parent_response": "Responded - Reason Given",
                    "absence_reason": category.capitalize(),
                    "duration": call.duration,
                    "retry_count": call.retry_count,
                    "message": f"Reason recorded: {category}",
                    "timestamp": datetime.utcnow().isoformat()
                })

            if call:
                t_closing = CallTranscript(
                    call_id=call.call_id,
                    speaker="AI",
                    text=f"Closing Confirmation: Absence reason recorded for {closing_student_name or 'student'}."
                )
                db.add(t_closing)
                db.commit()

            if is_teacher_transfer_enabled():
                # Step 3 TwiML: Prompt for teacher transfer
                twiml = TwilioService.build_step3_teacher_prompt_twiml(language=lang, call_id=active_call_id)
            else:
                # Direct polite closing message and hangup (no teacher transfer prompt)
                twiml = TwilioService.build_clean_closing_twiml(language=lang, student_name=closing_student_name)
            logger.info(f"[RETURNING CLOSING TWIML] CallSid: {call_sid} | Length: {len(twiml)} bytes | Content-Type: text/xml")
            return Response(content=twiml, media_type="text/xml", headers={"Content-Type": "text/xml; charset=utf-8"})

        else:
            # Parent was silent / no speech input detected
            if call:
                call.call_status = "in-progress"
                call.parent_response = "Answered - No Response"
                call.absence_reason = "Not Provided"
                transcript = CallTranscript(
                    call_id=call.call_id,
                    speaker="SYSTEM",
                    text="Call answered by parent, but no verbal reason provided."
                )
                db.add(transcript)
                db.commit()

                await manager.broadcast_call_event("call_status_update", {
                    "call_id": call.call_id,
                    "student_id": call.student_id,
                    "roll_number": call.student.roll_number if call.student else 0,
                    "student_name": call.student.student_name if call.student else "",
                    "parent_name": call.student.parent_name if call.student else "",
                    "language": lang,
                    "call_status": "in-progress",
                    "parent_response": "Answered - No Response",
                    "duration": call.duration,
                    "retry_count": call.retry_count,
                    "message": "Answered - No reason provided",
                    "timestamp": datetime.utcnow().isoformat()
                })

            lang_name, say_lang, _ = TwilioService.resolve_lang(lang)
            if lang_name == "Marathi":
                silence_msg = "कोणताही प्रतिसाद मिळाला नाही. नोंद अद्ययावत केली आहे. धन्यवाद."
            elif lang_name == "Hindi":
                silence_msg = "कोई प्रतिक्रिया नहीं मिली। रिकॉर्ड अपडेट कर दिया गया है। धन्यवाद।"
            else:
                silence_msg = "No response received. The attendance record has been updated. Thank you."

            voice = TwilioService.get_voice_for_lang(lang)
            twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say voice="{voice}" language="{say_lang}">{silence_msg}</Say>
    <Hangup/>
</Response>"""
            return Response(content=twiml, media_type="text/xml", headers={"Content-Type": "text/xml; charset=utf-8"})

    except Exception as e:
        logger.exception(f"[TWILIO WEBHOOK ERROR] in /parent-reason: {str(e)}")
        twiml = TwilioService.build_fallback_apology_twiml(language="mr")
        return Response(content=twiml, media_type="text/xml", headers={"Content-Type": "text/xml; charset=utf-8"})

@router.api_route("/teacher-prompt", methods=["GET", "POST"])
async def handle_teacher_prompt_response(request: Request, db: Session = Depends(get_db)):
    """
    Step 3 — Class Teacher Transfer Decision:
    Option A (No / नाही / 2) -> Polite goodbye, call ends naturally.
    Option B (Yes / हो / 1 / teacher) -> Speaks connection message and dials Class Teacher Prof. Madhuri Desai.
    """
    try:
        data = await get_request_data(request)
        call_sid = data.get("CallSid")
        speech_result = data.get("SpeechResult")
        digits = data.get("Digits")
        to_phone = data.get("To")
        call_id = request.query_params.get("call_id") or data.get("call_id")
        lang = request.query_params.get("lang") or data.get("lang", "mr")

        logger.info(f"[TWILIO WEBHOOK] Teacher transfer decision. CallSid: {call_sid}, Speech: '{speech_result}', Digits: {digits}")

        # Server-side safety guard: If teacher transfer is disabled, return clean closing TwiML immediately
        if not is_teacher_transfer_enabled():
            logger.info("[TWILIO WEBHOOK] /teacher-prompt accessed while TEACHER_TRANSFER_ENABLED is False. Returning clean closing.")
            twiml = TwilioService.build_clean_closing_twiml(language=lang)
            return Response(content=twiml, media_type="application/xml")

        call = find_call_record(db, call_id, call_sid, to_phone)
        active_call_id = call.call_id if call else (call_id or call_sid or "")

        is_affirmative = AIVoiceService.is_teacher_transfer_affirmative(speech_result, digits)
        is_negative = AIVoiceService.is_teacher_transfer_negative(speech_result, digits)

        if is_affirmative and not is_negative:
            # Option B — Parent wants to connect with Class Teacher
            if call:
                call.call_status = "in-progress"
                call.parent_response = "Responded - Teacher Requested"
                call.teacher_requested = True
                call.teacher_transfer_status = "initiated"

                transcript = CallTranscript(
                    call_id=call.call_id,
                    speaker="PARENT",
                    text=f"Requested to speak with Class Teacher ({speech_result or digits or 'Yes'})."
                )
                db.add(transcript)

                transfer = db.query(TeacherTransfer).filter(TeacherTransfer.call_id == call.call_id).first()
                if not transfer:
                    transfer = TeacherTransfer(
                        call_id=call.call_id,
                        teacher_id=1,
                        transfer_status="CONNECTING"
                    )
                    db.add(transfer)
                else:
                    transfer.transfer_status = "CONNECTING"

                db.commit()

                await manager.broadcast_call_event("call_status_update", {
                    "call_id": call.call_id,
                    "student_id": call.student_id,
                    "roll_number": call.student.roll_number if call.student else 0,
                    "student_name": call.student.student_name if call.student else "",
                    "parent_name": call.student.parent_name if call.student else "",
                    "language": lang,
                    "call_status": "in-progress",
                    "parent_response": "Responded - Teacher Requested",
                    "teacher_requested": True,
                    "teacher_transfer_status": "initiated",
                    "duration": call.duration,
                    "retry_count": call.retry_count,
                    "message": "Teacher transfer requested by parent. Connecting...",
                    "timestamp": datetime.utcnow().isoformat()
                })

            twiml = TwilioService.build_teacher_connecting_dial_twiml(
                teacher_phone=settings.CLASS_TEACHER_PHONE,
                language=lang,
                call_id=active_call_id,
                from_number=settings.TWILIO_PHONE_NUMBER
            )
            return Response(content=twiml, media_type="application/xml")

        else:
            # Option A — Parent declined teacher transfer or finished
            if call:
                call.teacher_requested = False
                call.teacher_transfer_status = "none"
                transcript = CallTranscript(
                    call_id=call.call_id,
                    speaker="PARENT",
                    text=f"Declined teacher transfer ({speech_result or digits or 'No'})."
                )
                db.add(transcript)
                db.commit()

            twiml = TwilioService.build_step3_negative_twiml(language=lang)
            return Response(content=twiml, media_type="application/xml")

    except Exception as e:
        logger.exception(f"[TWILIO WEBHOOK ERROR] in /teacher-prompt: {str(e)}")
        twiml = TwilioService.build_fallback_apology_twiml(language="mr")
        return Response(content=twiml, media_type="application/xml")

@router.api_route("/teacher-status", methods=["GET", "POST"])
async def handle_teacher_dial_status(request: Request, db: Session = Depends(get_db)):
    """
    Teacher Dial outcome:
    If teacher answered -> CONNECTED.
    If teacher was busy/unanswered -> Speaks polite notice and marks UNAVAILABLE.
    """
    try:
        data = await get_request_data(request)
        call_sid = data.get("CallSid") or data.get("DialCallSid")
        dial_status = data.get("DialCallStatus", "").lower()
        call_id = request.query_params.get("call_id") or data.get("call_id")
        lang = request.query_params.get("lang") or data.get("lang", "mr")

        logger.info(f"[TWILIO WEBHOOK] Teacher Dial Status for {call_sid}: {dial_status}")

        call = find_call_record(db, call_id, call_sid, None)
        if call:
            call.call_sid = call_sid or call.call_sid
            if call.transfers:
                tr = call.transfers[0]
                if dial_status in ["completed", "answered", "in-progress"]:
                    tr.transfer_status = "CONNECTED"
                    tr.connected_at = datetime.utcnow()
                    call.teacher_transfer_status = "completed"
                else:
                    tr.transfer_status = "UNAVAILABLE"
                    call.teacher_transfer_status = dial_status or "no-answer"
            else:
                call.teacher_transfer_status = "completed" if dial_status in ["completed", "answered", "in-progress"] else (dial_status or "no-answer")
            db.commit()

            await manager.broadcast_call_event("call_status_update", {
                "call_id": call.call_id,
                "student_id": call.student_id,
                "roll_number": call.student.roll_number if call.student else 0,
                "student_name": call.student.student_name if call.student else "",
                "parent_name": call.student.parent_name if call.student else "",
                "language": lang,
                "call_status": call.call_status,
                "teacher_transfer_status": call.teacher_transfer_status,
                "duration": call.duration,
                "retry_count": call.retry_count,
                "message": f"Teacher transfer outcome: {call.teacher_transfer_status}",
                "timestamp": datetime.utcnow().isoformat()
            })

        if dial_status not in ["completed", "answered", "in-progress"]:
            twiml = TwilioService.build_teacher_unavailable_twiml(language=lang)
            return Response(content=twiml, media_type="application/xml")

        return Response(content="<Response><Hangup/></Response>", media_type="application/xml")

    except Exception as e:
        logger.exception(f"[TWILIO WEBHOOK ERROR] in /teacher-status: {str(e)}")
        twiml = TwilioService.build_fallback_apology_twiml(language="mr")
        return Response(content=twiml, media_type="application/xml")

@router.api_route("/call-status", methods=["GET", "POST"])
async def handle_call_status(request: Request, db: Session = Depends(get_db)):
    """
    StatusCallback webhook from Twilio reporting call lifecycle events:
    queued, initiated, ringing, in-progress, completed, busy, no-answer, failed, canceled.
    """
    try:
        data = await get_request_data(request)
        parsed = TwilioService.parse_call_status_webhook(data)
        call_sid = parsed.get("call_sid")
        mapped_status = parsed.get("mapped_status")
        duration = parsed.get("duration", 0)
        call_id = request.query_params.get("call_id") or data.get("call_id")
        raw_status = parsed.get("raw_status")

        logger.info(f"[TWILIO STATUS CALLBACK] CallSid: {call_sid} | CallId: {call_id} | Status: {raw_status} | Duration: {duration}s | Mapped: {mapped_status}")

        call = find_call_record(db, call_id, call_sid, data.get("To"))
        if call:
            call.call_sid = call_sid or call.call_sid
            call.duration = max(call.duration, duration)
            if raw_status == "completed":
                call.ended_at = datetime.utcnow()
                call.call_status = "completed"
            elif raw_status in ["busy", "no-answer", "failed", "canceled"]:
                call.ended_at = datetime.utcnow()
                call.call_status = raw_status
            elif raw_status in ["in-progress", "ringing", "queued", "initiated"]:
                call.call_status = raw_status

            db.commit()

            await manager.broadcast_call_event("call_status_update", {
                "call_id": call.call_id,
                "student_id": call.student_id,
                "roll_number": call.student.roll_number if call.student else 0,
                "student_name": call.student.student_name if call.student else "",
                "parent_name": call.student.parent_name if call.student else "",
                "language": call.language,
                "call_status": call.call_status,
                "duration": call.duration,
                "retry_count": call.retry_count,
                "message": f"Telephony event: {raw_status}",
                "timestamp": datetime.utcnow().isoformat()
            })

        return {"status": "received", "mapped_status": mapped_status}

    except Exception as e:
        logger.exception(f"[TWILIO WEBHOOK ERROR] in /call-status: {str(e)}")
        return {"status": "error", "message": "Logged"}

@router.post("/send-sms", response_model=SendSMSResponse)
async def send_sms(req: SendSMSRequest, db: Session = Depends(get_db)):
    """
    Sends an arbitrary SMS message using Twilio SMS API.
    """
    res = TwilioService.send_sms(
        to_phone=req.to_phone,
        message_body=req.message_body,
        from_number=req.from_number
    )

    try:
        await manager.broadcast_call_event("sms_notification_sent", {
            "to": res.get("to"),
            "status": res.get("status"),
            "message_sid": res.get("message_sid"),
            "body": req.message_body,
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

@router.post("/send-absence-sms", response_model=SendSMSResponse)
async def send_absence_sms(req: SendAbsenceSMSRequest, db: Session = Depends(get_db)):
    """
    Sends an official absence notification SMS to a parent via Twilio SMS API.
    Defaults to Roll 59: Pratik Kadam (+919137421436).
    """
    from backend.app.services.attendance_service import AttendanceService
    res = AttendanceService.send_absence_sms(
        db=db,
        roll_number=req.roll_number,
        student_name=req.student_name,
        to_phone=req.to_phone,
        sign_off=req.sign_off or "Prof. Madhuri Desai Madam",
        custom_message=req.custom_message
    )

    try:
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
