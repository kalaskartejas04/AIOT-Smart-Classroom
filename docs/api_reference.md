# REST API Reference Documentation

Interactive OpenAPI / Swagger documentation is available at:
`http://localhost:8000/docs`

## Key API Endpoints Summary

### Students & Teachers
- `GET /api/students`: List all active students with masked parent phone numbers.
- `GET /api/teachers/class-teacher`: Returns Class Teacher Madhuri Desai Mam (phone hidden).

### Attendance
- `GET /api/attendance?target_date=YYYY-MM-DD`: List attendance records with call and reason status.
- `POST /api/attendance/mark`: Mark single or batch roll numbers as PRESENT/ABSENT.
- `POST /api/attendance/voice-parse`: Parses voice commands in English, Hindi, and Marathi.
- `POST /api/attendance/confirm-and-contact`: Teacher confirmation gate to enqueue and start calling.

### Telephony & Calls
- `GET /api/calls`: Complete call history with transcripts and classified reasons.
- `GET /api/calls/live`: Returns active in-flight calls.
- `GET /api/calls/{call_id}`: Detailed call intelligence modal payload.

### IoT Edge Hardware
- `GET /api/iot/status`: Returns device health, OLED lines, LEDs, and absent count.
- `POST /api/iot/heartbeat`: Periodic heartbeat ping from ESP32.
- `POST /api/iot/command`: Physical button commands (`PTT_RECORD`, `CONFIRM_CALLS`, `CANCEL_CALLS`).

### Demo Simulation & Reports
- `POST /api/demo/run`: Triggers Scenarios 1-4 or custom simulation.
- `POST /api/demo/reset`: Cleans today's records for a fresh demonstration.
- `GET /api/reports/excel?target_date=YYYY-MM-DD`: Streams formatted `.xlsx` spreadsheet.
- `GET /api/analytics/summary`: Returns quantitative attendance and telephony breakdown.
