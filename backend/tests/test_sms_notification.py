import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from backend.app.main import app
from backend.app.core.database import SessionLocal
from backend.app.models.models import Student, AuditLog
from backend.app.services.twilio_service import TwilioService
from backend.app.services.attendance_service import AttendanceService
from backend.app.core.config import settings

client = TestClient(app)

@pytest.fixture
def db_session():
    db = SessionLocal()
    try:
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
            s59.parent_phone = "+919137421436"
            db.commit()
        yield db
    finally:
        db.close()

def test_sms_message_template_formatting():
    with patch.object(settings, "TWILIO_MODE", "mock"):
        res = TwilioService.send_absence_sms(
            to_phone="+919137421436",
            student_name="Pratik Kadam",
            roll_number=59,
            sign_off="Prof. Madhuri Desai Madam"
        )
        assert res["success"] is True
        expected_msg = ("Dear Parent/Guardian, your child Pratik Kadam (Roll No. 59) has been marked absent from college today. Kindly confirm the reason for absence. Regards, Prof. Madhuri Desai Madam.")
        assert res["body"] == expected_msg
        assert res["to"] == "+919137421436"
        assert res["message_sid"].startswith("SM_mock_")

def test_twilio_send_sms_mock_mode():
    with patch.object(settings, "TWILIO_MODE", "mock"):
        res = TwilioService.send_sms(
            to_phone="+919137421436",
            message_body="Test message body"
        )
        assert res["success"] is True
        assert res["mode"] == "mock"
        assert res["status"] == "delivered"
        assert res["body"] == "Test message body"

def test_twilio_send_sms_real_mode_requests_payload():
    with patch.object(settings, "TWILIO_MODE", "real"):
        with patch.object(settings, "TWILIO_ACCOUNT_SID", "ACtest_mock_sid"):
            with patch.object(settings, "TWILIO_AUTH_TOKEN", "test_mock_token"):
                with patch.object(settings, "TWILIO_PHONE_NUMBER", "+17372212163"):
                    mock_resp = MagicMock()
                    mock_resp.status_code = 201
                    mock_resp.json.return_value = {
                        "sid": "SM1234567890abcdef",
                        "status": "queued"
                    }
                    with patch("backend.app.services.twilio_service.requests.post", return_value=mock_resp) as mock_post:
                        res = TwilioService.send_absence_sms(
                            to_phone="+919137421436",
                            student_name="Pratik Kadam",
                            roll_number=59
                        )
                        assert res["success"] is True
                        assert res["message_sid"] == "SM1234567890abcdef"
                        assert mock_post.called
                        args, kwargs = mock_post.call_args
                        assert "Accounts/ACtest_mock_sid/Messages.json" in args[0]
                        assert kwargs["auth"] == ("ACtest_mock_sid", "test_mock_token")
                        assert kwargs["data"]["To"] == "+919137421436"
                        assert kwargs["data"]["From"] == "+17372212163"
                        assert "Pratik Kadam (Roll No. 59)" in kwargs["data"]["Body"]

def test_api_twilio_send_absence_sms_endpoint(db_session: Session):
    with patch.object(settings, "TWILIO_MODE", "mock"):
        response = client.post("/api/twilio/send-absence-sms", json={
            "roll_number": 59,
            "student_name": "Pratik Kadam",
            "to_phone": "+919137421436",
            "sign_off": "Prof. Madhuri Desai Madam"
        })
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["to"] == "+919137421436"
        assert "Pratik Kadam (Roll No. 59)" in data["body"]
        assert "Prof. Madhuri Desai Madam" in data["body"]

        log = db_session.query(AuditLog).filter(
            AuditLog.action == "SMS_ABSENCE_NOTIFICATION"
        ).order_by(AuditLog.timestamp.desc()).first()
        assert log is not None
        assert "+919137421436" in log.details

def test_api_attendance_send_absence_sms_endpoint(db_session: Session):
    with patch.object(settings, "TWILIO_MODE", "mock"):
        response = client.post("/api/attendance/send-absence-sms", json={
            "roll_number": 59
        })
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["to"] == "+919137421436"
        assert "Pratik Kadam (Roll No. 59)" in data["body"]
        assert "Prof. Madhuri Desai Madam" in data["body"]
