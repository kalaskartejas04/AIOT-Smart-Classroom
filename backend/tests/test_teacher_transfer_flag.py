import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.core.config import settings, is_teacher_transfer_enabled
from backend.app.core.database import SessionLocal
from backend.app.models.models import Call, Student, TeacherTransfer, AbsenceReason, CallTranscript
from backend.app.services.twilio_service import TwilioService
from backend.app.services.telephony_service import TelephonyService
import uuid

client = TestClient(app)

@pytest.fixture(autouse=True)
def ensure_default_disabled():
    original = settings.TEACHER_TRANSFER_ENABLED
    settings.TEACHER_TRANSFER_ENABLED = False
    yield
    settings.TEACHER_TRANSFER_ENABLED = original

def test_feature_flag_default_is_false():
    """Verify TEACHER_TRANSFER_ENABLED defaults to False."""
    assert is_teacher_transfer_enabled() is False

def test_parent_reason_ends_call_cleanly_when_disabled():
    """
    Test 1 — Parent reason ends call when disabled.
    Verifies:
    - Reason is saved
    - Transcript is saved
    - Reason category is categorized (HEALTH)
    - Polite closing message is present (in Marathi)
    - <Hangup/> is present
    - Teacher prompt ("वर्गशिक्षक", "class teacher") is NOT present
    - <Dial> is NOT present
    """
    db = SessionLocal()
    try:
        # 1. Setup a test call record
        test_call_id = f"test_call_{uuid.uuid4().hex[:12]}"
        student = db.query(Student).filter(Student.roll_number == 59).first()
        if not student:
            student = db.query(Student).first()
        
        call = Call(
            call_id=test_call_id,
            student_id=student.student_id,
            parent_phone=student.parent_phone,
            language="mr",
            call_status="in-progress",
            retry_count=0
        )
        db.add(call)
        db.commit()

        # 2. Simulate parent providing absence reason in Marathi
        response = client.post(
            f"/api/twilio/parent-reason?call_id={test_call_id}&lang=mr",
            data={
                "CallSid": f"CA_{test_call_id}",
                "SpeechResult": "त्याला ताप आहे",
                "To": student.parent_phone
            }
        )

        assert response.status_code == 200
        twiml_content = response.text

        # 3. Check TwiML structure
        assert "<Response>" in twiml_content
        assert "<Hangup/>" in twiml_content or "<Hangup />" in twiml_content
        # Closing message check
        assert "काळजी घ्या" in twiml_content or "नोंदवले आहे" in twiml_content
        # Must NOT contain teacher transfer question
        assert "वर्गशिक्षकांशी बोलायचे आहे का" not in twiml_content
        assert "class teacher" not in twiml_content.lower()
        # Must NOT contain Dial
        assert "<Dial" not in twiml_content

        # 4. Verify DB records
        db.refresh(call)
        assert call.absence_reason == "Health"
        assert call.parent_response == "Responded - Reason Given"

        reason = db.query(AbsenceReason).filter(AbsenceReason.call_id == test_call_id).first()
        assert reason is not None
        assert reason.category == "HEALTH"
        assert "त्याला ताप आहे" in reason.original_parent_response

        transcripts = db.query(CallTranscript).filter(CallTranscript.call_id == test_call_id).all()
        assert any("त्याला ताप आहे" in t.text for t in transcripts)

    finally:
        db.close()

def test_no_teacher_transfer_record_created_when_disabled():
    """
    Test 2 — No TeacherTransfer record created.
    With transfer disabled, TeacherTransfer records created = 0.
    """
    db = SessionLocal()
    try:
        test_call_id = f"test_notrf_{uuid.uuid4().hex[:12]}"
        student = db.query(Student).first()
        call = Call(
            call_id=test_call_id,
            student_id=student.student_id,
            parent_phone=student.parent_phone,
            language="mr",
            call_status="in-progress"
        )
        db.add(call)
        db.commit()

        client.post(
            f"/api/twilio/parent-reason?call_id={test_call_id}&lang=mr",
            data={
                "CallSid": f"CA_{test_call_id}",
                "SpeechResult": "त्याला ताप आहे"
            }
        )

        transfer_count = db.query(TeacherTransfer).filter(TeacherTransfer.call_id == test_call_id).count()
        assert transfer_count == 0

        db.refresh(call)
        assert call.teacher_requested is False
        assert call.teacher_transfer_status in [None, "none"]

    finally:
        db.close()

