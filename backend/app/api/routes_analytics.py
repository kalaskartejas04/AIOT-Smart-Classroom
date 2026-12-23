from datetime import date, datetime
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from backend.app.core.database import get_db
from backend.app.models.models import Student, Attendance, Call, AbsenceReason, TeacherTransfer
from backend.app.schemas.schemas import AnalyticsSummaryResponse

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])

@router.get("/summary", response_model=AnalyticsSummaryResponse)
def get_analytics_summary(
    target_date: Optional[str] = Query(None, description="Date in YYYY-MM-DD"),
    db: Session = Depends(get_db)
):
    req_date = date.today()
    if target_date:
        try:
            req_date = datetime.strptime(target_date, "%Y-%m-%d").date()
        except ValueError:
            pass

    total_students = db.query(Student).filter(Student.active_status == True).count()
    
    # Attendance counts for today
    absent_count = db.query(Attendance).filter(
        Attendance.date == req_date,
        Attendance.status == "ABSENT"
    ).count()
    present_count = max(0, total_students - absent_count)

    # Call metrics
    calls_today = db.query(Call).filter(
        Call.created_at >= datetime.combine(req_date, datetime.min.time())
    ).all()

    total_calls = len(calls_today)
    calls_completed = sum(1 for c in calls_today if c.call_status == "CALL_COMPLETED")
    no_response_count = sum(1 for c in calls_today if c.call_status == "NO_RESPONSE")
    responded_not_talked_count = sum(1 for c in calls_today if c.call_status == "RESPONDED_NOT_TALKED")
    
    # Reasons received count (any call with reason_status == GIVEN)
    reasons_received_count = db.query(AbsenceReason).join(Call).filter(
        Call.created_at >= datetime.combine(req_date, datetime.min.time()),
        AbsenceReason.reason_status == "GIVEN"
    ).count()

    # Teacher requests
    teacher_requests_count = db.query(TeacherTransfer).join(Call).filter(
        Call.created_at >= datetime.combine(req_date, datetime.min.time())
    ).count()

    teacher_transfers_connected_count = db.query(TeacherTransfer).join(Call).filter(
        Call.created_at >= datetime.combine(req_date, datetime.min.time()),
        TeacherTransfer.transfer_status == "CONNECTED"
    ).count()

    # Percentages
    att_pct = round((present_count / total_students * 100) if total_students > 0 else 0.0, 1)
    
    answered_count = total_calls - no_response_count
    resp_rate = round((answered_count / total_calls * 100) if total_calls > 0 else 0.0, 1)
    no_resp_rate = round((no_response_count / total_calls * 100) if total_calls > 0 else 0.0, 1)

    # Reasons by category
    categories = ["HEALTH", "FAMILY", "PERSONAL", "TRANSPORTATION", "ACADEMIC_COLLEGE", "EMERGENCY", "OTHER"]
    reasons_by_cat = {cat: 0 for cat in categories}
    cat_counts = db.query(AbsenceReason.category, func.count(AbsenceReason.reason_id)).join(Call).filter(
        Call.created_at >= datetime.combine(req_date, datetime.min.time()),
        AbsenceReason.reason_status == "GIVEN"
    ).group_by(AbsenceReason.category).all()
    for cat, cnt in cat_counts:
        if cat and cat.upper() in reasons_by_cat:
            reasons_by_cat[cat.upper()] = cnt

    # Language distribution
    lang_dist = {"English": 0, "Hindi": 0, "Marathi": 0}
    lang_counts = db.query(Student.preferred_language, func.count(Student.student_id)).filter(
        Student.active_status == True
    ).group_by(Student.preferred_language).all()
    for lang, cnt in lang_counts:
        if lang in lang_dist:
            lang_dist[lang] = cnt

    return AnalyticsSummaryResponse(
        total_students=total_students,
        present_count=present_count,
        absent_count=absent_count,
        calls_completed=calls_completed,
        no_response_count=no_response_count,
        responded_not_talked_count=responded_not_talked_count,
        reasons_received_count=reasons_received_count,
        teacher_requests_count=teacher_requests_count,
        teacher_transfers_connected_count=teacher_transfers_connected_count,
        attendance_percentage=att_pct,
        parent_response_rate=resp_rate,
        no_response_rate=no_resp_rate,
        reasons_by_category=reasons_by_cat,
        language_distribution=lang_dist
    )
