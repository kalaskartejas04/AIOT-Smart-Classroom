# AIoT Smart Classroom Parent Communication Assistant

> **Tagline:** *“One Attendance. One Call. Complete Communication.”*  
> **Core Pillars:** AI + IoT + Voice AI + Exotel Telephony + Multilingual Communication + Attendance + Parent Communication + Teacher Escalation

---

## 1. Project Overview

The **AIoT Smart Classroom Parent Communication Assistant** is an end-to-end, production-style physical-to-cloud prototype designed for educational institutions. When a teacher marks students absent—either via the physical ESP32-S3 hardware unit or web dashboard—the system validates the records and, upon teacher confirmation (**`[ CONFIRM & CONTACT PARENTS ]`**), automatically places outbound multilingual voice calls to parents via Exotel.

An intelligent conversational voice assistant speaks with parents in **English, Hindi, or Marathi**, accurately extracts and classifies absence reasons without hallucinating, and seamlessly bridges parents to Class Teacher **Madhuri Desai Mam** when escalated.

---

## 2. Problem Statement

In contemporary classrooms, monitoring absenteeism and reaching out to guardians presents severe pain points:
- **Instructional Time Lost:** Teachers lose valuable lecture minutes manually messaging or dialing parents.
- **Language Barriers:** In multilingual regions (e.g. Maharashtra), parents frequently struggle with English-only automated IVRs or SMS notifications.
- **Unverified Records:** Standard systems classify disconnected or silent calls as "No Response" or invent unverified reasons.
- **Teacher Privacy:** Directly giving teachers' personal phone numbers to parents leads to after-hours calls and privacy violations.

---

## 3. Proposed Solution

A unified AIoT hardware-software ecosystem:
1. **At the Edge:** Classroom ESP32-S3 IoT controller with microphone, OLED display, status LEDs, and physical pushbuttons.
2. **At the Core:** FastAPI async backend managing database persistence, confirmation gates, and multilingual NLU.
3. **In Telephony:** Exotel telephony service with strict 10-state call tracking and complete offline mock simulation.
4. **On the Dashboard:** Real-time WebSocket live monitoring, teacher escalation logs, OpenPyXL Excel reports, and interactive demo controls.

---

## 4. Architecture

```
[ Teacher in Classroom ]
        │
        ├── (Voice command or Dashboard Attendance)
        ▼
[ ESP32-S3 Edge Terminal ] (I2C OLED, Buttons, LEDs, I2S Mic)
        │
        ▼ (Wi-Fi REST / WebSockets)
[ FastAPI Backend (Port 8000) ]
        │
        ├── Attendance Ingestion & Confirmation Gate
        ├── Multilingual AI Engine (English, Hindi, Marathi)
        ├── Exotel Telephony / Mock Telephony Simulation Engine
        └── SQLite / PostgreSQL Database
        │
        ▼ (WebSockets / REST API)
[ React 18 + Vite Frontend (Port 5173) ]
  - Live Call Matrix, Virtual OLED mirror, Analytics, Excel Export
```

---

## 5. Hardware Requirements

- **ESP32-S3 DevKit-C** (Xtensa 32-bit dual-core processor)
- **SSD1306 OLED Display** (128x64 I2C display: SDA GPIO 8, SCL GPIO 9)
- **INMP441 I2S Digital MEMS Microphone** (WS GPIO 15, SD GPIO 16, SCK GPIO 17)
- **3x Tactile Pushbuttons**:
  - Button 1 (GPIO 4): Push-to-Talk / Mark Absent Voice Trigger
  - Button 2 (GPIO 5): Confirm Attendance & Contact Parents
  - Button 3 (GPIO 6): Cancel / Emergency Stop Calling
- **Status LEDs**:
  - Green LED (GPIO 1): System Online / Standby Ready
  - Red LED (GPIO 2): Calling in Progress / Queue Active
- **Virtual Hardware Emulator**: Complete terminal emulator (`iot/emulator/esp32_simulator.py`) for offline demonstrations.

---

## 6. Software Stack

