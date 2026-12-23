import os
import requests
from typing import Dict, Any, Optional, Tuple, Union
from datetime import date
import logging
from xml.sax.saxutils import escape
from urllib.parse import quote_plus
from backend.app.core.config import settings
from backend.app.services.ai_voice_service import AIVoiceService

logger = logging.getLogger("smart_classroom.twilio")

class TwilioService:
    """
    Twilio Telephony Integration Service.
    Supports real Twilio API calls with natural multilingual voice prompts
    (Marathi, Hindi, English), zero technical jargon, multi-turn reason gathering,
    and secure teacher transfers.
    """

    @classmethod
    def get_public_base_url(cls) -> str:
        # Check current working directory and project root
        candidates = [
            os.path.join(os.getcwd(), "current_tunnel_url.txt"),
            os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), "current_tunnel_url.txt")
        ]
        for tunnel_file in candidates:
            if os.path.exists(tunnel_file):
                try:
                    with open(tunnel_file, "r", encoding="utf-8") as f:
                        u = f.read().strip()
                        if u.startswith("https://"):
                            return u.rstrip("/")
                except Exception:
                    pass
        return getattr(settings, "TWILIO_PUBLIC_BASE_URL", "https://pop-danny-tale-seller.trycloudflare.com").rstrip("/")

    @classmethod
    def get_auth(cls, account_sid: Optional[str] = None, auth_token: Optional[str] = None) -> Tuple[str, str]:
        sid = account_sid or settings.TWILIO_ACCOUNT_SID
        token = auth_token or settings.TWILIO_AUTH_TOKEN
        return (sid, token)

    @classmethod
    def format_e164(cls, phone: str) -> str:
        clean = phone.strip().replace(" ", "").replace("-", "").replace("(", "").replace(")", "")
        if clean.startswith("+"):
            return clean
        if clean.startswith("0") and len(clean) == 11:
            return "+91" + clean[1:]
        if len(clean) == 10:
            return "+91" + clean
        return "+" + clean

    @classmethod
    def resolve_lang(cls, language: str) -> Tuple[str, str, str]:
        """
        Maps requested language to (Language Name, Polly/Google Say Language, Gather Language)
        """
        l = (language or "").lower()
        if "mr" in l or "marathi" in l:
            return "Marathi", "mr-IN", "mr-IN"
        elif "hi" in l or "hindi" in l:
            return "Hindi", "hi-IN", "hi-IN"
        else:
            return "English", "en-IN", "en-IN"

    @classmethod
    def get_voice_for_lang(cls, language: str) -> str:
        """
        Returns the appropriate Twilio Text-to-Speech voice identifier for the requested language:
        - Marathi (mr / mr-IN): Google.mr-IN-Standard-A (Polly voices do not support Marathi in Twilio)
        - Hindi (hi / hi-IN): Polly.Aditi
        - English (en / en-IN): Polly.Aditi
        """
        l = (language or "").lower()
        if "mr" in l or "marathi" in l:
            return "Google.mr-IN-Standard-A"
        elif "hi" in l or "hindi" in l:
            return "Polly.Aditi"
        else:
            return "Polly.Aditi"

    @classmethod
    def format_spoken_student_name(cls, student_name: str, language: str = "mr") -> str:
        """
        Dynamically converts database student name (e.g. 'KADAM PRATIK TANAJI')
        into a natural spoken name (e.g. 'प्रतिक कदम' for Marathi, 'Pratik Kadam' for English).
        """
        if not student_name or student_name.strip().lower() in ["student", "unknown", "—", ""]:
            return ""
        
        parts = student_name.strip().split()
        MARATHI_NAME_MAP = {
            "KADAM": "कदम", "PRATIK": "प्रतीक", "TANAJI": "तानाजी",
            "SAHIL": "साहिल", "MOHAN": "मोहन", "SHUBHAM": "शुभम", "BADE": "बडे",
            "AAJINATH": "आजिनाथ", "ONKAR": "ओंकार", "BAHIRE": "बाहीरे", "ABASAHEB": "आबासाहेब",
            "ABHAY": "अभय", "BANDAL": "बांदल", "SHARAD": "शरद", "SNEHA": "स्नेहा",
            "BANKAR": "बाणकर", "SANJAY": "संजय", "TEJAS": "तेजस", "BARATE": "बऱ्हाटे",
            "RAHUL": "राहुल", "PRASAD": "प्रसाद", "BARKADE": "बरकडे", "SADHU": "साधू",
            "YASH": "यश", "BATAWALE": "बातावले", "RAJESH": "राजेश", "VIVEK": "विवेक",
            "BELHEKAR": "बेल्हेकर", "BABASAHEB": "बाबासाहेब", "AKANKSHA": "आकांक्षा",
            "BHARAM": "भारम", "BAJIRAO": "बाजिराव", "SARTHAK": "सार्थक", "SHREERANG": "श्रीरंग",
            "CHAVARE": "चव्हाणे", "SWARUPA": "स्वरूपा", "DESHMUKH": "देशमुख", "SIDDHI": "सिद्धी",
            "GHOLE": "घोळे", "PREM": "प्रेम", "GUNDEDWAD": "गुंदेवाड", "AKSHITA": "अक्षिता",
            "WAGHMARE": "वाघमारे", "SHRIKANT": "श्रीकांत"
        }
        
        if len(parts) >= 3:
            surname, first_name, middle_name = parts[0], parts[1], parts[2]
            eng_spoken = f"{first_name.capitalize()} {surname.capitalize()}"
            if "mr" in (language or "").lower() or "hi" in (language or "").lower():
                mr_first = MARATHI_NAME_MAP.get(first_name.upper())
                mr_surname = MARATHI_NAME_MAP.get(surname.upper())
                if mr_first and mr_surname:
                    return f"{mr_first} {mr_surname}"
                elif mr_first:
                    return f"{mr_first} {surname.capitalize()}"
                return eng_spoken
            return eng_spoken
            
        elif len(parts) == 2:
            p1, p2 = parts[0], parts[1]
            SURNAMES = {
                "KADAM", "BADE", "BAHIRE", "BANDAL", "BANKAR", "BARATE", "BARKADE",
                "BATAWALE", "BELHEKAR", "BHARAM", "CHAVARE", "DESHMUKH", "GHOLE",
                "GUNDEDWAD", "WAGHMARE"
            }
            # Detect if surname is first or second
            if p1.upper() in SURNAMES and p2.upper() not in SURNAMES:
                first, surname = p2, p1
            else:
                first, surname = p1, p2

            eng_spoken = f"{first.capitalize()} {surname.capitalize()}"
            if "mr" in (language or "").lower() or "hi" in (language or "").lower():
                mr_first = MARATHI_NAME_MAP.get(first.upper())
                mr_surname = MARATHI_NAME_MAP.get(surname.upper())
                if mr_first and mr_surname:
                    return f"{mr_first} {mr_surname}"
                elif mr_first:
                    return f"{mr_first} {surname.capitalize()}"
                return eng_spoken
            return eng_spoken
        return student_name

    @classmethod
    def to_devanagari_num(cls, num: Any) -> str:
        if num is None or num == "":
            return ""
        digits_map = {"0": "०", "1": "१", "2": "२", "3": "३", "4": "४", "5": "५", "6": "६", "7": "७", "8": "८", "9": "९"}
        return "".join(digits_map.get(c, c) for c in str(num))

    @classmethod
    def build_step1_initial_twiml(
        cls,
        student_name: str = "Student",
        target_date: Optional[date] = None,
        language: str = "mr",
        call_id: str = "",
        public_base_url: str = "",
        roll_number: Optional[int] = None
    ) -> str:
        """
        Step 1 — Initial Call Greeting
        Natural greeting introducing AI attendance assistant from Navsahyadri Group of Institutions.
        Strictly no technical jargon or URLs.
        """
        lang_name, say_lang, gather_lang = cls.resolve_lang(language)
        base_url = (public_base_url or cls.get_public_base_url()).rstrip("/")
        action_url = f"{base_url}/api/twilio/parent-reason?call_id={escape(call_id)}&amp;lang={say_lang}&amp;name={quote_plus(student_name)}"

        spoken_name = cls.format_spoken_student_name(student_name, language=language)
        safe_name = escape(spoken_name) if spoken_name else ""

        roll_mr = cls.to_devanagari_num(roll_number) if roll_number else ""
        roll_suffix_mr = f", रोल नंबर {roll_mr}" if roll_mr else ""
        roll_suffix_en = f", Roll Number {roll_number}" if roll_number else ""
        roll_suffix_hi = f", रोल नंबर {roll_number}" if roll_number else ""

        if lang_name == "Marathi":
            if safe_name:
                greeting = (
                    f"नमस्कार. मी नवसह्याद्री ग्रुप ऑफ इन्स्टिट्यूशन्सचा AI अटेंडन्स असिस्टंट बोलत आहे. "
                    f"आपला पाल्य {safe_name}{roll_suffix_mr}, "
                    f"आज गैरहजर नोंदवला गेला आहे. "
                    f"कृपया गैरहजेरीचे कारण सांगाल का?"
                )
            else:
                greeting = (
                    f"नमस्कार. मी नवसह्याद्री ग्रुप ऑफ इन्स्टिट्यूशन्सचा AI अटेंडन्स असिस्टंट बोलत आहे. "
                    f"आपल्या पाल्याची आज गैरहजर नोंद झाली आहे. "
                    f"कृपया गैरहजेरीचे कारण सांगाल का?"
                )
            retry_prompt = "माफ करा, मला आपले उत्तर स्पष्टपणे ऐकू आले नाही. कृपया आपल्या पाल्याच्या अनुपस्थितीचे कारण सांगा."
            silence_farewell = "कोणताही प्रतिसाद मिळाला नाही. नोंद अद्ययावत केली आहे. धन्यवाद."
        elif lang_name == "Hindi":
            if safe_name:
                greeting = (
                    f"नमस्ते। मैं नवसह्याद्री ग्रुप ऑफ इंस्टीट्यूशन्स का AI अटेंडेंस असिस्टेंट बोल रहा हूँ। "
                    f"आपका बच्चा {safe_name}{roll_suffix_hi}, "
                    f"आज अनुपस्थित दर्ज किया गया है। "
                    f"कृपया अनुपस्थिति का कारण बताएं।"
                )
            else:
                greeting = (
                    f"नमस्ते। मैं नवसह्याद्री ग्रुप ऑफ इंस्टीट्यूशन्स का AI अटेंडेंस असिस्टेंट बोल रहा हूँ। "
                    f"आपके बच्चे की आज अनुपस्थिति दर्ज की गई है। "
                    f"कृपया अनुपस्थिति का कारण बताएं।"
                )
            retry_prompt = "माफ कीजिये, मुझे आपकी आवाज़ साफ़ सुनाई नहीं दी। कृपया अनुपस्थिति का कारण बताएं।"
            silence_farewell = "कोई प्रतिक्रिया नहीं मिली। रिकॉर्ड अपडेट कर दिया गया है। धन्यवाद।"
        else:
            if safe_name:
                greeting = (
                    f"Hello. This is the AI attendance assistant from Navsahyadri Group of Institutions. "
                    f"Your child {safe_name}{roll_suffix_en}, "
                    f"has been marked absent today. "
                    f"Could you please tell us the reason for the absence?"
                )
            else:
                greeting = (
                    f"Hello. This is the AI attendance assistant from Navsahyadri Group of Institutions. "
                    f"Your child has been marked absent today. "
                    f"Could you please tell us the reason for the absence?"
                )
            retry_prompt = "Sorry, I could not hear you clearly. Could you please state the reason for your child's absence?"
            silence_farewell = "No response received. The attendance record has been updated. Thank you."

        voice = cls.get_voice_for_lang(language)
        return f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Gather input="speech" action="{action_url}" method="POST" speechTimeout="auto" speechModel="phone_call" language="{gather_lang}" timeout="8">
        <Say voice="{voice}" language="{say_lang}">{greeting}</Say>
    </Gather>
    <Say voice="{voice}" language="{say_lang}">{retry_prompt}</Say>
    <Gather input="speech" action="{action_url}" method="POST" speechTimeout="auto" speechModel="phone_call" language="{gather_lang}" timeout="6"/>
    <Say voice="{voice}" language="{say_lang}">{silence_farewell}</Say>
    <Hangup/>
