import pytest
from backend.app.services.ai_voice_service import AIVoiceService

def test_single_voice_command_english():
    rolls, status, lang = AIVoiceService.parse_attendance_voice_command("Roll number 24 is absent")
    assert rolls == [24]
    assert status == "ABSENT"
    assert lang == "English"

def test_multiple_voice_command_english():
    rolls, status, lang = AIVoiceService.parse_attendance_voice_command("Roll numbers 12, 18 and 24 are absent")
    assert rolls == [12, 18, 24]
    assert status == "ABSENT"

def test_marathi_voice_command():
    rolls, status, lang = AIVoiceService.parse_attendance_voice_command("रोल नंबर 24 गैरहजर आहे")
    assert rolls == [24]
    assert status == "ABSENT"
    assert lang == "Marathi"

def test_hindi_voice_command():
    rolls, status, lang = AIVoiceService.parse_attendance_voice_command("रोल नंबर 12, 18 और 24 अनुपस्थित हैं")
    assert rolls == [12, 18, 24]
    assert status == "ABSENT"
    assert lang == "Hindi"

def test_reason_classification_health():
    res = AIVoiceService.classify_absence_reason("त्याला ताप आहे म्हणून तो आज कॉलेजला आला नाही.", "Marathi")
    assert res["reason_status"] == "GIVEN"
    assert res["category"] == "HEALTH"
    assert res["original_language"] == "Marathi"
    assert "त्याला ताप आहे" in res["original_parent_response"]

def test_reason_classification_not_talked():
    res = AIVoiceService.classify_absence_reason("Hello? Who is this?", "English")
    assert res["reason_status"] == "NOT_PROVIDED"
    assert res["category"] is None

def test_teacher_request_detection():
    assert AIVoiceService.detect_teacher_request("मला माधुरी देशाई मॅडमशी बोलायचं आहे.") is True
    assert AIVoiceService.detect_teacher_request("मुझे क्लास टीचर से बात करनी है।") is True
    assert AIVoiceService.detect_teacher_request("I want to speak with Madhuri Desai Mam.") is True
    assert AIVoiceService.detect_teacher_request("No, thank you.") is False
