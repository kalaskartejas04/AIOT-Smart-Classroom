from typing import List, Optional, Dict, Any
from datetime import datetime, date
from pydantic import BaseModel, Field

# ----------------- Student Schemas -----------------
class StudentBase(BaseModel):
    roll_number: int
    student_name: str
    class_name: str = "TE"
    division: str = "A"
    parent_name: str
    preferred_language: str = "English"  # English, Hindi, Marathi
    active_status: bool = True

class StudentCreate(StudentBase):
    parent_phone: str

class StudentResponse(StudentBase):
    student_id: int
    parent_phone: str  # Masked if requested
    
    class Config:
        from_attributes = True

# ----------------- Teacher Schemas -----------------
class TeacherBase(BaseModel):
    teacher_name: str = "Madhuri Desai Mam"
    subject: str = "Computer Science & IoT"
    class_name: str = "TE"
    division: str = "A"

class TeacherResponse(TeacherBase):
    teacher_id: int
    # Phone number is NEVER exposed in the frontend API response
    
    class Config:
        from_attributes = True

# ----------------- Attendance Schemas -----------------
class AttendanceMarkRequest(BaseModel):
    roll_numbers: List[int]
    status: str = "ABSENT"  # ABSENT or PRESENT
    date_str: Optional[str] = None
    marked_by: str = "TEACHER_DASHBOARD"  # TEACHER_DASHBOARD, VOICE_ESP32, MANUAL

class AttendanceRecordResponse(BaseModel):
    attendance_id: int
    student_id: int
    roll_number: int
    student_name: str
    date: date
    status: str
    marked_at: datetime
    marked_by: str
    parent_call_status: Optional[str] = "NOT_CALLED"
    conversation_status: Optional[str] = "—"
    reason_category: Optional[str] = "—"
    teacher_escalated: Optional[str] = "No"

    class Config:
        from_attributes = True

class ConfirmAndContactRequest(BaseModel):
    date_str: Optional[str] = None
    roll_numbers: Optional[List[int]] = None  # None means all absent students for today

class InitiatedStudentSchema(BaseModel):
    call_id: str
    call_sid: Optional[str] = None
    student_id: Optional[int] = None
    student_name: str
    roll_number: Optional[int] = None
    parent_phone: str
    call_status: str
    language: str

class ConfirmAndContactResponse(BaseModel):
    success: bool
    mode: str
    title: str = "Parent Contact Initiated"
    calls_enqueued: int
    initiated_students: List[InitiatedStudentSchema] = []
    first_student: Optional[InitiatedStudentSchema] = None
    call_status: str = "initiated"
    message: str

# ----------------- Call & Transcript Schemas -----------------
class TranscriptResponse(BaseModel):
    transcript_id: int
    speaker: str
    text: str
    timestamp: datetime

    class Config:
        from_attributes = True

class AbsenceReasonResponse(BaseModel):
    reason_id: int
    call_id: str
    reason_status: str  # GIVEN, NOT_PROVIDED
    category: Optional[str] = None  # HEALTH, FAMILY, PERSONAL, TRANSPORTATION, ACADEMIC_COLLEGE, EMERGENCY, OTHER, or None
    original_parent_response: Optional[str] = None
    original_language: Optional[str] = None
    AI_summary: Optional[str] = None
    confidence: float = 1.0

    class Config:
        from_attributes = True

class TeacherTransferResponse(BaseModel):
    transfer_id: int
    call_id: str
    teacher_name: str = "Madhuri Desai Mam"
    requested_at: datetime
    transfer_status: str  # PENDING, CONNECTING, CONNECTED, UNAVAILABLE
    connected_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class TimelineEvent(BaseModel):
    time: str
    timestamp: str
    title: str
    description: str
    type: str  # attendance, call, speech, reason, teacher, complete

    class Config:
        from_attributes = True