</Response>"""

    @classmethod
    def build_step3_teacher_prompt_twiml(
        cls,
        language: str = "mr",
        call_id: str = "",
        public_base_url: str = ""
    ) -> str:
        """
        Step 3 — Class Teacher Transfer Prompt (Section 5)
        Acknowledges recorded reason and asks if parent wants to speak with class teacher.
        """
        lang_name, say_lang, gather_lang = cls.resolve_lang(language)
        voice = cls.get_voice_for_lang(language)
        base_url = (public_base_url or cls.get_public_base_url()).rstrip("/")
        action_url = f"{base_url}/api/twilio/teacher-prompt?call_id={escape(call_id)}&amp;lang={say_lang}"

        if lang_name == "Marathi":
            prompt = "धन्यवाद. मी आपले कारण नोंदवले आहे. आपल्याला आपल्या वर्गशिक्षकांशी बोलायचे आहे का? कृपया हो किंवा नाही म्हणा, अथवा 1 दाबा."
            farewell = "ठीक आहे. आपला प्रतिसाद नोंदवला आहे. धन्यवाद."
        elif lang_name == "Hindi":
            prompt = "धन्यवाद। मैंने आपका कारण दर्ज कर लिया है। क्या आप क्लास टीचर से बात करना चाहते हैं? कृपया हाँ या नहीं कहें, अथवा 1 दबाएँ।"
            farewell = "ठीक है। आपकी प्रतिक्रिया दर्ज कर ली गई है। धन्यवाद।"
        else:
            prompt = "Thank you. I have recorded the reason. Would you like to speak with your class teacher?"
            farewell = "Okay. Your response has been recorded. Thank you."

        return f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Gather input="speech dtmf" action="{action_url}" method="POST" speechTimeout="auto" language="{gather_lang}" numDigits="1" timeout="7">
        <Say voice="{voice}" language="{say_lang}">{prompt}</Say>
    </Gather>
    <Say voice="{voice}" language="{say_lang}">{farewell}</Say>
    <Hangup/>
</Response>"""

    @classmethod
    def build_teacher_connecting_dial_twiml(
        cls,
        teacher_phone: str,
        language: str = "mr",
        call_id: str = "",
        public_base_url: str = "",
        from_number: str = ""
    ) -> str:
        """
        Step 3 Option B — Transfer to Class Teacher (Section 6)
        Speaks polite connection notice, bridges via <Dial>, and provides fallback if unavailable.
        Teacher phone is completely hidden from parent and frontend logs.
        """
        lang_name, say_lang, _ = cls.resolve_lang(language)
        voice = cls.get_voice_for_lang(language)
        base_url = (public_base_url or cls.get_public_base_url()).rstrip("/")
        status_url = f"{base_url}/api/twilio/teacher-status?call_id={escape(call_id)}&amp;lang={say_lang}"
        caller_id = from_number or settings.TWILIO_PHONE_NUMBER
        formatted_teacher = cls.format_e164(teacher_phone)

        if lang_name == "Marathi":
            connecting = "नक्की. कृपया लाईनवर रहा. मी आपल्याला आपल्या वर्गशिक्षकांशी जोडत आहे."
            unavailable = "माफ करा, सध्या आपल्या वर्गशिक्षकांनी कॉल घेतलेला नाही. आपण नंतर पुन्हा संपर्क करू शकता. धन्यवाद."
        elif lang_name == "Hindi":
            connecting = "ज़रूर। कृपया लाइन पर बने रहें। मैं आपको क्लास टीचर से जोड़ रहा हूँ।"
            unavailable = "क्षमा करें, क्लास टीचर अभी उपलब्ध नहीं हैं। आप बाद में संपर्क कर सकते हैं। धन्यवाद।"
        else:
            connecting = "Sure. Please stay on the line while I connect you with your class teacher."
            unavailable = "Sorry, the class teacher is currently unavailable. You may contact later. Thank you."

        return f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say voice="{voice}" language="{say_lang}">{connecting}</Say>
    <Dial timeout="25" action="{status_url}" method="POST" callerId="{caller_id}">
        <Number>{formatted_teacher}</Number>
    </Dial>
    <Say voice="{voice}" language="{say_lang}">{unavailable}</Say>
    <Hangup/>