- **Backend:** Python 3.11, FastAPI, Uvicorn, SQLAlchemy 2.0, Pydantic v2, OpenPyXL, WebSockets, PyTest.
- **Frontend:** React 18, Vite, TypeScript, Tailwind CSS, Lucide React.
- **Database:** SQLite (default zero-friction local storage) or PostgreSQL.
- **Telephony:** Exotel REST API client + High-fidelity mock engine (`EXOTEL_MODE=mock`).
- **IoT Firmware:** C++/Arduino with Adafruit SSD1306 and ArduinoJson.

---

## 7. AI Workflow & Multilingual Engine

Supports strictly three languages: **English, Hindi, and Marathi**.

### A. Voice Attendance Ingestion
- English: *"Roll number 24 is absent"* or *"Roll numbers 12, 18 and 24 are absent"*.
- Marathi: *"रोल नंबर 24 गैरहजर आहे"* or *"रोल नंबर 12, 18 आणि 24 गैरहजर आहेत"*.
- Hindi: *"रोल नंबर 24 अनुपस्थित है"* or *"रोल नंबर 12, 18 और 24 अनुपस्थित हैं"*.

### B. Absence Reason Categorization (Priority 13 & Data Model Fix)
Extracts absence reasons into strict fields:
- `reason_status`: `GIVEN` | `NOT_PROVIDED`
- `category`: `HEALTH`, `FAMILY`, `PERSONAL`, `TRANSPORTATION`, `ACADEMIC_COLLEGE`, `EMERGENCY`, `OTHER`, or `NULL`
- **Stores verbatim original parent speech** in their native language alongside an English AI summary.
- **Never invents a reason** if the parent answered but remained silent or hung up.

---

## 8. Strict 10-State Call Status Model

1. **`NOT_CALLED`**: Queued, call has not yet been attempted.
2. **`CALLING`**: Ringing parent's phone.
3. **`NO_RESPONSE`**: Unanswered, busy, or timeout (Reason: `—`).
4. **`RESPONDED_NOT_TALKED`**: Parent answered but hung up / silence (Reason: `Not Provided`, Category: `NULL`).
5. **`RESPONDED_REASON_GIVEN`**: Parent answered and provided an actual reason.
6. **`RESPONDED_TEACHER_REQUESTED`**: Parent requested to speak with Class Teacher Madhuri Desai Mam.
7. **`TEACHER_CONNECTING`**: Telephony provider bridging the parent to the teacher.
8. **`TEACHER_CONNECTED`**: Only updated after provider explicitly confirms active connection.
9. **`TEACHER_UNAVAILABLE`**: Teacher could not be connected.
10. **`CALL_COMPLETED`**: Entire communication cycle finished.

---

## 9. Exotel Integration & Webhooks

- Service: `backend/app/services/exotel_service.py`
- Endpoints:
  - `POST /api/exotel/webhook` (Inbound applet flow)
  - `POST /api/exotel/call-status` (Status tracking: initiated, ringing, answered, completed)
  - `POST /api/exotel/transfer-status` (Teacher connection confirmation callback)

---

## 10. Database Schema

- `students` (50 pre-seeded students, preferred languages, masked parent phones)
- `teachers` (Configured with Class Teacher **Madhuri Desai Mam**, phone strictly protected)
- `parent_contacts` (Parent names, relationships, primary contact status)
- `attendance` (Daily presence/absence records)
- `calls` (UUID call IDs, exact 10 call statuses, timestamps, retry counts)
- `call_transcripts` (Speaker: AI / Parent / System, message text, timestamps)
- `absence_reasons` (Status: GIVEN/NOT_PROVIDED, category, original text, summary)
- `teacher_transfers` (Pending, Connecting, Connected, Unavailable, connection timestamp)
- `iot_devices` (Device ID, health, OLED 4-line buffer mirror, LED states)
- `audit_logs` (Security and compliance audit trail)

---

## 11. ESP32 Setup & Flashing

1. Open `iot/esp32_firmware/esp32_classroom_assistant.ino` in Arduino IDE or PlatformIO.
2. Install required libraries: `Adafruit SSD1306`, `Adafruit GFX`, `ArduinoJson`.
3. Update Wi-Fi credentials in `config.h`:
   ```cpp
   #define WIFI_SSID     "Your_WiFi_SSID"
   #define WIFI_PASSWORD "Your_Password"
   #define BACKEND_HOST  "192.168.1.50"
   ```
