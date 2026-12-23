from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.config import settings
from backend.app.models.models import Teacher
from backend.app.schemas.schemas import TeacherResponse

router = APIRouter(prefix="/api/teachers", tags=["Teachers"])

@router.get("", response_model=List[TeacherResponse])
def get_teachers(db: Session = Depends(get_db)):
    teachers = db.query(Teacher).all()
    if not teachers:
        # Seed default class teacher Madhuri Desai Mam
        t = Teacher(
            teacher_name=settings.CLASS_TEACHER_NAME,
            phone_number=settings.CLASS_TEACHER_PHONE,
            subject=settings.CLASS_TEACHER_SUBJECT,
            class_name=settings.CLASS_TEACHER_CLASS,
            division=settings.CLASS_TEACHER_DIVISION
        )
        db.add(t)
        db.commit()
        db.refresh(t)
        teachers = [t]
    
    return [
        TeacherResponse(
            teacher_id=t.teacher_id,
            teacher_name=t.teacher_name,
            subject=t.subject,
            class_name=t.class_name,
            division=t.division
        )
        for t in teachers
    ]

@router.get("/class-teacher", response_model=TeacherResponse)
def get_class_teacher(db: Session = Depends(get_db)):
    t = db.query(Teacher).filter(Teacher.teacher_name == settings.CLASS_TEACHER_NAME).first()
    if not t:
        t = Teacher(
            teacher_name=settings.CLASS_TEACHER_NAME,
            phone_number=settings.CLASS_TEACHER_PHONE,
            subject=settings.CLASS_TEACHER_SUBJECT,
            class_name=settings.CLASS_TEACHER_CLASS,
            division=settings.CLASS_TEACHER_DIVISION
        )
        db.add(t)
        db.commit()
        db.refresh(t)
    return TeacherResponse(
        teacher_id=t.teacher_id,
        teacher_name=t.teacher_name,
        subject=t.subject,
        class_name=t.class_name,
        division=t.division
    )
