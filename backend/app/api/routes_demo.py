import asyncio
from datetime import datetime, date
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from backend.app.core.database import get_db, SessionLocal
from backend.app.models.models import Student, Attendance, Call, CallTranscript, AbsenceReason, TeacherTransfer
from backend.app.schemas.schemas import DemoScenarioRequest
from backend.app.services.mock_telephony_service import MockTelephonyService
from backend.app.services.attendance_service import AttendanceService
from backend.app.services.iot_service import IoTService
from backend.app.core.config import settings
import logging

logger = logging.getLogger("smart_classroom.demo")

router = APIRouter(prefix="/api/demo", tags=["Demo Simulation"])

@router.post("/run")
async def run_demo_scenario(req: DemoScenarioRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """
    Triggers simulated demo scenarios (Scenarios 1-4 or Custom).
    Runs asynchronously and streams live updates via WebSockets.
    """
    roll = req.roll_number or 24
    scenario = req.call_outcome or "RESPONDED_REASON_GIVEN"
    language = req.language or "English"
    category = req.reason_category or "HEALTH"
    raw_speech = req.parent_raw_speech
    teacher_req = req.teacher_requested if req.teacher_requested is not None else False
    transfer_res = req.transfer_result or "CONNECTED"

    # Pre-configured Scenarios
    if req.scenario_id == "scenario_1":
        # Swarupa Chavare (Roll 24) - Marathi - Health Reason - Teacher Transfer Connected
        roll = 24
        language = "Marathi"
        scenario = "RESPONDED_REASON_GIVEN"
        category = "HEALTH"
        raw_speech = "त्याला ताप आहे म्हणून तो आज कॉलेजला आला नाही."
        teacher_req = True
        transfer_res = "CONNECTED"

    elif req.scenario_id == "scenario_2":
        # Siddhi Deshmukh (Roll 31) - English - No Response with Retries
        roll = 31
        language = "English"
        scenario = "NO_RESPONSE"
        category = None
        raw_speech = None
        teacher_req = False

    elif req.scenario_id == "scenario_3":
        # Prem Ghole (Roll 42) - English - Responded Not Talked
        roll = 42
        language = "English"
        scenario = "RESPONDED_NOT_TALKED"
        category = None
        raw_speech = "Hello? ... [Silent / Disconnected]"
        teacher_req = False

    elif req.scenario_id == "scenario_4":
        # Akshita Gundedwad (Roll 45) - Hindi - Family Reason
        roll = 45
        language = "Hindi"
        scenario = "RESPONDED_REASON_GIVEN"
        category = "FAMILY"
        raw_speech = "उसे परिवार के कार्यक्रम में जाना था।"
        teacher_req = False

    # Force teacher_req = False if feature is disabled
    if not getattr(settings, "TEACHER_TRANSFER_ENABLED", False):
        teacher_req = False

    # Find or verify student
    student = db.query(Student).filter(Student.roll_number == roll).first()
    if not student:
        raise HTTPException(status_code=404, detail=f"Student with Roll Number {roll} not found")

    today = date.today()

    # Step 1: Mark absent if not already
    AttendanceService.mark_attendance(
        db=db,
        roll_numbers=[roll],
        status="ABSENT",
        target_date=today,
        marked_by="VOICE_ESP32"
    )

    # Step 2: Create fresh Call record
    past_calls_count = db.query(Call).filter(
        Call.student_id == student.student_id,
        Call.created_at >= datetime.combine(today, datetime.min.time())
    ).count()

    call = Call(
        student_id=student.student_id,
        parent_phone=student.parent_phone,
        language=language,
        call_status="NOT_CALLED",
        retry_count=past_calls_count
    )
    db.add(call)
    db.commit()
    db.refresh(call)

    # Step 3: Launch high-fidelity simulation in background task
    background_tasks.add_task(
        MockTelephonyService.simulate_call_workflow,
        db_factory=SessionLocal,
        call_id=call.call_id,
        scenario=scenario,
        language=language,
        custom_reason_category=category,
        parent_raw_speech=raw_speech,
        request_teacher=teacher_req,
        transfer_result=transfer_res
    )

    return {
        "success": True,
        "call_id": call.call_id,
        "student_name": student.student_name,
        "roll_number": student.roll_number,
        "scenario": scenario,
        "language": language,
        "message": f"Launched demo simulation for Roll {student.roll_number} ({student.student_name}). Updates streaming live."
    }

@router.post("/reset")
def reset_demo_state(db: Session = Depends(get_db)):
    """
    Cleans today's attendance, calls, transcripts, and reasons so presenter can re-run demos cleanly.
    """
    today = date.today()
    calls = db.query(Call).filter(Call.created_at >= datetime.combine(today, datetime.min.time())).all()
    for c in calls:
        db.delete(c)
    
    att = db.query(Attendance).filter(Attendance.date == today).all()
    for a in att:
        db.delete(a)
    
    db.commit()

    # Reset IoT OLED
    device = IoTService.get_or_create_device(db)
    device.status = "READY"
    device.oled_line1 = "AIoT CLASSROOM"
    device.oled_line2 = "ASSISTANT"
    device.oled_line3 = "Status: READY"
    device.oled_line4 = "Wi-Fi: Connected"
    device.current_operation = "Idle / Ready"
    db.commit()

    return {"success": True, "message": "Demo data reset successfully for today."}
