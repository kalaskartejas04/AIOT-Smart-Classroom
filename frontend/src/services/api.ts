import axios from 'axios';
import {
  Student,
  Teacher,
  AttendanceRecord,
  CallRecord,
  IoTDeviceStatus,
  AnalyticsSummary
} from '../types';

const API_BASE = '/api';

export const api = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Students
export const getStudents = async (): Promise<Student[]> => {
  const res = await api.get<Student[]>('/students');
  return res.data;
};

export const getStudent = async (id: number): Promise<Student> => {
  const res = await api.get<Student>(`/students/${id}`);
  return res.data;
};

// Teachers (Phone masked / excluded)
export const getTeachers = async (): Promise<Teacher[]> => {
  const res = await api.get<Teacher[]>('/teachers');
  return res.data;
};

export const getClassTeacher = async (): Promise<Teacher> => {
  const res = await api.get<Teacher>('/teachers/class-teacher');
  return res.data;
};

// Attendance
export const getAttendance = async (dateStr?: string): Promise<AttendanceRecord[]> => {
  const params = dateStr ? { target_date: dateStr } : {};
  const res = await api.get<AttendanceRecord[]>('/attendance', { params });
  return res.data;
};

export const markAttendance = async (
  rollNumbers: number[],
  status: 'ABSENT' | 'PRESENT' = 'ABSENT',
  dateStr?: string
) => {
  const res = await api.post('/attendance/mark', {
    roll_numbers: rollNumbers,
    status,
    date_str: dateStr,
    marked_by: 'TEACHER_DASHBOARD',
  });
  return res.data;
};

export const parseVoiceAttendance = async (commandText: string) => {
  const res = await api.post('/attendance/voice-parse', {
    command_text: commandText,
    language: 'auto',
  });
  return res.data;
};

export const confirmAndContactParents = async (dateStr?: string, rollNumbers?: number[]) => {
  const res = await api.post('/attendance/confirm-and-contact', {
    date_str: dateStr,
    roll_numbers: rollNumbers,
  });
  return res.data;
};

// Calls
export const getCalls = async (dateStr?: string, status?: string, limit?: number): Promise<CallRecord[]> => {
  const params: Record<string, string> = {};
  if (dateStr) params.target_date = dateStr;
  if (status) params.call_status = status;
  if (limit) params.limit = limit.toString();
  const res = await api.get<CallRecord[]>('/calls', { params });
  return res.data;
};

export const getLiveCalls = async (): Promise<CallRecord[]> => {
  const res = await api.get<CallRecord[]>('/calls/live');
  return res.data;
};

export const getCallDetail = async (callId: string): Promise<CallRecord> => {
  const res = await api.get<CallRecord>(`/calls/${callId}`);
  return res.data;
};

export interface CallUpdatePayload {
  absence_reason?: string;
  category?: string;
  reason_status?: string;
  notes?: string;
  call_status?: string;
  parent_response?: string;
  language?: string;
}

export const updateCall = async (callId: string, payload: CallUpdatePayload): Promise<CallRecord> => {
  const res = await api.patch<CallRecord>(`/calls/${callId}`, payload);
  return res.data;
};

// IoT Hardware
export const getIoTStatus = async (): Promise<IoTDeviceStatus> => {
  const res = await api.get<IoTDeviceStatus>('/iot/status');
  return res.data;
};

export const sendIoTCommand = async (action: string, payload?: any) => {
  const res = await api.post('/iot/command', { action, payload });
  return res.data;
};

// Analytics
export const getAnalyticsSummary = async (dateStr?: string): Promise<AnalyticsSummary> => {
  const params = dateStr ? { target_date: dateStr } : {};
  const res = await api.get<AnalyticsSummary>('/analytics/summary', { params });
  return res.data;
};

// Demo Simulation
export const runDemoScenario = async (params: {
  scenario_id?: string;
  roll_number?: number;
  call_outcome?: string;
  language?: string;
  reason_category?: string;
  parent_raw_speech?: string;
  teacher_requested?: boolean;
  transfer_result?: string;
}) => {
  const res = await api.post('/demo/run', params);
  return res.data;
};

export const resetDemoData = async () => {
  const res = await api.post('/demo/reset');
  return res.data;
};

// Excel Export URL
export const getExcelReportUrl = (dateStr?: string) => {
  return dateStr ? `/api/reports/excel?target_date=${dateStr}` : '/api/reports/excel';
};

// System Settings & Telephony Configuration
export const getSystemSettings = async () => {
  const res = await api.get('/settings');
  return res.data;
};

export const updateSystemSettings = async (settingsData: {
  telephony_provider?: string;
  twilio_mode?: string;
  twilio_account_sid?: string;
  twilio_auth_token?: string;
  twilio_phone_number?: string;
  exotel_mode?: string;
  exotel_api_key?: string;
  exotel_api_token?: string;
  exotel_account_sid?: string;
  exotel_caller_id?: string;
  max_retries?: number;
  mask_phone_numbers?: boolean;
}) => {
  const res = await api.post('/settings', settingsData);
  return res.data;
};

export const testTwilioConnection = async (credentials?: { account_sid?: string; auth_token?: string }) => {
  const res = await api.post('/settings/test-twilio', credentials || {});
  return res.data;
};

export const testExotelConnection = async () => {
  const res = await api.post('/settings/test-exotel');
  return res.data;
};

// Twilio SMS Absence Notification
export interface SendAbsenceSMSPayload {
  roll_number?: number;
  student_name?: string;
  to_phone?: string;
  sign_off?: string;
  custom_message?: string;
}

export const sendAbsenceSMS = async (payload?: SendAbsenceSMSPayload) => {
  const res = await api.post('/attendance/send-absence-sms', payload || { roll_number: 59 });
  return res.data;
};
