export type CallStatus =
  | 'NOT_CALLED'
  | 'CALLING'
  | 'NO_RESPONSE'
  | 'RESPONDED_NOT_TALKED'
  | 'RESPONDED_REASON_GIVEN'
  | 'RESPONDED_TEACHER_REQUESTED'
  | 'TEACHER_CONNECTING'
  | 'TEACHER_CONNECTED'
  | 'TEACHER_UNAVAILABLE'
  | 'CALL_COMPLETED';

export type ReasonCategory =
  | 'HEALTH'
  | 'FAMILY'
  | 'PERSONAL'
  | 'TRANSPORTATION'
  | 'ACADEMIC_COLLEGE'
  | 'EMERGENCY'
  | 'OTHER';

export type ReasonStatus = 'GIVEN' | 'NOT_PROVIDED';

export interface Student {
  student_id: number;
  roll_number: number;
  student_name: string;
  class_name: string;
  division: string;
  parent_name: string;
  parent_phone: string;
  preferred_language: 'English' | 'Hindi' | 'Marathi';
  active_status: boolean;
}

export interface Teacher {
  teacher_id: number;
  teacher_name: string;
  subject: string;
  class_name: string;
  division: string;
}

export interface AttendanceRecord {
  attendance_id: number;
  student_id: number;
  roll_number: number;
  student_name: string;
  date: string;
  status: 'PRESENT' | 'ABSENT';
  marked_at: string;
  marked_by: string;
  parent_call_status?: string;
  conversation_status?: string;
  reason_category?: string;
  teacher_escalated?: string;
}

export interface Transcript {
  transcript_id: number;
  speaker: 'AI' | 'Parent' | 'System';
  text: string;
  timestamp: string;
}

export interface AbsenceReason {
  reason_id: number;
  call_id: string;
  reason_status: ReasonStatus;
  category: ReasonCategory | null;
  original_parent_response: string | null;
  original_language: string | null;
  AI_summary: string | null;
  confidence: number;
}

export interface TeacherTransfer {
  transfer_id: number;
  call_id: string;
  teacher_name: string;
  requested_at: string;
  transfer_status: 'PENDING' | 'CONNECTING' | 'CONNECTED' | 'UNAVAILABLE';
  connected_at: string | null;
}

export interface TimelineEvent {
  time: string;
  timestamp: string;
  title: string;
  description: string;
  type: string;
}

export interface CallRecord {
  call_id: string;
  student_id: number;
  roll_number: number;
  student_name: string;
  parent_name: string;
  parent_phone: string;
  attendance_date?: string;
  attendance_status?: string;
  call_sid?: string;
  call_status: string;
  parent_response?: string;
  absence_reason?: string | null;
  language: string;
  teacher_requested?: boolean;
  teacher_transfer_status?: string;
  call_start_time?: string | null;
  call_end_time?: string | null;
  call_duration?: number;
  started_at: string | null;
  answered_at: string | null;
  ended_at: string | null;
  duration: number;
  retry_count: number;
  created_at: string;
  transcripts: Transcript[];
  reason: AbsenceReason | null;
  transfer: TeacherTransfer | null;
  timeline?: TimelineEvent[];
}

export interface IoTDeviceStatus {
  device_id: string;
  status: string;
  wifi_status: string;
  ip_address: string;
  last_seen: string;
  current_operation: string;
  device_health: string;
  absent_count: number;
  oled_lines: string[];
}

export interface AnalyticsSummary {
  total_students: number;
  present_count: number;
  absent_count: number;
  calls_completed: number;
  no_response_count: number;
  responded_not_talked_count: number;
  reasons_received_count: number;
  teacher_requests_count: number;
  teacher_transfers_connected_count: number;
  attendance_percentage: number;
  parent_response_rate: number;
  no_response_rate: number;
  reasons_by_category: Record<string, number>;
  language_distribution: Record<string, number>;
}

export interface InitiatedStudentInfo {
  call_id: string;
  call_sid?: string;
  student_id: number;
  student_name: string;
  roll_number: number;
  parent_phone: string;
  call_status: string;
  language: string;
}

export interface ConfirmAndContactResult {
  success: boolean;
  mode: string;
  title: string;
  calls_enqueued: number;
  initiated_students: InitiatedStudentInfo[];
  first_student?: InitiatedStudentInfo;
  call_status: string;
  message: string;
}
