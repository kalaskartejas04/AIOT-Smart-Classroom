from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.security import mask_phone_number
from backend.app.models.models import Student
from backend.app.schemas.schemas import StudentResponse, StudentCreate

router = APIRouter(prefix="/api/students", tags=["Students"])

@router.get("", response_model=List[StudentResponse])
def get_students(db: Session = Depends(get_db)):
    students = db.query(Student).filter(Student.active_status == True).order_by(Student.roll_number).all()
    results = []
    for s in students:
        results.append(StudentResponse(
            student_id=s.student_id,
            roll_number=s.roll_number,
            student_name=s.student_name,
            class_name=s.class_name,
            division=s.division,
            parent_name=s.parent_name,
            parent_phone=mask_phone_number(s.parent_phone),
            preferred_language=s.preferred_language,
            active_status=s.active_status
        ))
    return results

@router.get("/{student_id}", response_model=StudentResponse)
def get_student(student_id: int, db: Session = Depends(get_db)):
    student = db.query(Student).filter(Student.student_id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    return StudentResponse(
        student_id=student.student_id,
        roll_number=student.roll_number,
        student_name=student.student_name,
        class_name=student.class_name,
        division=student.division,
        parent_name=student.parent_name,
        parent_phone=mask_phone_number(student.parent_phone),
        preferred_language=student.preferred_language,
        active_status=student.active_status
    )