</Response>"""

    @classmethod
    def build_step3_negative_twiml(cls, language: str = "mr") -> str:
        """
        Step 3 Option A — Polite natural farewell when parent does not request teacher (Section 7).
        """
        lang_name, say_lang, _ = cls.resolve_lang(language)
        voice = cls.get_voice_for_lang(language)
        if lang_name == "Marathi":
            msg = "ठीक आहे. आपला प्रतिसाद नोंदवला आहे. धन्यवाद."
        elif lang_name == "Hindi":
            msg = "ठीक है। आपकी प्रतिक्रिया दर्ज कर ली गई है। धन्यवाद।"
        else:
            msg = "Okay. Your response has been recorded. Thank you."

        return f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say voice="{voice}" language="{say_lang}">{msg}</Say>
    <Hangup/>
</Response>"""

    @classmethod
    def build_clean_closing_twiml(cls, language: str = "mr", student_name: str = "") -> str:
        """
        Polite closing message when teacher transfer is disabled.
        Directly acknowledges recorded reason with student name, and hangs up cleanly.
        """
        lang_name, say_lang, _ = cls.resolve_lang(language)
        voice = cls.get_voice_for_lang(language)
        spoken_name = cls.format_spoken_student_name(student_name, language=language) if student_name and student_name != "Student" else ""
        safe_name = escape(spoken_name) if spoken_name else ""
        if lang_name == "Marathi":
            if safe_name:
                msg = f"ठीक आहे. {safe_name} यांच्या अनुपस्थितीचे कारण नोंदवले आहे. धन्यवाद."
            else:
                msg = "ठीक आहे. आपल्या पाल्याच्या अनुपस्थितीचे कारण नोंदवले आहे. धन्यवाद."
        elif lang_name == "Hindi":
            if safe_name:
                msg = f"ठीक है। {safe_name} की अनुपस्थिति का कारण दर्ज कर लिया गया है। धन्यवाद।"
            else:
                msg = "ठीक है। आपके बच्चे की अनुपस्थिति का कारण दर्ज कर लिया गया है। धन्यवाद।"
        else:
            if safe_name:
                msg = f"Okay. The reason for {safe_name}'s absence has been recorded. Thank you."
            else:
                msg = "Thank you. The reason for your child's absence has been recorded. Take care. Goodbye."

        return f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say voice="{voice}" language="{say_lang}">{msg}</Say>
    <Hangup/>
