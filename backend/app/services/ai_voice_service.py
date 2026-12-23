import re
from typing import List, Dict, Tuple, Optional
import logging

logger = logging.getLogger("smart_classroom.ai")

class AIVoiceService:
    """
    Multilingual AI Voice Assistant for English, Hindi, and Marathi.
    Handles:
    - Classroom voice attendance command parsing (single & multiple students)
    - Absence reason classification & summarization
    - Teacher escalation intent detection with parent confirmation
    """

    # Supported Reason Categories
    CATEGORIES = [
        "HEALTH",
        "FAMILY",
        "TRAVEL",
        "EMERGENCY",
        "PERSONAL",
        "OTHER"
    ]

    # Rule-based classification dictionaries for EN, HI, MR
    HEALTH_KEYWORDS = [
        "fever", "sick", "ill", "doctor", "hospital", "headache", "stomach", "cold", "cough", "unwell",
        "ताप", "आजारी", "दवाखाना", "डॉक्टर", "पोट दुखत", "डोकेदुखी", "सर्दी", "खोकला", "बरा नाही", "बरी नाही", "तब्बेत", "तबीयत", "ताप आहे", "पाठवलं नाही",
        "बुखार", "बीमार", "तबीयत", "अस्पताल", "सिरदर्द", "पेट दर्द"
    ]

    FAMILY_KEYWORDS = [
        "family", "function", "wedding", "marriage", "village", "native", "relative", "event",
        "लग्न", "गाव", "गावी", "गावाला", "घरगुती", "कार्य", "कार्यक्रम", "नातेवाईक", "भावाचे लग्न", "बहिणीचे लग्न",
        "शादी", "गाँव", "पारिवारिक", "समारोह", "रिश्तेदार"
    ]

    TRAVEL_KEYWORDS = [
        "bus", "train", "puncture", "traffic", "breakdown", "heavy rain", "rain", "travel", "out of town", "journey",
        "बस", "ट्रेन", "पाऊस", "ट्रॅफिक", "गाडी खराब", "रिक्षा", "प्रवास", "बाहेरगावी", "गाडी", "पंक्चर",
        "गाड़ी", "बारिश", "जाम", "सवारी", "यात्रा", "सफर"
    ]

    EMERGENCY_KEYWORDS = [
        "emergency", "accident", "urgent", "critical",
        "अपघात", "तातडीने", "इमर्जन्सी", "दवाखान्यात भरती",
        "दुर्घटना", "हादसा", "इमरजेंसी"
    ]

    PERSONAL_KEYWORDS = [
        "personal", "rest", "tired", "sleep", "work",
        "वैयक्तिक", "विश्रांती", "आराम", "काम", "कामासाठी",
        "आराम", "व्यक्तिगत", "काम"
    ]

    # Teacher Request Keywords
    TEACHER_REQUEST_PATTERNS = [
        # English
        r"\b(talk|speak|connect|call)\s+(to|with)?\s*(the)?\s*(class\s+)?(teacher|madhuri|desai|mam|madam)\b",
        r"\b(yes|yeah|sure|please|connect)\b",
        # Marathi
        r"(माधुरी\s+देशाई\s+मॅडम|क्लास\s+टीचर|मॅडमशी|शिक्षकांशी)\s*(बोलायचं|बोलायचे|जोडून\s+द्या)",
        r"मला\s+(माधुरी|मॅडम|टीचर)\s*शी\s*बोलाय",
        r"\b(हो|होय|करा|जोडा|बोलायचे|बोलायचं)\b",
        # Hindi
        r"(क्लास\s+टीचर|माधुरी\s+मैम|टीचर)\s*से\s*बात\s*करनी\s*है",
        r"मुझे\s+(मैम|टीचर)\s*से\s*बात\s*करवाओ",
        r"\b(हाँ|हा|हाँजी|जोड़िए|जोड़िए)\b"
    ]

    @classmethod
    def is_start_calling_command(cls, speech_text: str) -> bool:
        """
        Detects if teacher gave a voice command to start automated parent calling.
        Supports English, Marathi, Hindi.
        """
        if not speech_text:
            return False
        text = speech_text.strip().lower()
        calling_keywords = [
            "start call", "start calling", "call parents", "start automation", "initiate calls", 
            "begin calling", "confirm absent", "confirm attendance", "send calls", "make calls",
            "कॉल सुरू करा", "कॉलिंग सुरू करा", "पालकांना कॉल करा", "कॉल लावा", "कॉल करा", "सुरू करा", "ऑटोमेशन सुरू करा",
            "कॉल शुरू करो", "कॉलिंग शुरू करो", "अभिभावकों को कॉल करो", "माता पिता को कॉल करो", "ऑटोमेशन शुरू करो"
        ]
        return any(kw in text for kw in calling_keywords)

    @classmethod
    def transcribe_audio_data(cls, audio_bytes: bytes) -> Tuple[str, str]:
        """
        Transcribes audio (WAV / PCM) received from INMP441 ESP32-S3 microphone.
        Attempts multi-lingual recognition for English, Marathi, and Hindi.
        """
        try:
            import speech_recognition as sr
            import io
            
            r = sr.Recognizer()
            audio_io = io.BytesIO(audio_bytes)
            with sr.AudioFile(audio_io) as source:
                audio_data = r.record(source)
                
                # 1. Try Indian English first
                try:
                    text = r.recognize_google(audio_data, language="en-IN")
                    if text:
                        return text, "English"
                except Exception:
                    pass
                
                # 2. Try Marathi
                try:
                    text = r.recognize_google(audio_data, language="mr-IN")
                    if text:
                        return text, "Marathi"
                except Exception:
                    pass
                
                # 3. Try Hindi
                try:
                    text = r.recognize_google(audio_data, language="hi-IN")
                    if text:
                        return text, "Hindi"
                except Exception:
                    pass
                    
            return "", "Unknown"
        except Exception as e:
            logger.error(f"Audio transcription error: {e}")
            return "", "Unknown"

    @classmethod
    def parse_attendance_voice_command(cls, speech_text: str) -> Tuple[List[int], str, str]:
        """
        Parses voice input from teacher (ESP32 mic or web dashboard).
        Supports:
        - "Roll number 24 is absent"
        - "59 absent" / "Roll 59 absent"
        - "Roll numbers 12, 18 and 24 are absent"
        - "रोल नंबर 59 गैरहजर आहे" / "59 गैरहजर"
        - "रोल नंबर 59 अनुपस्थित है" / "59 अनुपस्थित"
        """
        text = speech_text.strip().lower()
        roll_numbers: List[int] = []
        detected_lang = "English"

        # Detect language
        if any(c in speech_text for c in ["आहे", "गैरहजर", "आणि", "नाही", "सांगा"]):
            detected_lang = "Marathi"
        elif any(c in speech_text for c in ["है", "अनुपस्थित", "और", "बताएं", "नहीं"]):
            detected_lang = "Hindi"

        # Map common word numbers to integers (English, Hindi, Marathi)
        words_map = {
            "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
            "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
            "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
            "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20,
            "twenty four": 24, "thirty one": 31, "forty two": 42, "forty five": 45,
            "fifty nine": 59, "sixty": 60,
            # Devnagari digits
            "१": 1, "२": 2, "३": 3, "४": 4, "५": 5, "६": 6, "७": 7, "८": 8, "९": 9, "१०": 10,
            "१२": 12, "१८": 18, "२४": 24, "३१": 31, "४२": 42, "४५": 45, "५९": 59, "६०": 60
        }

        # Extract numeric digits first
        found_digits = re.findall(r"\b\d+\b", speech_text)
        for d in found_digits:
            try:
                num = int(d)
                if 1 <= num <= 100 and num not in roll_numbers:
                    roll_numbers.append(num)
            except ValueError:
                pass

        # Also check devanagari numerals
        for dev, val in words_map.items():
            if dev in speech_text and val not in roll_numbers:
                roll_numbers.append(val)

        # Status check - check explicit absent keywords first to prevent 'हजर' matching in 'गैरहजर'
        if any(kw in text for kw in ["absent", "गैरहजर", "अनुपस्थित"]):
            status = "ABSENT"
        elif any(kw in text for kw in ["present", "उपस्थित", " हजर"]):
            status = "PRESENT"
        else:
            status = "ABSENT"

        roll_numbers.sort()
        message = f"Identified {len(roll_numbers)} student(s) as {status}."
        return roll_numbers, status, detected_lang

    @classmethod
    def classify_absence_reason(cls, parent_speech: Optional[str], language: str = "English") -> Dict:
        """
        Extracts and classifies absence reason strictly without hallucination.
        Returns:
            reason_status: 'GIVEN' or 'NOT_PROVIDED'
            category: HEALTH, FAMILY, PERSONAL, etc., or None
            original_parent_response: exact text
            AI_summary: English summary
            confidence: float
        """
        if not parent_speech or not parent_speech.strip():
            return {
                "reason_status": "NOT_PROVIDED",
                "category": None,
                "original_parent_response": None,
                "original_language": language,
                "AI_summary": None,
                "confidence": 0.0
            }

        text = parent_speech.strip().lower()

        # Check if speech is non-informative (e.g. "Hello?", "Who is this?", "I can't talk right now")
        non_informative = [
            "hello", "hello?", "who is this", "wrong number", "cant talk", "cannot talk",
            "busy right now", "call later", "bye",
            "हॅलो", "कोण बोलतय", "नंतर फोन करा", "वेळ नाही",
            "नमस्ते", "कौन बोल रहा है", "बाद में फोन करो"
        ]
        if any(kw in text for kw in non_informative) and len(text.split()) <= 4:
            return {
                "reason_status": "NOT_PROVIDED",
                "category": None,
                "original_parent_response": parent_speech,
                "original_language": language,
                "AI_summary": "Parent responded but did not provide a reason.",
                "confidence": 0.85
            }

        # Match categories
        category = "OTHER"
        summary = "Absence reason provided by parent."

        if any(kw in text for kw in cls.HEALTH_KEYWORDS):
            category = "HEALTH"
            summary = "Student was absent due to health issues (fever / illness)."
        elif any(kw in text for kw in cls.FAMILY_KEYWORDS):
            category = "FAMILY"
            summary = "Student was absent due to a family event or village visit."
        elif any(kw in text for kw in cls.EMERGENCY_KEYWORDS):
            category = "EMERGENCY"
            summary = "Student was absent due to an urgent family emergency."
        elif any(kw in text for kw in cls.TRAVEL_KEYWORDS):
            category = "TRAVEL"
            summary = "Student was absent due to travel, out of town, or transportation delay."
        elif any(kw in text for kw in cls.PERSONAL_KEYWORDS):
            category = "PERSONAL"
            summary = "Student was absent for personal reasons."

        return {
            "reason_status": "GIVEN",
            "category": category,
            "original_parent_response": parent_speech,
            "original_language": language,
            "AI_summary": summary,
            "confidence": 0.95
        }

    @classmethod
    def detect_teacher_request(cls, text: Optional[str]) -> bool:
        """
        Detects if parent requested to speak with Class Teacher Madhuri Desai Mam.
        Supports English, Hindi, and Marathi phrasing.
        """
        if not text:
            return False
        
        normalized = text.lower()
        for pattern in cls.TEACHER_REQUEST_PATTERNS:
            if re.search(pattern, normalized, re.IGNORECASE):
                return True
        return False

    @classmethod
    def is_teacher_transfer_affirmative(cls, text: Optional[str], digits: Optional[str] = None) -> bool:
        """
        Checks if parent answered YES to the teacher transfer prompt.
        Accepts DTMF '1' or spoken affirmative words in Marathi, Hindi, English.
        """
        if digits == "1":
            return True
        if not text:
            return False
        t = text.lower().strip()
        affirmative_words = [
            # Marathi
            "हो", "होय", "करा", "जोडा", "शिक्षकांशी", "मॅडम", "बोलायचे", "बोलायचं", "हो बोलायचं आहे", "हो मॅडम", "हो जोडा", "वर्गशिक्षक",
            # Hindi
            "हाँ", "हा", "हाँजी", "हाँ जी", "बात करनी है", "जोड़िए", "जोड़िए", "मैम से", "टीचर से", "बात करवाओ",
            # English
            "yes", "yeah", "yep", "sure", "connect", "teacher", "speak", "talk", "please connect", "1"
        ]
        return any(w in t for w in affirmative_words) or cls.detect_teacher_request(text)

    @classmethod
    def is_teacher_transfer_negative(cls, text: Optional[str], digits: Optional[str] = None) -> bool:
        """
        Checks if parent answered NO to the teacher transfer prompt.
        Accepts DTMF '2' or spoken negative words in Marathi, Hindi, English.
        """
        if digits == "2":
            return True
        if not text:
            return False
        t = text.lower().strip()
        negative_words = [
            # Marathi
            "नाही", "नको", "नंतर", "नाही नको", "नाही काही नाही",
            # Hindi
            "नहीं", "ना", "बाद में", "नहीं चाहिए", "मत",
            # English
            "no", "nope", "not now", "later", "no thank you", "no thanks", "2"
        ]
        return any(w in t for w in negative_words)

    @classmethod
    def format_localized_date(cls, target_date=None, lang: str = "mr") -> str:
        """
        Formats date naturally for spoken speech in Marathi, Hindi, or English.
        """
        from datetime import date as d_class
        d = target_date or d_class.today()
        mr_months = {
            1: "जानेवारी", 2: "फेब्रुवारी", 3: "मार्च", 4: "एप्रिल",
            5: "मे", 6: "जून", 7: "जुलै", 8: "ऑगस्ट",
            9: "सप्टेंबर", 10: "ऑक्टोबर", 11: "नोव्हेंबर", 12: "डिसेंबर"
        }
        hi_months = {
            1: "जनवरी", 2: "फ़रवरी", 3: "मार्च", 4: "अप्रैल",
            5: "मई", 6: "जून", 7: "जुलाई", 8: "अगस्त",
            9: "सितम्बर", 10: "अक्टूबर", 11: "नवम्बर", 12: "दिसम्बर"
        }
        en_months = {
            1: "January", 2: "February", 3: "March", 4: "April",
            5: "May", 6: "June", 7: "July", 8: "August",
            9: "September", 10: "October", 11: "November", 12: "December"
        }
        l = (lang or "").lower()
        if "mr" in l or "marathi" in l:
            return f"{d.day} {mr_months.get(d.month, 'सप्टेंबर')} {d.year}"
        elif "hi" in l or "hindi" in l:
            return f"{d.day} {hi_months.get(d.month, 'सितम्बर')} {d.year}"
        else:
            return f"{d.day} {en_months.get(d.month, 'September')} {d.year}"

    @classmethod
    def get_multilingual_dialogue_templates(cls, language: str, student_name: str, roll_no: int) -> Dict[str, str]:
        """
        Standard dialogue scripts for English, Hindi, and Marathi.
        """
        if language.lower() == "marathi":
            return {
                "greeting": f"नमस्कार. मी Navsahyadri Group of Institutions च्या AI Attendance Assistant कडून बोलत आहे. आपल्या पाल्याबद्दल एक महत्त्वाची माहिती आहे. आज आपल्या पाल्याची उपस्थिती नोंद झालेली नाही. आपल्या पाल्याची अनुपस्थितीचे कारण कृपया सांगा.",
                "reason_ack": "धन्यवाद. मी आपले कारण नोंदवले आहे. आपल्याला आपल्या वर्गशिक्षकांशी बोलायचे आहे का?",
                "transfer_confirm": "नक्की. कृपया लाईनवर रहा. मी आपल्याला आपल्या वर्गशिक्षकांशी जोडत आहे.",
                "farewell": "ठीक आहे. आपला प्रतिसाद नोंदवला आहे. धन्यवाद."
            }
        elif language.lower() == "hindi":
            return {
                "greeting": f"नमस्ते. मैं Navsahyadri Group of Institutions के AI Attendance Assistant से बात कर रहा हूँ। आज आपके बच्चे की उपस्थिति दर्ज नहीं हुई है। कृपया अनुपस्थिति का कारण बताएं।",
                "reason_ack": "धन्यवाद। मैंने आपका कारण दर्ज कर लिया है। क्या आप क्लास टीचर से बात करना चाहते हैं?",
                "transfer_confirm": "ज़रूर। कृपया लाइन पर बने रहें। मैं आपको क्लास टीचर से जोड़ रहा हूँ।",
                "farewell": "ठीक है। आपकी प्रतिक्रिया दर्ज कर ली गई है। धन्यवाद।"
            }
        else:
            return {
                "greeting": f"Hello. This is the AI Attendance Assistant from Navsahyadri Group of Institutions. Your ward has been marked absent today. Please state the reason for absence.",
                "reason_ack": "Thank you. I have recorded your reason. Would you like to speak with the class teacher?",
                "transfer_confirm": "Sure. Please stay on the line while I connect you to the class teacher.",
                "farewell": "Alright. Your response has been recorded. Thank you."
            }
