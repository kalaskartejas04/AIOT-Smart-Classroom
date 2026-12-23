# Strict 10-State Call Flow State Machine

## 1. State Definitions

| # | Status | Telephony Provider State | Absence Reason Action |
| :--- | :--- | :--- | :--- |
| 1 | **`NOT_CALLED`** | Call record queued, not yet initiated. | No reason recorded. |
| 2 | **`CALLING`** | Exotel / Mock dialer is ringing parent. | Call in flight. |
| 3 | **`NO_RESPONSE`** | Unanswered, busy line, or timeout. | No reason created (displays `—`). |
| 4 | **`RESPONDED_NOT_TALKED`** | Answered, but immediate disconnect/silence. | Reason: `reason_status=NOT_PROVIDED`, `category=NULL`. |
| 5 | **`RESPONDED_REASON_GIVEN`** | Parent answered and provided absence reason. | Stores verbatim original text + English AI summary. |
| 6 | **`RESPONDED_TEACHER_REQUESTED`** | Parent requested to speak with teacher. | Triggers escalation confirmation workflow. |
| 7 | **`TEACHER_CONNECTING`** | Exotel bridging call to Madhuri Desai Mam. | Provider transfer pending. |
| 8 | **`TEACHER_CONNECTED`** | Telephony provider confirmed active bridge. | Madhuri Desai Mam connected to parent. |
| 9 | **`TEACHER_UNAVAILABLE`** | Teacher busy or transfer failed. | Fallback message recorded. |
| 10 | **`CALL_COMPLETED`** | Workflow finished, call terminated. | Audio duration and audit logs saved. |

---

## 2. Retry Logic Policy

- Configurable via `MAX_CALL_RETRIES` (Default: 3) and `RETRY_DELAY_SECONDS`.
- Applies strictly to `NO_RESPONSE` events.
- Does **NOT** retry automatically when `RESPONDED_NOT_TALKED` or `RESPONDED_REASON_GIVEN` occur.