</Response>"""

    @classmethod
    def build_teacher_unavailable_twiml(cls, language: str = "mr") -> str:
        """
        Polite message when class teacher does not answer.
        """
        lang_name, say_lang, _ = cls.resolve_lang(language)
        voice = cls.get_voice_for_lang(language)
        if lang_name == "Marathi":
            msg = "माफ करा, सध्या आपल्या वर्गशिक्षकांनी कॉल घेतलेला नाही. आपण नंतर पुन्हा संपर्क करू शकता. धन्यवाद."
        elif lang_name == "Hindi":
            msg = "क्षमा करें, क्लास टीचर अभी उपलब्ध नहीं हैं। आप बाद में संपर्क कर सकते हैं। धन्यवाद।"
        else:
            msg = "Sorry, the class teacher is currently unavailable. You may contact later. Thank you."

        return f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say voice="{voice}" language="{say_lang}">{msg}</Say>
    <Hangup/>
</Response>"""

    @classmethod
    def build_fallback_apology_twiml(cls, language: str = "mr") -> str:
        """
        Section 16 — Error Handling Safety Fallback:
        'क्षमस्व, सध्या तांत्रिक अडचण आली आहे. कृपया थोड्या वेळाने पुन्हा प्रयत्न करा.'
        Under NO circumstance will parent hear technical terms or URLs.
        """
        lang_name, say_lang, _ = cls.resolve_lang(language)
        voice = cls.get_voice_for_lang(language)
        if lang_name == "Marathi":
            msg = "क्षमस्व, सध्या तांत्रिक अडचण आली आहे. कृपया थोड्या वेळाने पुन्हा प्रयत्न करा."
        elif lang_name == "Hindi":
            msg = "क्षमा करें, वर्तमान में एक तकनीकी समस्या आ गई है। कृपया कुछ समय बाद पुनः प्रयास करें।"
        else:
            msg = "We apologize, a temporary issue has occurred. Please try again later. Thank you."

        return f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say voice="{voice}" language="{say_lang}">{msg}</Say>
    <Hangup/>
