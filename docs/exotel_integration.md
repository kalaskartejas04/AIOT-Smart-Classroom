# Exotel Telephony Integration & Webhook Guide

## 1. Credentials Configuration (.env)

```ini
EXOTEL_MODE=mock # Switch to 'real' for production phone calling
EXOTEL_API_KEY=your_exotel_api_key
EXOTEL_API_TOKEN=your_exotel_api_token
EXOTEL_ACCOUNT_SID=your_exotel_account_sid
EXOTEL_CALLER_ID=08045678900
EXOTEL_VIRTUAL_NUMBER=08045678900
EXOTEL_WEBHOOK_URL=http://your-server-ip:8000/api/exotel/webhook
```

---

## 2. Webhook Endpoints

### 1. Inbound Applet Flow
- **Endpoint:** `POST /api/exotel/webhook`
- **Purpose:** Handles Exotel Passthru applet greeting and language selection.

### 2. Call Status Updates
- **Endpoint:** `POST /api/exotel/call-status`
- **Form Data Fields:**
  - `CallSid`: Unique Exotel call identifier
  - `Status`: `initiated`, `ringing`, `in-progress`, `completed`, `busy`, `no-answer`, `failed`
  - `Duration`: Total call duration in seconds

### 3. Teacher Transfer Callback
- **Endpoint:** `POST /api/exotel/transfer-status`
- **Purpose:** Only updates status to `TEACHER_CONNECTED` after Exotel confirms successful connection.
