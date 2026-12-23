# System Architecture & Technical Design

## AIoT Smart Classroom Parent Communication Assistant
**Tagline:** *“One Attendance. One Call. Complete Communication.”*

---

## 1. High-Level Architecture Overview

The system bridges physical classroom hardware with cloud-based multilingual voice processing and automated telephony:

```
[ Teacher in Classroom ]
        │
        ├── (Push-to-Talk Voice Command or Dashboard Attendance)
        ▼
[ ESP32-S3 IoT Edge Terminal ]
  - SSD1306 128x64 OLED Display
  - INMP441 I2S Digital Microphone
  - Green / Red Status LEDs
  - Tactile Action Pushbuttons
        │
        ▼ (Wi-Fi HTTP REST & WebSockets)
[ FastAPI Backend Application ] (Port 8000)
        │
        ├── [ Attendance Ingestion & Confirmation Gate ]
        │
        ├── [ Multilingual AI Engine ] (English, Hindi, Marathi)
        │     - Speech Parsing & Number Extraction
        │     - Reason Classification (8 Categories)
        │     - Teacher Escalation Intent Detection
        │
        ├── [ Telephony Dispatch Layer ]
        │     - Exotel REST API Client (Outbound calls & bridging)
        │     - High-Fidelity Mock Engine (`EXOTEL_MODE=mock`)
        │
        └── [ PostgreSQL / SQLite Database ]
              - Students, Teachers, Attendance, Calls, Transcripts, Reasons, Transfers
        │
        ▼ (WebSockets / REST API)
[ React 18 + Vite + TypeScript Frontend ] (Port 5173)
  - Live Call Progression Matrix
  - Virtual ESP32-S3 Hardware Mirror
  - Interactive Demo Control Panel (Scenarios 1-4)
  - Daily OpenPyXL Excel Exporter
```

---

## 2. Component Breakdown

### A. IoT Edge Layer (ESP32-S3)
- Handles physical sensor and actuator interactions directly inside the classroom.
- Does **NOT** run heavy LLMs locally. Transmits speech audio / text over Wi-Fi to FastAPI.
- Displays live status updates (e.g. `Roll 24 ABSENT`, `CALLING PARENT...`, `TEACHER CONNECTED`) on an I2C OLED screen.
- Offers a Python Virtual Hardware Emulator (`iot/emulator/esp32_simulator.py`) for rapid offline testing.

### B. Core Application Layer (FastAPI)
- Modular service architecture:
  - `attendance_service.py`: Staging, voice command normalization, confirmation gate.
  - `ai_voice_service.py`: Multilingual NLU, reason categorization, teacher intent recognition.
  - `exotel_service.py`: Real Exotel API integration with webhook callbacks.
  - `mock_telephony_service.py`: Realistic 10-status mock simulation with configurable retries.
  - `iot_service.py`: Hardware device heartbeat, telemetry, and OLED buffer synchronization.
  - `report_service.py`: Automated OpenPyXL Excel reporting.

### C. Data Persistence Layer (SQLAlchemy)
- Relational schema enforcing foreign keys and cascade rules.
- Compatible with SQLite (local development) and PostgreSQL (production).

### D. Presentation Layer (React + TypeScript)
- Real-time reactive updates via WebSockets without browser reloading.
- Comprehensive UI matching futuristic EdTech aesthetics with dark/light themes.
