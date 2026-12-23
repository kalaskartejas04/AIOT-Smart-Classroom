import pytest
import uuid
from datetime import datetime, date
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from backend.app.main import app
from backend.app.core.database import SessionLocal
from backend.app.models.models import Student, Attendance, Call, CallTranscript, AbsenceReason
from backend.app.services.attendance_service import AttendanceService
from backend.app.core.config import settings

client = TestClient(app)

@pytest.fixture(scope="function")
def db_session():
    db = SessionLocal()
    try:
        s59 = db.query(Student).filter(Student.roll_number == 59).first()
        if not s59:
            s59 = Student(
                student_id=59,
                roll_number=59,
                student_name="Sarthak Shrikant Waghmare",
                class_name="TE AIML",
                division="A",
                parent_name="Shrikant Waghmare",
                parent_phone="+919999999959",
                preferred_language="Marathi"
            )
            db.add(s59)
            db.commit()
            db.refresh(s59)
        yield db
    finally:
        db.close()

def test_repeated_calls_generate_separate_records(db_session: Session):
    today = date.today()
    AttendanceService.mark_attendance(
        db=db_session,
        roll_numbers=[59],
        status="ABSENT",
        target_date=today
    )

    # 1. First call dispatch
    res1 = client.post("/api/attendance/confirm-and-contact", json={"roll_numbers": [59]})
    assert res1.status_code == 200
    data1 = res1.json()
    call1_info = data1["first_student"]
    call1_id = call1_info["call_id"]
    assert call1_id is not None

    c1 = db_session.query(Call).filter(Call.call_id == call1_id).first()
    assert c1 is not None

    # Simulate Call 1 voice webhook lifecycle
    sid1 = f"CA_test_call1_{uuid.uuid4().hex[:8]}"
    client.post(f"/api/twilio/voice?call_id={call1_id}&lang=mr", data={"CallSid": sid1})
    client.post(f"/api/twilio/parent-reason?call_id={call1_id}&lang=mr", data={
        "CallSid": sid1,
        "SpeechResult": "त्याला ताप आला आहे म्हणून तो येऊ शकत नाही"
    })
    client.post(f"/api/twilio/call-status?call_id={call1_id}", data={
        "CallSid": sid1,
        "CallStatus": "completed",
        "CallDuration": "35"
    })

    db_session.refresh(c1)
    assert c1.call_status == "completed"
    assert c1.absence_reason == "Health"
    assert c1.duration >= 35

    # 2. Second call dispatch for Roll 59
    res2 = client.post("/api/attendance/confirm-and-contact", json={"roll_numbers": [59]})
    assert res2.status_code == 200
    data2 = res2.json()
    call2_info = data2["first_student"]
    call2_id = call2_info["call_id"]
    
    # Assert completely unique call IDs
    assert call2_id != call1_id

    c1_check = db_session.query(Call).filter(Call.call_id == call1_id).first()
    c2_check = db_session.query(Call).filter(Call.call_id == call2_id).first()

    assert c1_check is not None
    assert c2_check is not None
    assert c1_check.call_id != c2_check.call_id
    assert c1_check.call_status == "completed"
    assert c1_check.absence_reason == "Health"
    assert c2_check.retry_count >= 0

    # Simulate Call 2 voice webhook lifecycle with separate reason
    sid2 = f"CA_test_call2_{uuid.uuid4().hex[:8]}"
    client.post(f"/api/twilio/voice?call_id={call2_id}&lang=mr", data={"CallSid": sid2})
    client.post(f"/api/twilio/parent-reason?call_id={call2_id}&lang=mr", data={
        "CallSid": sid2,
        "SpeechResult": "गावाला गेलो आहे"
    })
    client.post(f"/api/twilio/call-status?call_id={call2_id}", data={
        "CallSid": sid2,
        "CallStatus": "completed",
        "CallDuration": "42"
    })

    db_session.refresh(c2_check)
    assert c2_check.call_status == "completed"
    assert c2_check.duration == 42

    # Verify both records exist and are returned by /api/calls
    calls_res = client.get("/api/calls")
    assert calls_res.status_code == 200
    all_calls = calls_res.json()
    call_ids = [c["call_id"] for c in all_calls]
    assert call1_id in call_ids
    assert call2_id in call_ids

def test_live_calls_endpoint_reflects_active_and_completed_states(db_session: Session):
    res = client.post("/api/attendance/confirm-and-contact", json={"roll_numbers": [59]})
    call_id = res.json()["first_student"]["call_id"]

    live_res = client.get("/api/calls/live")
    live_ids = [c["call_id"] for c in live_res.json()]
    assert call_id in live_ids

    client.post(f"/api/twilio/call-status?call_id={call_id}", data={
        "CallStatus": "completed",
        "CallDuration": "20"
    })

    live_res2 = client.get("/api/calls/live")
    live_ids2 = [c["call_id"] for c in live_res2.json()]
    assert call_id not in live_ids2
