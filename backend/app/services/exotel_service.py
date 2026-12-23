import requests
from typing import Dict, Any, Optional
import logging
from backend.app.core.config import settings

logger = logging.getLogger("smart_classroom.exotel")

class ExotelService:
    """
    Exotel Telephony Integration Service.
    Supports real Exotel API calls with credential verification and webhook handling.
    """

    @classmethod
    def get_auth(cls):
        return (settings.EXOTEL_API_KEY, settings.EXOTEL_API_TOKEN)

    @classmethod
    def get_base_url(cls):
        return f"https://api.exotel.com/v1/Accounts/{settings.EXOTEL_ACCOUNT_SID}"

    @classmethod
    def initiate_parent_call(cls, parent_phone: str, custom_field: str = "") -> Dict[str, Any]:
        """
        Initiates an automated outbound voice call to parent using Exotel REST API.
        Does not falsely claim success without provider response.
        """
        if settings.EXOTEL_MODE == "mock":
            logger.info(f"[MOCK EXOTEL] Call requested for {parent_phone}")
            return {
                "success": True,
                "mode": "mock",
                "call_sid": f"mock_call_{hash(parent_phone) % 1000000}",
                "status": "in-progress",
                "message": "Full demo simulation without external API credentials."
            }

        # Sanitize Indian phone number for Exotel (e.g. 0XXXXXXXXXX)
        clean_phone = parent_phone.strip().replace(" ", "").replace("-", "")
        if clean_phone.startswith("+91"):
            clean_phone = "0" + clean_phone[3:]
        elif not clean_phone.startswith("0") and len(clean_phone) == 10:
            clean_phone = "0" + clean_phone

        url = f"{cls.get_base_url()}/Calls/connect.json"
        payload = {
            "From": clean_phone,
            "CallerId": settings.EXOTEL_CALLER_ID,
            "CallType": "trans",
            "CustomField": custom_field
        }
        
        # If public webhook URL is configured, connect to flow; otherwise connect to teacher phone
        if "localhost" not in settings.EXOTEL_WEBHOOK_URL:
            payload["Url"] = f"{settings.EXOTEL_WEBHOOK_URL}/flow"
            payload["StatusCallback"] = f"{settings.EXOTEL_WEBHOOK_URL}/call-status"
        else:
            # Connect two numbers: Parent <-> Teacher
            teacher_phone = settings.CLASS_TEACHER_PHONE.strip().replace(" ", "").replace("-", "")
            if teacher_phone.startswith("+91"):
                teacher_phone = "0" + teacher_phone[3:]
            elif not teacher_phone.startswith("0") and len(teacher_phone) == 10:
                teacher_phone = "0" + teacher_phone
            payload["To"] = teacher_phone

        try:
            response = requests.post(url, auth=cls.get_auth(), data=payload, timeout=10)
            if response.status_code in [200, 201]:
                data = response.json().get("Call", {})
                logger.info(f"Exotel call connected successfully! SID: {data.get('Sid')}")
                return {
                    "success": True,
                    "mode": "real",
                    "call_sid": data.get("Sid"),
                    "status": data.get("Status"),
                    "raw": data
                }
            else:
                try:
                    err_json = response.json()
                    err_msg = err_json.get("RestException", {}).get("Message") or response.text
                except Exception:
                    err_msg = response.text
                logger.error(f"Exotel call failed: HTTP {response.status_code} - {err_msg}")
                return {
                    "success": False,
                    "mode": "real",
                    "status": "failed",
                    "status_code": response.status_code,
                    "error": err_msg
                }
        except Exception as e:
            logger.exception("Error connecting to Exotel API")
            return {
                "success": False,
                "mode": "real",
                "status": "failed",
                "error": str(e)
            }

    @classmethod
    def transfer_to_teacher(cls, call_sid: str) -> Dict[str, Any]:
        """
        Requests Exotel to bridge/transfer the parent to Class Teacher Madhuri Desai Mam.
        Uses securely stored teacher phone.
        """
        teacher_phone = settings.CLASS_TEACHER_PHONE
        if settings.EXOTEL_MODE == "mock":
            logger.info(f"[MOCK EXOTEL] Transfer requested to teacher for Call SID {call_sid}")
            return {
                "success": True,
                "mode": "mock",
                "transfer_status": "CONNECTING",
                "message": "Teacher transfer initiated in mock engine."
            }

        url = f"{cls.get_base_url()}/Calls/{call_sid}.json"
        payload = {
            "Action": "transfer",
            "To": teacher_phone,
            "StatusCallback": f"{settings.EXOTEL_WEBHOOK_URL}/transfer-status"
        }

        try:
            response = requests.post(url, auth=cls.get_auth(), data=payload, timeout=10)
            if response.status_code == 200:
                return {
                    "success": True,
                    "mode": "real",
                    "transfer_status": "CONNECTING",
                    "data": response.json()
                }
            else:
                return {
                    "success": False,
                    "mode": "real",
                    "transfer_status": "UNAVAILABLE",
                    "error": response.text
                }
        except Exception as e:
            logger.exception("Error initiating teacher transfer via Exotel")
            return {
                "success": False,
                "mode": "real",
                "transfer_status": "UNAVAILABLE",
                "error": str(e)
            }

    @classmethod
    def parse_call_status_webhook(cls, form_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parses Exotel call-status webhook callback.
        Maps Exotel telephony statuses to strict system statuses:
        - initiated/ringing -> CALLING
        - no-answer/busy/failed -> NO_RESPONSE
        - in-progress/completed -> provider dependent
        """
        exotel_status = form_data.get("Status", "").lower()
        call_sid = form_data.get("CallSid") or form_data.get("Sid")
        duration = int(form_data.get("Duration", 0))

        mapped_status = "CALLING"
        if exotel_status in ["no-answer", "busy", "failed"]:
            mapped_status = "NO_RESPONSE"
        elif exotel_status == "completed":
            mapped_status = "CALL_COMPLETED"
        elif exotel_status == "in-progress":
            mapped_status = "CALLING"

        return {
            "call_sid": call_sid,
            "raw_status": exotel_status,
            "mapped_status": mapped_status,
            "duration": duration
        }