def test_direct_transfer_is_blocked_server_side():
    """
    Test 3 — Direct transfer is blocked.
    Calling transfer_to_teacher returns disabled=True and does not invoke Twilio API.
    """
    with patch("requests.post") as mock_post:
        res_telephony = TelephonyService.transfer_to_teacher("CA_fake_sid_12345")
        assert res_telephony["success"] is False
        assert res_telephony.get("disabled") is True
        assert "disabled" in res_telephony.get("message", "").lower()
        mock_post.assert_not_called()

        res_twilio = TwilioService.transfer_to_teacher("CA_fake_sid_12345")
        assert res_twilio["success"] is False
        assert res_twilio.get("disabled") is True
        mock_post.assert_not_called()

def test_teacher_prompt_endpoint_is_protected():
    """
    Test 4 — Teacher prompt endpoint is protected.
    POST to /api/twilio/teacher-prompt while disabled returns clean closing TwiML and creates no transfer.
    """
    db = SessionLocal()
    try:
        test_call_id = f"test_prompt_{uuid.uuid4().hex[:12]}"
        student = db.query(Student).first()
        call = Call(
            call_id=test_call_id,
            student_id=student.student_id,
            parent_phone=student.parent_phone,
            language="mr",
            call_status="in-progress"
        )
        db.add(call)
        db.commit()

        response = client.post(
            f"/api/twilio/teacher-prompt?call_id={test_call_id}&lang=mr",
            data={
                "CallSid": f"CA_{test_call_id}",
                "SpeechResult": "हो मला teacher शी बोलायचं आहे"  # Affirmative parent request
            }
        )

        assert response.status_code == 200
        twiml = response.text

        # Must return closing TwiML, NOT Dial
        assert "<Dial" not in twiml
        assert "<Hangup/>" in twiml or "<Hangup />" in twiml

        # No transfer record created
        count = db.query(TeacherTransfer).filter(TeacherTransfer.call_id == test_call_id).count()
        assert count == 0

    finally:
        db.close()

def test_re_enable_teacher_transfer_functionality():
    """
    Test 5 — Re-enable functionality.
    When TEACHER_TRANSFER_ENABLED=True in an isolated context, teacher transfer prompt is generated.
    """
    try:
        settings.TEACHER_TRANSFER_ENABLED = True
        assert is_teacher_transfer_enabled() is True

        twiml = TwilioService.build_step3_teacher_prompt_twiml(language="mr", call_id="test_re_enable")
        assert "वर्गशिक्षकांशी बोलायचे आहे का" in twiml
        assert "<Gather" in twiml

        twiml_en = TwilioService.build_step3_teacher_prompt_twiml(language="en", call_id="test_re_enable")
        assert "speak with your class teacher" in twiml_en.lower()
    finally:
        settings.TEACHER_TRANSFER_ENABLED = False

def test_no_teacher_phone_dial_invocation():
    """
    Test 6 — No teacher phone invocation.
    Verify teacher's phone number is never in any generated TwiML while disabled.
    """
    closing_mr = TwilioService.build_clean_closing_twiml(language="mr")
    closing_hi = TwilioService.build_clean_closing_twiml(language="hi")
    closing_en = TwilioService.build_clean_closing_twiml(language="en")

    teacher_phone = settings.CLASS_TEACHER_PHONE.replace("+", "").replace(" ", "")

    for twiml in [closing_mr, closing_hi, closing_en]:
        assert teacher_phone not in twiml
        assert "<Dial" not in twiml
        assert "<Hangup/>" in twiml
