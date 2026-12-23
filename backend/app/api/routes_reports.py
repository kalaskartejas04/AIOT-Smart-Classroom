from datetime import datetime, date
from typing import Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.services.report_service import ReportService

router = APIRouter(prefix="/api/reports", tags=["Reports"])

@router.get("/excel")
def download_attendance_excel(
    target_date: Optional[str] = Query(None, description="Date in YYYY-MM-DD"),
    db: Session = Depends(get_db)
):
    req_date = date.today()
    if target_date:
        try:
            req_date = datetime.strptime(target_date, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format, use YYYY-MM-DD")

    file_buffer = ReportService.generate_attendance_excel(db, req_date)
    filename = f"Attendance_Report_{req_date.strftime('%Y-%m-%d')}.xlsx"

    return StreamingResponse(
        file_buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
