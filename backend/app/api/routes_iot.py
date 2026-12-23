from datetime import datetime, date
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.models.models import IoTDevice, Attendance
from backend.app.schemas.schemas import (
    IoTHeartbeatRequest,
    IoTCommandRequest,
    IoTStatusResponse,
    VoiceCommandRequest
)
from backend.app.services.iot_service import IoTService
from backend.app.services.attendance_service import AttendanceService
from backend.app.services.ai_voice_service import AIVoiceService
import logging

logger = logging.getLogger("smart_classroom.iot_api")

router = APIRouter(prefix="/api/iot", tags=["IoT Hardware"])

@router.get("/status", response_model=IoTStatusResponse)
def get_iot_device_status(db: Session = Depends(get_db)):
    device = IoTService.get_or_create_device(db)
    today = date.today()
    absent_count = db.query(Attendance).filter(
        Attendance.date == today,
        Attendance.status == "ABSENT"
    ).count()

    return IoTStatusResponse(
        device_id=device.device_id,
        status=device.status,
        wifi_status=device.wifi_status,
        ip_address=device.ip_address,
        last_seen=device.last_seen,
        current_operation=device.current_operation,
        device_health=device.device_health,
        absent_count=absent_count,
        oled_lines=[
            device.oled_line1,
            device.oled_line2,
            device.oled_line3,
            device.oled_line4
        ]
    )

@router.post("/heartbeat")
def record_heartbeat(req: IoTHeartbeatRequest, db: Session = Depends(get_db)):
    device = IoTService.update_heartbeat(
        db=db,
        device_id=req.device_id,
        wifi_status=req.wifi_status,
        ip_address=req.ip_address or "192.168.1.105"
    )
    return {"status": "ok", "timestamp": device.last_seen.isoformat()}

@router.post("/command")
async def execute_iot_button_command(req: IoTCommandRequest, db: Session = Depends(get_db)):
    """
    Handles hardware button triggers:
    - BUTTON 1: PTT_RECORD (voice input trigger)
    - BUTTON 2: CONFIRM_CALLS (Confirm Attendance & Contact Parents)
    - BUTTON 3: CANCEL_CALLS (Emergency stop / Cancel operation)
    """
    action = req.action.upper()
    logger.info(f"Hardware button command triggered: {action}")

    if action == "CONFIRM_CALLS":
        calls = await AttendanceService.confirm_and_contact_parents(db)
        await IoTService.update_oled_and_status(
            db=db,
            status="CALLING_PARENT",
            line3="CALLING PARENTS",
            line4=f"Queue: {len(calls)} calls",
            operation=f"Contacting parents ({len(calls)} calls)",
            green_led=True,
            red_led=True
        )
        return {"success": True, "action": action, "calls_enqueued": len(calls)}

    elif action == "CANCEL_CALLS":
        await IoTService.update_oled_and_status(
            db=db,
            status="READY",
            line3="CALLS CANCELLED",
            line4="System Ready",
            operation="Emergency Stop executed",
            green_led=True,
            red_led=False
        )
        return {"success": True, "action": action, "message": "Calling queue cancelled."}

    elif action == "PTT_RECORD":
        # Put OLED in listening mode
        await IoTService.update_oled_and_status(
            db=db,
            status="PROCESSING",
            line3="LISTENING...",
            line4="Speak Roll Number",
            operation="Listening to microphone",
            green_led=True,
            red_led=True
        )
        return {"success": True, "action": action, "message": "Listening for voice input."}

    else:
        return {"success": False, "error": f"Unknown action: {action}"}

@router.post("/audio-command")
async def handle_iot_audio_command(request: Request, db: Session = Depends(get_db)):
    """
    Direct Audio Stream Endpoint for ESP32-S3 with INMP441 I2S Microphone:
    Receives raw WAV / PCM binary audio stream from ESP32-S3,
    transcribes speech (English / Marathi / Hindi), and executes:
    1. Single or multi-student absence marking (e.g., '59 absent', 'Roll 59 absent', '59 गैरहजर')
    2. Automation start trigger (e.g., 'start calling', 'start automation', 'कॉल सुरू करा')
    """
    try:
        audio_bytes = await request.body()
        if not audio_bytes or len(audio_bytes) < 44:
            return {"success": False, "error": "No valid audio received"}

        logger.info(f"[IOT AUDIO] Received {len(audio_bytes)} bytes audio from ESP32-S3")
        transcript, detected_lang = AIVoiceService.transcribe_audio_data(audio_bytes)
        logger.info(f"[IOT AUDIO TRANSCRIPT] '{transcript}' (Language: {detected_lang})")

        if not transcript or not transcript.strip():
            return {
                "success": False,
                "action": "UNKNOWN",
                "transcript": "",
                "message": "Could not understand audio. Please speak clearly.",
                "oled_lines": ["NAVSAHYADRI AIML", "VOICE UNRECOGNIZED", "Please repeat...", "Ready"]
            }

        # Check for Start Calling / Automation Voice Trigger
        if AIVoiceService.is_start_calling_command(transcript):
            calls = await AttendanceService.confirm_and_contact_parents(db)
            today_absent_count = db.query(Attendance).filter(
                Attendance.date == date.today(),
                Attendance.status == "ABSENT"
            ).count()

            await IoTService.update_oled_and_status(
                db=db,
                status="CALLING_PARENT",
                line3="CALLING PARENTS",
                line4=f"Queue: {len(calls)} calls",
                operation=f"Automation started ({len(calls)} calls queued)",
                green_led=True,
                red_led=True
            )

            return {
                "success": True,
                "action": "START_AUTOMATION",
                "transcript": transcript,
                "calls_enqueued": len(calls),
                "total_absent": today_absent_count,
                "message": f"Automation started. Dialing {len(calls)} absent student parents.",
                "oled_lines": ["NAVSAHYADRI AIML", "CALLING PARENTS", f"Queue: {len(calls)} Calls", "Calling Active"]
            }

        # Otherwise, parse attendance marking command
        rolls, status, lang = AIVoiceService.parse_attendance_voice_command(transcript)
        if rolls:
            AttendanceService.mark_attendance(
                db=db,
                roll_numbers=rolls,
                status=status,
                marked_by="VOICE_ESP32_INMP441"
            )

            today_absent_count = db.query(Attendance).filter(
                Attendance.date == date.today(),
                Attendance.status == "ABSENT"
            ).count()

            rolls_str = ", ".join(str(r) for r in rolls)
            await IoTService.update_oled_and_status(
                db=db,
                status="READY",
                line3=f"Roll {rolls_str} {status}",
                line4=f"Total Absent: {today_absent_count}",
                operation=f"Voice marked Roll {rolls_str} as {status}",
                green_led=True,
                red_led=(status == "ABSENT")
            )

            return {
                "success": True,
                "action": "ATTENDANCE_MARKED",
                "transcript": transcript,
                "roll_numbers": rolls,
                "status": status,
                "total_absent": today_absent_count,
                "message": f"Roll {rolls_str} marked as {status}.",
                "oled_lines": ["NAVSAHYADRI AIML", f"Roll {rolls_str} {status}", f"Total Absent: {today_absent_count}", "Press B2: Call"]
            }
        else:
            return {
                "success": False,
                "action": "NO_ROLL_FOUND",
                "transcript": transcript,
                "message": f"Recognized: '{transcript}', but no roll numbers found.",
                "oled_lines": ["NAVSAHYADRI AIML", f"'{transcript[:16]}'", "No Roll Found", "Repeat command"]
            }

    except Exception as e:
        logger.exception(f"[IOT AUDIO ERROR] {e}")
        return {"success": False, "error": str(e)}