</Response>"""

    @classmethod
    def validate_twilio_signature(cls, request_url: str, post_data: Dict[str, Any], signature: Optional[str]) -> bool:
        """
        Section 12 — Twilio Signature Security:
        Validates incoming webhook authenticity using X-Twilio-Signature.
        """
        if not signature:
            return False
        try:
            from twilio.request_validator import RequestValidator
            token = settings.TWILIO_AUTH_TOKEN
            if not token or token.startswith("mock_"):
                return True
            validator = RequestValidator(token)
            return validator.validate(request_url, post_data, signature)
        except Exception as e:
            logger.warning(f"[TWILIO SECURITY] Error validating signature: {e}")
            return False

    @classmethod
    def initiate_parent_call(
        cls,
        parent_phone: str,
        student_name: str = "Student",
        language: str = "auto",
        custom_field: str = "",
        roll_number: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Initiates an automated outbound voice call to parent using Twilio REST API.
        Points Twilio 'Url' to our live HTTPS webhook endpoint which streams natural TwiML.
        """
        mode = getattr(settings, "TWILIO_MODE", "mock")
        if mode == "mock":
            logger.info(f"[MOCK TWILIO] Voice call requested for {parent_phone} (Student: {student_name})")
            return {
                "success": True,
                "mode": "mock",
                "call_sid": f"CA_mock_{hash(parent_phone) % 100000000}",
                "status": "in-progress",
                "message": "Full interactive simulation running on dashboard."
            }

        account_sid = settings.TWILIO_ACCOUNT_SID
        auth_token = settings.TWILIO_AUTH_TOKEN
        from_number = settings.TWILIO_PHONE_NUMBER
        to_number = cls.format_e164(parent_phone)

        if not account_sid or not auth_token or account_sid.startswith("mock_"):
            logger.warning("[TWILIO] Credentials not fully configured. Falling back to simulation.")
            return {
                "success": False,
                "mode": "real",
                "error": "Twilio Account SID or Auth Token not configured in Settings/.env"
            }

        url = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Calls.json"
        public_base = cls.get_public_base_url()
        voice_url = f"{public_base}/api/twilio/voice?call_id={custom_field}&lang={language}&roll={roll_number or ''}&name={quote_plus(student_name)}"
        status_url = f"{public_base}/api/twilio/call-status?call_id={custom_field}"

        logger.info(f"[TWILIO OUTBOUND URL] Exact Voice Webhook URL passed to Twilio: {voice_url}")
        logger.info(f"[TWILIO OUTBOUND URL] Exact Status Webhook URL passed to Twilio: {status_url}")

        payload = {
            "To": to_number,
            "From": from_number,
            "Url": voice_url
        }

        # Pre-warm public tunnel so Cloudflare edge connection is active and ready
        try:
            requests.get(f"{public_base}/api/iot/status", timeout=2, proxies={"http": None, "https": None})
        except Exception:
            pass

        try:
            logger.info(f"[TWILIO] Initiating outbound call To: {to_number} From: {from_number} (Student: {student_name}, Roll: {roll_number})")
            response = requests.post(
                url,
                auth=(account_sid, auth_token),
                data=payload,
                timeout=12,
                proxies={"http": None, "https": None}
            )
            
            if response.status_code in [200, 201]:
                data = response.json()
                sid = data.get("sid")
                status = data.get("status")
                logger.info(f"[TWILIO] Outbound call created successfully! SID: {sid}, Status: {status}")
                return {
                    "success": True,
                    "mode": "real",
                    "call_sid": sid,
                    "status": status,
                    "raw": data
                }
            else:
                try:
                    err_json = response.json()
                    err_msg = err_json.get("message") or response.text
                    err_code = err_json.get("code")
                except Exception:
                    err_msg = response.text
                    err_code = None

                logger.error(f"[TWILIO] Call failed: HTTP {response.status_code} - Code: {err_code} - {err_msg}")
                return {
                    "success": False,
                    "mode": "real",
                    "status": "failed",
                    "status_code": response.status_code,
                    "error_code": err_code,
                    "error": err_msg
                }

        except Exception as e:
            logger.exception("[TWILIO] Connection error dialing via Twilio API")
            return {
                "success": False,
                "mode": "real",
                "status": "failed",
                "error": str(e)
            }

    @classmethod
    def transfer_to_teacher(cls, call_sid: str) -> Dict[str, Any]:
        """
        Bridges the parent's active call to Class Teacher Prof. Madhuri Desai.
        """
        if not getattr(settings, "TEACHER_TRANSFER_ENABLED", False):
            logger.info("[TWILIO] Teacher transfer requested but feature is disabled via TEACHER_TRANSFER_ENABLED.")
            return {
                "success": False,
                "disabled": True,
                "transfer_status": "DISABLED",
                "message": "Teacher transfer is disabled for demo"
            }

        mode = getattr(settings, "TWILIO_MODE", "mock")
        if mode == "mock":
            logger.info(f"[MOCK TWILIO] Transfer requested to teacher for Call SID {call_sid}")
            return {
                "success": True,
                "mode": "mock",
                "transfer_status": "CONNECTING",
                "message": "Teacher transfer initiated in mock engine."
            }

        account_sid = settings.TWILIO_ACCOUNT_SID
        auth_token = settings.TWILIO_AUTH_TOKEN
        teacher_phone = cls.format_e164(settings.CLASS_TEACHER_PHONE)
        public_base = cls.get_public_base_url()

        transfer_twiml = cls.build_teacher_connecting_dial_twiml(
            teacher_phone=teacher_phone,
            language="mr",
            call_id=call_sid,
            public_base_url=public_base
        )

        url = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Calls/{call_sid}.json"
        try:
            response = requests.post(
                url,
                auth=(account_sid, auth_token),
                data={"Twiml": transfer_twiml},
                timeout=10
            )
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
            logger.exception("[TWILIO] Error initiating teacher transfer")
            return {
                "success": False,
                "mode": "real",
                "transfer_status": "UNAVAILABLE",
                "error": str(e)
            }

    @classmethod
    def parse_call_status_webhook(cls, form_data: Dict[str, Any]) -> Dict[str, Any]:
        twilio_status = form_data.get("CallStatus", "").lower()
        call_sid = form_data.get("CallSid")
        duration = int(form_data.get("CallDuration") or form_data.get("Duration") or 0)

        mapped_status = "CALLING"
        if twilio_status in ["no-answer", "busy", "canceled", "failed"]:
            mapped_status = "NO_RESPONSE"
        elif twilio_status == "completed":
            mapped_status = "CALL_COMPLETED"
        elif twilio_status == "in-progress":
            mapped_status = "CALLING"
        elif twilio_status in ["ringing", "queued", "initiated"]:
            mapped_status = "CALLING"

        return {
            "call_sid": call_sid,
            "raw_status": twilio_status,
            "mapped_status": mapped_status,
            "duration": duration
        }

    @classmethod
    def test_credentials(cls, account_sid: Optional[str] = None, auth_token: Optional[str] = None) -> Dict[str, Any]:
        sid = account_sid or settings.TWILIO_ACCOUNT_SID
        token = auth_token or settings.TWILIO_AUTH_TOKEN

        if not sid or not token or sid.startswith("mock_"):
            return {
                "success": False,
                "error": "Please provide valid Twilio Account SID and Auth Token."
            }

        url = f"https://api.twilio.com/2010-04-01/Accounts/{sid}.json"
        try:
            res = requests.get(url, auth=(sid, token), timeout=8)
            if res.status_code == 200:
                data = res.json()
                friendly_name = data.get("friendly_name", sid)
                status = data.get("status", "active")
                acc_type = data.get("type", "Trial")
                return {
                    "success": True,
                    "account_sid": sid,
                    "friendly_name": friendly_name,
                    "status": status,
                    "type": acc_type,
                    "message": f"Successfully connected to Twilio! Account: '{friendly_name}' ({acc_type}, {status})."
                }
            else:
                try:
                    err_json = res.json()
                    msg = err_json.get("message") or res.text
                except Exception:
                    msg = res.text
                return {
                    "success": False,
                    "error": f"Twilio authentication failed (HTTP {res.status_code}): {msg}"
                }
        except Exception as e:
            return {
                "success": False,
                "error": f"Network error connecting to Twilio API: {str(e)}"
            }

    @classmethod
    def send_sms(
        cls,
        to_phone: str,
        message_body: str,
        from_number: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Sends an SMS via Twilio Messages API.
        Supports both MOCK mode and REAL mode.
        """
        mode = getattr(settings, "TWILIO_MODE", "mock").lower()
        to_number = cls.format_e164(to_phone)
        sender = from_number or settings.TWILIO_PHONE_NUMBER

        if mode == "mock":
            mock_sid = f"SM_mock_{abs(hash(to_phone + message_body)) % 1000000000000:012d}"
            logger.info(f"[MOCK TWILIO SMS] Sending SMS To: {to_number} From: {sender} | Body: {message_body}")
            return {
                "success": True,
                "mode": "mock",
                "message_sid": mock_sid,
                "to": to_number,
                "from": sender,
                "body": message_body,
                "status": "delivered",
                "message": "SMS sent successfully (Mock simulation mode)."
            }

        account_sid = settings.TWILIO_ACCOUNT_SID
        auth_token = settings.TWILIO_AUTH_TOKEN

        if not account_sid or not auth_token or account_sid.startswith("mock_"):
            logger.warning("[TWILIO SMS] Credentials not configured in .env")
            return {
                "success": False,
                "mode": "real",
                "status": "failed",
                "error": "Twilio Account SID or Auth Token not configured in .env"
            }

        url = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Messages.json"
        payload = {
            "To": to_number,
            "From": sender,
            "Body": message_body
        }

        try:
            logger.info(f"[TWILIO SMS] Sending SMS To: {to_number} From: {sender} | Length: {len(message_body)} chars")
            response = requests.post(
                url,
                auth=(account_sid, auth_token),
                data=payload,
                timeout=12,
                proxies={"http": None, "https": None}
            )

            if response.status_code in [200, 201]:
                data = response.json()
                sid = data.get("sid")
                status = data.get("status")
                logger.info(f"[TWILIO SMS] SMS dispatched successfully! SID: {sid}, Status: {status}")
                return {
                    "success": True,
                    "mode": "real",
                    "message_sid": sid,
                    "to": to_number,
                    "from": sender,
                    "status": status or "sent",
                    "body": message_body,
                    "message": f"SMS notification successfully sent via Twilio (SID: {sid})."
                }
            else:
                try:
                    err_json = response.json()
                    err_msg = err_json.get("message") or response.text
                    err_code = err_json.get("code")
                except Exception:
                    err_msg = response.text
                    err_code = None

                logger.error(f"[TWILIO SMS] SMS failed: HTTP {response.status_code} - Code: {err_code} - {err_msg}")
                return {
                    "success": False,
                    "mode": "real",
                    "status": "failed",
                    "status_code": response.status_code,
                    "error_code": err_code,
                    "error": err_msg,
                    "to": to_number,
                    "from": sender,
                    "body": message_body,
                    "message": f"Twilio SMS dispatch failed: {err_msg}"
                }

        except Exception as e:
            logger.exception("[TWILIO SMS] Network error while sending SMS via Twilio API")
            return {
                "success": False,
                "mode": "real",
                "status": "failed",
                "error": str(e),
                "to": to_number,
                "from": sender,
                "body": message_body,
                "message": f"Exception sending SMS: {str(e)}"
            }

    @classmethod
    def send_absence_sms(
        cls,
        to_phone: str = "+919137421436",
        student_name: str = "Pratik Kadam",
        roll_number: int = 59,
        sign_off: str = "Prof. Madhuri Desai Madam",
        custom_message: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Sends an absence notification SMS with standard formatting:
        'Dear Parent/Guardian, your child {student_name} (Roll No. {roll_number}) has been marked absent from college today. Kindly confirm the reason for absence. Regards, {sign_off}.'
        """
        if custom_message:
            message_body = custom_message
        else:
            message_body = (
                f"Dear Parent/Guardian, your child {student_name} (Roll No. {roll_number}) "
                f"has been marked absent from college today. Kindly confirm the reason for absence. "
                f"Regards, {sign_off}."
            )

        return cls.send_sms(to_phone=to_phone, message_body=message_body)
