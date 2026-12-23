import asyncio
from typing import Dict, Any, Optional
import logging
from backend.app.core.config import settings
from backend.app.core.database import SessionLocal
from backend.app.services.twilio_service import TwilioService
from backend.app.services.mock_telephony_service import MockTelephonyService

logger = logging.getLogger("smart_classroom.telephony")

class TelephonyService:
    """
    Unified Telephony Gateway.
    Abstracts telephony providers and dispatches between:
    - MOCK MODE: Offline high-fidelity simulation engine
    - TWILIO MODE: Outbound carrier calls via Twilio REST API
    """

    @classmethod
    def get_mode(cls) -> str:
        return getattr(settings, "TWILIO_MODE", "mock").lower()

    @classmethod
    def is_real_mode(cls) -> bool:
        return cls.get_mode() == "real"

    @classmethod
    def initiate_parent_call(
        cls,
        parent_phone: str,
        student_name: str = "Student",
        language: str = "auto",
        call_id: str = "",
        roll_number: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Routes call initiation through either Mock Simulation or Twilio Voice API.
        """
        mode = cls.get_mode()
        logger.info(f"[TelephonyService] Mode={mode.upper()} - Initiating call for {student_name} ({parent_phone})")

        if mode == "real":
            # 1. Twilio Mode (Real Carrier Outbound Call)
            res = TwilioService.initiate_parent_call(
                parent_phone=parent_phone,
                student_name=student_name,
                language=language,
                custom_field=call_id,
                roll_number=roll_number
            )
            if res.get("success"):
                return res
            
            # In REAL mode, do NOT silently fall back to MOCK!
            err_msg = res.get("error", "Twilio outbound call rejected or failed.")
            logger.error(f"[TelephonyService] Twilio call failed in REAL mode: {err_msg}")
            return {
                "success": False,
                "mode": "real",
                "call_status": "failed",
                "error": err_msg,
                "message": f"Twilio call failed: {err_msg}. Please check caller ID verification or Twilio balance."
            }
        else:
            # 2. Mock Mode (Simulation Engine)
            cls._trigger_simulation(call_id=call_id, language=language, roll_number=roll_number)
            return {
                "success": True,
                "mode": "mock",
                "call_sid": f"CA_mock_{hash(parent_phone) % 10000000}",
                "status": "in-progress",
                "message": "MOCK MODE: Interactive simulation running on dashboard."
            }

    @classmethod
    def _trigger_simulation(cls, call_id: str, language: str = "auto", roll_number: Optional[int] = None):
        """
        Launches background async simulation adhering to the 10-state call lifecycle.
        """
        scenario = "RESPONDED_REASON_GIVEN"
        teacher_req = False
        category = "HEALTH"
        raw_speech = None

        if roll_number == 24:
            scenario = "RESPONDED_REASON_GIVEN"
            teacher_req = getattr(settings, "TEACHER_TRANSFER_ENABLED", False)
            category = "HEALTH"
            raw_speech = "त्याला ताप आहे म्हणून तो आज कॉलेजला आला नाही."
        elif roll_number == 31:
            scenario = "NO_RESPONSE"
        elif roll_number == 42:
            scenario = "RESPONDED_NOT_TALKED"
        elif roll_number == 45:
            scenario = "RESPONDED_REASON_GIVEN"
            category = "FAMILY"
            raw_speech = "उसे परिवार के कार्यक्रम में जाना था।"

        if not getattr(settings, "TEACHER_TRANSFER_ENABLED", False):
            teacher_req = False

        asyncio.create_task(
            MockTelephonyService.simulate_call_workflow(
                db_factory=SessionLocal,
                call_id=call_id,
                scenario=scenario,
                language=language if language != "auto" else "English",
                custom_reason_category=category,
                parent_raw_speech=raw_speech,
                request_teacher=teacher_req,
                transfer_result="CONNECTED"
            )
        )

    @classmethod
    def transfer_to_teacher(cls, call_sid: str) -> Dict[str, Any]:
        """
        Bridges parent call to Class Teacher Prof. Madhuri Desai.
        """
        if not getattr(settings, "TEACHER_TRANSFER_ENABLED", False):
            return {
                "success": False,
                "disabled": True,
                "mode": cls.get_mode(),
                "transfer_status": "DISABLED",
                "message": "Teacher transfer is disabled for demo"
            }

        if cls.is_real_mode():
            return TwilioService.transfer_to_teacher(call_sid)
        return {
            "success": True,
            "mode": "mock",
            "transfer_status": "CONNECTING",
            "message": "Teacher transfer initiated in mock engine."
        }
