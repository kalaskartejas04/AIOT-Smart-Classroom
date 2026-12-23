import pytest
import uuid
from datetime import date
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from backend.app.main import app
from backend.app.core.database import SessionLocal
from backend.app.models.models import Student, Attendance, Call, CallTranscript, AbsenceReason
from backend.app.services.attendance_service import AttendanceService
from backend.app.services.twilio_service import TwilioService

client = TestClient(app)

@pytest.fixture(scope="function")
def db_session():
    db = SessionLocal()
    try:
        # Ensure student 59 exists
        s59 = db.query(Student).filter(Student.roll_number == 59).first()
        if not s59:
            s59 = Student(
                student_id=59,
                roll_number=59,
                student_name="KADAM PRATIK TANAJI",
                class_name="TE AIML",
                division="A",
                parent_name="Tanaji Kadam",
                parent_phone="+919137421436",
                preferred_language="Marathi"
            )
            db.add(s59)
            db.commit()
            db.refresh(s59)
        else:
            s59.student_name = "KADAM PRATIK TANAJI"
            s59.parent_phone = "+919137421436"
            db.commit()

        # Ensure student 60 exists
        s60 = db.query(Student).filter(Student.roll_number == 60).first()
        if not s60:
            s60 = Student(
                student_id=60,
                roll_number=60,
                student_name="KADAM SAHIL MOHAN",
                class_name="TE AIML",
                division="A",
                parent_name="Mohan Kadam",
                parent_phone="+919137421436",
                preferred_language="Marathi"
            )
            db.add(s60)
            db.commit()
            db.refresh(s60)
        else:
            s60.student_name = "KADAM SAHIL MOHAN"
            db.commit()

        yield db
    finally:
        db.close()

def test_roll_59_dynamic_student_name_in_twiml(db_session: Session):
    today = date.today()
    AttendanceService.mark_attendance(
        db=db_session,
        roll_numbers=[59],
        status="ABSENT",
        target_date=today
    )

    # 1. Dispatch call for Roll 59
    res = client.post("/api/attendance/confirm-and-contact", json={"roll_numbers": [59]})
    assert res.status_code == 200
    call_id = res.json()["first_student"]["call_id"]

    # 2. Twilio connects to /voice
    voice_res = client.post(f"/api/twilio/voice?call_id={call_id}&lang=mr", data={"CallSid": f"CA_test_{call_id[:8]}"})
    assert voice_res.status_code == 200
    assert "xml" in voice_res.headers["content-type"]
    twiml_text = voice_res.text

    # Verify Roll 59 student name and exact greeting is dynamically present
    assert "नवसह्याद्री ग्रुप ऑफ इन्स्टिट्यूशन्सचा AI अटेंडन्स असिस्टंट बोलत आहे" in twiml_text
    assert "प्रतीक कदम" in twiml_text
    assert "रोल नंबर ५९" in twiml_text
    assert "आज गैरहजर नोंदवला गेला आहे" in twiml_text
    assert "कृपया गैरहजेरीचे कारण सांगाल का" in twiml_text

    # 3. Parent gives reason: "त्याला ताप आहे"
    reason_res = client.post(
        f"/api/twilio/parent-reason?call_id={call_id}&lang=mr",
        data={"CallSid": f"CA_test_{call_id[:8]}", "SpeechResult": "त्याला ताप आहे"}
    )
    assert reason_res.status_code == 200
    assert "xml" in reason_res.headers["content-type"]
    closing_twiml = reason_res.text

    # Verify Roll 59 student name in closing TwiML
    assert "प्रतीक कदम" in closing_twiml
    assert "ठीक आहे. प्रतीक कदम यांच्या अनुपस्थितीचे कारण नोंदवले आहे. धन्यवाद." in closing_twiml
    assert "<Hangup/>" in closing_twiml

    # 4. Check DB record for Roll 59
    call_rec = db_session.query(Call).filter(Call.call_id == call_id).first()
    assert call_rec is not None
    assert call_rec.student.student_name == "KADAM PRATIK TANAJI"
    assert call_rec.student.roll_number == 59
    assert call_rec.absence_reason == "Health"
    assert call_rec.parent_response == "Responded - Reason Given"

def test_roll_60_dynamic_student_name_in_twiml(db_session: Session):
    today = date.today()
    AttendanceService.mark_attendance(
        db=db_session,
        roll_numbers=[60],
        status="ABSENT",
        target_date=today
    )

    # 1. Dispatch call for Roll 60
    res = client.post("/api/attendance/confirm-and-contact", json={"roll_numbers": [60]})
    assert res.status_code == 200
    call_id = res.json()["first_student"]["call_id"]

    # 2. Twilio connects to /voice
    voice_res = client.post(f"/api/twilio/voice?call_id={call_id}&lang=mr", data={"CallSid": f"CA_test_{call_id[:8]}"})
    assert voice_res.status_code == 200
    twiml_text = voice_res.text

    # Verify Roll 60 student name is dynamically present (NOT Roll 59)
    assert "नवसह्याद्री ग्रुप ऑफ इन्स्टिट्यूशन्सचा AI अटेंडन्स असिस्टंट बोलत आहे" in twiml_text
    assert "साहिल कदम" in twiml_text
    assert "रोल नंबर ६०" in twiml_text
    assert "प्रतीक कदम" not in twiml_text

    # 3. Parent gives reason: "गावाला गेला आहे"
    reason_res = client.post(
        f"/api/twilio/parent-reason?call_id={call_id}&lang=mr",
        data={"CallSid": f"CA_test_{call_id[:8]}", "SpeechResult": "गावाला गेला आहे"}
    )
    assert reason_res.status_code == 200
    closing_twiml = reason_res.text

    # Verify Roll 60 student name in closing TwiML
    assert "साहिल कदम" in closing_twiml
    assert "प्रतीक कदम" not in closing_twiml
    assert "ठीक आहे. साहिल कदम यांच्या अनुपस्थितीचे कारण नोंदवले आहे. धन्यवाद." in closing_twiml
