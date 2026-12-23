from datetime import datetime
from fastapi import APIRouter, Request, Depends, Response
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.models.models import Call, TeacherTransfer
from backend.app.services.exotel_service import ExotelService
from backend.app.websocket.connection_manager import manager
import logging

logger = logging.getLogger("smart_classroom.exotel_webhook")

router = APIRouter(prefix="/api/exotel", tags=["Exotel Webhooks"])

@router.post("/webhook")
async def handle_exotel_webhook(request: Request, db: Session = Depends(get_db)):
    """
    Main webhook entry point for Exotel Applet flow.
    """
    form_data = await request.form()
    logger.info(f"Received Exotel Webhook event: {dict(form_data)}")
    return Response(content="<Response><Say>AIoT Classroom Assistant</Say></Response>", media_type="application/xml")

@router.post("/call-status")
async def handle_call_status(request: Request, db: Session = Depends(get_db)):
    """
    Webhook callback from Exotel reporting call lifecycle events.
    Source of truth for call progression in real Exotel mode.
    """
    form_data = await request.form()
    parsed = ExotelService.parse_call_status_webhook(dict(form_data))
    call_sid = parsed.get("call_sid")
    mapped_status = parsed.get("mapped_status")
    duration = parsed.get("duration", 0)

    logger.info(f"Exotel call status update for {call_sid}: {mapped_status} (duration: {duration}s)")

    # Find matching call by custom field or call_sid
    call = db.query(Call).filter(Call.call_id == call_sid).first()
    if call:
        call.call_status = mapped_status
        call.duration = duration
        if mapped_status == "CALL_COMPLETED":
            call.ended_at = datetime.utcnow()
        db.commit()

        # Broadcast live update
        await manager.broadcast_call_event("call_status_update", {
            "call_id": call.call_id,
            "student_id": call.student_id,
            "roll_number": call.student.roll_number,
            "student_name": call.student.student_name,
            "parent_name": call.student.parent_name,
            "language": call.language,
            "call_status": call.call_status,
            "duration": call.duration,
            "retry_count": call.retry_count,
            "message": f"Telephony provider status update: {mapped_status}",
            "timestamp": datetime.utcnow().isoformat()
        })

    return {"status": "received", "mapped_status": mapped_status}

@router.post("/transfer-status")
async def handle_transfer_status(request: Request, db: Session = Depends(get_db)):
    """
    Webhook callback confirming teacher transfer outcome.
    Only updates to TEACHER_CONNECTED when Exotel explicitly confirms connection.
    """
    form_data = await request.form()
    logger.info(f"Received Exotel Teacher Transfer webhook: {dict(form_data)}")
    
    call_sid = form_data.get("CallSid") or form_data.get("Sid")
    transfer_state = form_data.get("Status", "").lower()

    call = db.query(Call).filter(Call.call_id == call_sid).first()
    if call and call.transfers:
        tr = call.transfers[0]
        if transfer_state in ["completed", "in-progress", "connected"]:
            tr.transfer_status = "CONNECTED"
            tr.connected_at = datetime.utcnow()
            call.call_status = "TEACHER_CONNECTED"
        else:
            tr.transfer_status = "UNAVAILABLE"
            call.call_status = "TEACHER_UNAVAILABLE"
        db.commit()

        await manager.broadcast_call_event("call_status_update", {
            "call_id": call.call_id,
            "student_id": call.student_id,
            "roll_number": call.student.roll_number,
            "student_name": call.student.student_name,
            "parent_name": call.student.parent_name,
            "language": call.language,
            "call_status": call.call_status,
            "duration": call.duration,
            "retry_count": call.retry_count,
            "message": f"Telephony transfer confirmed: {tr.transfer_status}",
            "timestamp": datetime.utcnow().isoformat()
        })

    return {"status": "transfer_updated"}
