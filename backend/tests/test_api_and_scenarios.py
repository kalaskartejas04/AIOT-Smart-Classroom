import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.core.database import SessionLocal, Base, engine
from backend.app.models.models import Student, Attendance, Call

client = TestClient(app)

def test_root_endpoint():
    res = client.get("/")
    assert res.status_code == 200
    data = res.json()
    assert "One Attendance" in data["tagline"]
    assert data["status"] == "online"
    assert "Madhuri" in data["class_teacher"]

def test_students_endpoint():
    res = client.get("/api/students")
    assert res.status_code == 200
    students = res.json()
    assert len(students) >= 50
    # Check phone number masking: never expose raw full phone number
    for s in students:
        assert "*" in s["parent_phone"] or len(s["parent_phone"]) <= 5

def test_teachers_endpoint_protects_phone():
    res = client.get("/api/teachers/class-teacher")
    assert res.status_code == 200
    data = res.json()
    assert "Madhuri" in data["teacher_name"]
    # Ensure phone number is strictly absent from response
    assert "phone_number" not in data

def test_attendance_mark_dashboard():
    # Mark Roll 24 as ABSENT via dashboard
    res = client.post("/api/attendance/mark", json={
        "roll_numbers": [24],
        "status": "ABSENT",
        "marked_by": "TEACHER_DASHBOARD"
    })
    assert res.status_code == 200
    assert res.json()["success"] is True

def test_attendance_voice_parse():
    res = client.post("/api/attendance/voice-parse", json={
        "command_text": "Roll numbers 12, 18 and 24 are absent",
        "language": "auto"
    })
    assert res.status_code == 200
    data = res.json()
    assert 24 in data["identified_roll_numbers"]
    assert 12 in data["identified_roll_numbers"]
    assert 18 in data["identified_roll_numbers"]

def test_demo_scenario_1_trigger():
    # Rahul (Roll 24) - Marathi - Health Reason - Teacher Request
    res = client.post("/api/demo/run", json={"scenario_id": "scenario_1"})
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["roll_number"] == 24
    assert data["language"] == "Marathi"

def test_demo_scenario_2_trigger():
    # Akash (Roll 31) - No response
    res = client.post("/api/demo/run", json={"scenario_id": "scenario_2"})
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["roll_number"] == 31

def test_demo_scenario_3_trigger():
    # Priya (Roll 42) - Responded Not Talked
    res = client.post("/api/demo/run", json={"scenario_id": "scenario_3"})
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["roll_number"] == 42

def test_demo_scenario_4_trigger():
    # Sameer (Roll 45) - Hindi - Family Reason
    res = client.post("/api/demo/run", json={"scenario_id": "scenario_4"})
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["roll_number"] == 45

def test_analytics_summary():
    res = client.get("/api/analytics/summary")
    assert res.status_code == 200
    data = res.json()
    assert data["total_students"] >= 50
    assert "HEALTH" in data["reasons_by_category"]
    assert "Marathi" in data["language_distribution"]

def test_excel_report_export():
    res = client.get("/api/reports/excel")
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    assert len(res.content) > 1000

def test_teacher_edit_call_record():
    # 1. Create a test call
    db = SessionLocal()
    student = db.query(Student).first()
    call = Call(
        student_id=student.student_id,
        parent_phone=student.parent_phone,
        call_status="in-progress",
        language="Marathi"
    )
    db.add(call)
    db.commit()
    db.refresh(call)
    call_id = call.call_id
    db.close()

    # 2. Teacher edits the call record (Category, Notes, Status)
    res = client.patch(f"/api/calls/{call_id}", json={
        "category": "FAMILY",
        "notes": "Parent attended wedding ceremony with family.",
        "reason_status": "GIVEN",
        "call_status": "completed",
        "language": "Hindi"
    })

    assert res.status_code == 200
    data = res.json()
    assert data["call_status"] == "completed"
    assert data["absence_reason"] == "Family"
    assert data["language"] == "Hindi"
    assert data["reason"]["category"] == "FAMILY"
    assert data["reason"]["AI_summary"] == "Parent attended wedding ceremony with family."
    assert any("Teacher updated" in t["text"] for t in data["transcripts"])