class CallResponse(BaseModel):
    # Required 15 Communication Fields (Section 8)
    student_id: int
    student_name: str
    roll_number: int
    parent_phone: str  # Masked
    attendance_date: Optional[date] = None
    attendance_status: str = "ABSENT"
    call_sid: Optional[str] = None
    call_status: str  # queued, initiated, ringing, in-progress, completed, busy, no-answer, failed, canceled
    parent_response: str = "Not Responded"  # Not Responded, Answered - No Response, Responded - Reason Given, Responded - Teacher Requested
    absence_reason: Optional[str] = None
    language: str = "English"
    teacher_requested: bool = False
    teacher_transfer_status: str = "none"
    call_start_time: Optional[datetime] = None
    call_end_time: Optional[datetime] = None
    call_duration: int = 0

    # Backwards-compatible aliases & relations
    call_id: str
    parent_name: str = "Parent"
    started_at: Optional[datetime] = None
    answered_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    duration: int = 0
    retry_count: int = 0
    created_at: datetime
    transcripts: List[TranscriptResponse] = []
    reason: Optional[AbsenceReasonResponse] = None
    transfer: Optional[TeacherTransferResponse] = None
    timeline: List[TimelineEvent] = []

    class Config:
        from_attributes = True

class CallUpdateRequest(BaseModel):
    absence_reason: Optional[str] = None
    category: Optional[str] = None
    reason_status: Optional[str] = None
    notes: Optional[str] = None
    call_status: Optional[str] = None
    parent_response: Optional[str] = None
    language: Optional[str] = None

# ----------------- Voice & IoT Schemas -----------------
class VoiceCommandRequest(BaseModel):
    command_text: str
    language: Optional[str] = "auto"  # auto, en, hi, mr

class VoiceCommandResponse(BaseModel):
    raw_command: str
    identified_roll_numbers: List[int]
    status: str
    detected_language: str
    message: str

class IoTHeartbeatRequest(BaseModel):
    device_id: str = "CLASSROOM_01"
    wifi_status: str = "CONNECTED"
    ip_address: Optional[str] = "192.168.1.105"
    battery_or_power: Optional[str] = "OK"

class IoTCommandRequest(BaseModel):
    action: str  # PTT_RECORD, CONFIRM_CALLS, CANCEL_CALLS, SYNC_STATUS
    payload: Optional[Dict[str, Any]] = None

class IoTStatusResponse(BaseModel):
    device_id: str
    status: str
    wifi_status: str
    ip_address: str
    last_seen: datetime
    current_operation: str
    device_health: str
    absent_count: int
    oled_lines: List[str]

    class Config:
        from_attributes = True

# ----------------- Demo / Simulation Schemas -----------------
class DemoScenarioRequest(BaseModel):
    scenario_id: Optional[str] = None  # scenario_1, scenario_2, scenario_3, scenario_4
    roll_number: Optional[int] = 24
    call_outcome: Optional[str] = "RESPONDED_REASON_GIVEN"
    language: Optional[str] = "Marathi"
    reason_category: Optional[str] = "HEALTH"
    parent_raw_speech: Optional[str] = "त्याला ताप आहे म्हणून तो आज कॉलेजला आला नाही."
    teacher_requested: Optional[bool] = True
    transfer_result: Optional[str] = "CONNECTED"  # CONNECTED, UNAVAILABLE

# ----------------- Analytics & Reporting -----------------
class AnalyticsSummaryResponse(BaseModel):
    total_students: int
    present_count: int
    absent_count: int
    calls_completed: int
    no_response_count: int
    responded_not_talked_count: int
    reasons_received_count: int
    teacher_requests_count: int
    teacher_transfers_connected_count: int
    attendance_percentage: float
    parent_response_rate: float
    no_response_rate: float
    reasons_by_category: Dict[str, int]
    language_distribution: Dict[str, int]

# ----------------- SMS Notification Schemas -----------------
class SendSMSRequest(BaseModel):
    to_phone: str = "+919137421436"
    message_body: str
    from_number: Optional[str] = None

class SendAbsenceSMSRequest(BaseModel):
    roll_number: int = 59
    student_name: Optional[str] = None
    to_phone: Optional[str] = None
    sign_off: Optional[str] = "Prof. Madhuri Desai Madam"
    custom_message: Optional[str] = None

class SendSMSResponse(BaseModel):
    success: bool
    mode: str
    status: str
    message: str
    message_sid: Optional[str] = None
    to: Optional[str] = None
    from_phone: Optional[str] = Field(default=None, alias="from")
    body: Optional[str] = None
    error: Optional[str] = None
    error_code: Optional[int] = None

    class Config:
        populate_by_name = True