4. Connect ESP32-S3 via USB-C and flash the board.
5. Alternatively, run the Virtual Emulator:
   ```bash
   python iot/emulator/esp32_simulator.py
   ```

---

## 12. Environment Variables (.env)

```ini
ENVIRONMENT=development
DATABASE_URL=sqlite:///./smart_classroom.db

# Class Teacher (Strictly Protected)
CLASS_TEACHER_NAME="Madhuri Desai Mam"
CLASS_TEACHER_PHONE="+12065550100"

# Telephony Mode ('mock' for demo simulation, 'real' for Exotel)
EXOTEL_MODE=mock
EXOTEL_API_KEY=mock_exotel_key
EXOTEL_API_TOKEN=mock_exotel_token
EXOTEL_ACCOUNT_SID=mock_account_sid
EXOTEL_CALLER_ID=08045678900
EXOTEL_VIRTUAL_NUMBER=08045678900

# Retries & Hardware
MAX_CALL_RETRIES=3
IOT_DEVICE_ID=CLASSROOM_01
```

---

## 13. Mock Telephony Mode

When `EXOTEL_MODE=mock`, the complete application runs without external API credentials or telephony charges. The dashboard clearly indicates:  
**“MOCK MODE (Full demo simulation without external API credentials)”**.

---

## 14. Real Exotel Setup

To make live phone calls to parents:
1. Set `EXOTEL_MODE=real` in `.env`.
2. Input valid `EXOTEL_API_KEY`, `EXOTEL_API_TOKEN`, `EXOTEL_ACCOUNT_SID`, and `EXOTEL_CALLER_ID`.
3. Set your public webhook URL in `EXOTEL_WEBHOOK_URL` (using ngrok or cloud domain).

---

## 15. Running the Project

### Step 1: Start Backend (FastAPI)
```bash
# In project root:
backend\venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000
```
- API Docs / Swagger: `http://localhost:8000/docs`

### Step 2: Start Frontend (React + Vite)
```bash
# In frontend folder:
cd frontend
npm run dev
```
- Web Application: `http://localhost:5173`

### Step 3: Run Virtual ESP32 Emulator (Optional)
```bash
backend\venv\Scripts\python.exe iot/emulator/esp32_simulator.py
```

### Step 4: Run Automated Tests
```bash
set PYTHONPATH=. && backend\venv\Scripts\pytest.exe backend\tests
```

---

## 16. Demo Workflow & Standard Scenarios

Use the **Demo Control Panel** in the top navbar to trigger any of the 4 standard validation cases:

### Scenario 1: Swarupa Chavare (Roll 24) — Marathi | Health Reason | Teacher Escalation
- Teacher marks Roll 24 absent → Clicks `[ CONFIRM & CONTACT PARENTS ]`.
- Parent answers in Marathi: *“त्याला ताप आहे म्हणून तो आज कॉलेजला आला नाही.”*
- Status: `RESPONDED_REASON_GIVEN` (Category: `HEALTH`).
- Parent requests: *“मला माधुरी देशाई मॅडमशी बोलायचं आहे.”*
- Status: `RESPONDED_TEACHER_REQUESTED` → `TEACHER_CONNECTING` → `TEACHER_CONNECTED`.

### Scenario 2: Siddhi Deshmukh (Roll 31) — No Response & Retries
- Parent never answers → System attempts 3 calls.
- Final Status: `NO_RESPONSE` (Attempt 3). Reason: `—`.

### Scenario 3: Prem Ghole (Roll 42) — Responded — Not Talked
- Parent answers: *"Hello?"* then disconnects immediately.
- Status: `RESPONDED_NOT_TALKED`. Reason Status: `NOT_PROVIDED`, Category: `NULL`.

### Scenario 4: Akshita Gundedwad (Roll 45) — Hindi | Family Reason | No Transfer
- Parent answers in Hindi: *“उसे परिवार के कार्यक्रम में जाना था।”*
- Status: `RESPONDED_REASON_GIVEN` (Category: `FAMILY`). Teacher Request: `No`.

---

## 17. Future Scope

- Integration with college ERP systems (Moodle, Canvas, Blackboard).
- WhatsApp summary notifications sent alongside voice recordings.
- Multi-classroom mesh topology with dozens of ESP32-S3 edge nodes.
