import uuid
from datetime import datetime, date
from sqlalchemy import (
    Column, Integer, String, Text, Boolean, DateTime, Date, Float, ForeignKey, Enum
)
from sqlalchemy.orm import relationship
from backend.app.core.database import Base

class Student(Base):
    __tablename__ = "students"

    student_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    roll_number = Column(Integer, index=True, nullable=False)
    student_name = Column(String(100), index=True, nullable=False)
    class_name = Column(String(50), default="TE", nullable=False)
    division = Column(String(10), default="A", nullable=False)
    parent_name = Column(String(100), nullable=False)
    parent_phone = Column(String(20), nullable=False)
    preferred_language = Column(String(20), default="English", nullable=False)  # English, Hindi, Marathi
    active_status = Column(Boolean, default=True, nullable=False)

    attendance_records = relationship("Attendance", back_populates="student", cascade="all, delete-orphan")
    calls = relationship("Call", back_populates="student", cascade="all, delete-orphan")
    parent_contacts = relationship("ParentContact", back_populates="student", cascade="all, delete-orphan")

class Teacher(Base):
    __tablename__ = "teachers"

    teacher_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    teacher_name = Column(String(100), default="Madhuri Desai Mam", nullable=False)
    phone_number = Column(String(20), nullable=False)  # Strictly hidden from frontend
    subject = Column(String(100), default="Computer Science & IoT", nullable=False)
    class_name = Column(String(50), default="TE", nullable=False)
    division = Column(String(10), default="A", nullable=False)

    transfers = relationship("TeacherTransfer", back_populates="teacher")

class ParentContact(Base):
    __tablename__ = "parent_contacts"

    contact_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    student_id = Column(Integer, ForeignKey("students.student_id"), nullable=False)
    parent_name = Column(String(100), nullable=False)
    phone_number = Column(String(20), nullable=False)
    relation = Column(String(50), default="Parent", nullable=False)
    is_primary = Column(Boolean, default=True, nullable=False)

    student = relationship("Student", back_populates="parent_contacts")

class Attendance(Base):
    __tablename__ = "attendance"

    attendance_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    student_id = Column(Integer, ForeignKey("students.student_id"), nullable=False)
    date = Column(Date, default=date.today, index=True, nullable=False)
    status = Column(String(20), default="PRESENT", nullable=False)  # PRESENT, ABSENT
    marked_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    marked_by = Column(String(50), default="TEACHER_DASHBOARD", nullable=False)

    student = relationship("Student", back_populates="attendance_records")

class Call(Base):
    __tablename__ = "calls"

    call_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    student_id = Column(Integer, ForeignKey("students.student_id"), nullable=False)
    parent_phone = Column(String(20), nullable=False)
    language = Column(String(20), default="English", nullable=False)
    
    # Exact Call Statuses:
    # queued, initiated, ringing, in-progress, completed, busy, no-answer, failed, canceled
    # (also supports existing dashboard states: NOT_CALLED, CALLING, etc.)
    call_status = Column(String(50), default="queued", index=True, nullable=False)
    call_sid = Column(String(50), nullable=True, index=True)
    attendance_date = Column(Date, default=date.today, nullable=False)
    attendance_status = Column(String(20), default="ABSENT", nullable=False)
    parent_response = Column(String(50), default="Not Responded", nullable=False)
    absence_reason = Column(String(100), nullable=True)
    teacher_requested = Column(Boolean, default=False, nullable=False)
    teacher_transfer_status = Column(String(30), default="none", nullable=False)
    
    started_at = Column(DateTime, nullable=True)
    answered_at = Column(DateTime, nullable=True)
    ended_at = Column(DateTime, nullable=True)
    duration = Column(Integer, default=0, nullable=False)  # seconds
    retry_count = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    @property
    def call_start_time(self):
        return self.started_at or self.created_at

    @property
    def call_end_time(self):
        return self.ended_at

    @property
    def call_duration(self):
        return self.duration

    student = relationship("Student", back_populates="calls")
    transcripts = relationship("CallTranscript", back_populates="call", cascade="all, delete-orphan", order_by="CallTranscript.timestamp.asc()")
    reason = relationship("AbsenceReason", back_populates="call", uselist=False, cascade="all, delete-orphan")
    transfers = relationship("TeacherTransfer", back_populates="call", cascade="all, delete-orphan", order_by="TeacherTransfer.requested_at.desc()")

class CallTranscript(Base):
    __tablename__ = "call_transcripts"

    transcript_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    call_id = Column(String(36), ForeignKey("calls.call_id"), nullable=False)
    speaker = Column(String(20), nullable=False)  # AI, Parent, System
    text = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)

    call = relationship("Call", back_populates="transcripts")

class AbsenceReason(Base):
    __tablename__ = "absence_reasons"

    reason_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    call_id = Column(String(36), ForeignKey("calls.call_id"), unique=True, nullable=False)
    
    # Reason Status: GIVEN or NOT_PROVIDED
    reason_status = Column(String(20), default="NOT_PROVIDED", nullable=False)
    
    # Reason Category: HEALTH, FAMILY, PERSONAL, TRANSPORTATION, ACADEMIC_COLLEGE, EMERGENCY, OTHER, or NULL
    category = Column(String(50), nullable=True)
    
    original_parent_response = Column(Text, nullable=True)
    original_language = Column(String(20), nullable=True)
    AI_summary = Column(Text, nullable=True)
    confidence = Column(Float, default=1.0, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    call = relationship("Call", back_populates="reason")

class TeacherTransfer(Base):
    __tablename__ = "teacher_transfers"

    transfer_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    call_id = Column(String(36), ForeignKey("calls.call_id"), nullable=False)
    teacher_id = Column(Integer, ForeignKey("teachers.teacher_id"), nullable=False)
    requested_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Transfer Status: PENDING, CONNECTING, CONNECTED, UNAVAILABLE
    transfer_status = Column(String(30), default="PENDING", nullable=False)
    connected_at = Column(DateTime, nullable=True)

    call = relationship("Call", back_populates="transfers")
    teacher = relationship("Teacher", back_populates="transfers")

class IoTDevice(Base):
    __tablename__ = "iot_devices"

    device_id = Column(String(50), primary_key=True, default="CLASSROOM_01")
    status = Column(String(30), default="READY", nullable=False)  # READY, PROCESSING, CALLING_PARENT, CALL_COMPLETED, ERROR, OFFLINE
    wifi_status = Column(String(20), default="CONNECTED", nullable=False)
    ip_address = Column(String(50), default="192.168.1.105", nullable=False)
    last_seen = Column(DateTime, default=datetime.utcnow, nullable=False)
    current_operation = Column(String(100), default="Idle / Ready", nullable=False)
    device_health = Column(String(20), default="NORMAL", nullable=False)
    
    # OLED Simulated Buffer
    oled_line1 = Column(String(50), default="AIoT CLASSROOM")
    oled_line2 = Column(String(50), default="ASSISTANT")
    oled_line3 = Column(String(50), default="Status: READY")
    oled_line4 = Column(String(50), default="Wi-Fi: Connected")

class AuditLog(Base):
    __tablename__ = "audit_logs"

    log_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    actor = Column(String(100), default="System", nullable=False)
    action = Column(String(100), nullable=False)
    details = Column(Text, nullable=True)
