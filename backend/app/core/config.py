import os
from typing import List
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # App Settings
    PROJECT_NAME: str = "AIoT Smart Classroom Parent Communication Assistant"
    TAGLINE: str = "One Attendance. One Call. Complete Communication."
    VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    APP_PORT: int = 8000
    FRONTEND_PORT: int = 5173

    # Database URL: Supports SQLite for local and PostgreSQL for production
    DATABASE_URL: str = "sqlite:///./smart_classroom.db"

    # Security & JWT
    JWT_SECRET: str = "change-this-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    # Class Teacher (Never expose phone in frontend API responses)
    CLASS_TEACHER_NAME: str = "Prof. Madhuri V. Desai"
    CLASS_TEACHER_PHONE: str = ""  # Removed default phone number
    CLASS_TEACHER_SUBJECT: str = "AIML Engineering (GFM T1)"
    CLASS_TEACHER_CLASS: str = "TE AIML"
    CLASS_TEACHER_DIVISION: str = "A"

    # Telephony Provider Configuration (Twilio default, with Mock simulation)
    TELEPHONY_PROVIDER: str = "twilio"  # "twilio" or "mock"
    TWILIO_MODE: str = "mock"  # "mock" or "real"
    TWILIO_ACCOUNT_SID: str = "mock_twilio_account_sid_classroom01"
    TWILIO_AUTH_TOKEN: str = "mock_twilio_auth_token_xyz123"
    TWILIO_PHONE_NUMBER: str = "+12065550100"
    TWILIO_PUBLIC_BASE_URL: str = "http://localhost:8000"
    TWILIO_WEBHOOK_URL: str = "http://localhost:8000/api/twilio"
    TWILIO_VOICE_URL: str = "http://localhost:8000/api/twilio/voice"

    # Legacy Exotel compatibility aliases
    EXOTEL_MODE: str = "mock"
    EXOTEL_API_KEY: str = "mock_exotel_api_key_xyz123"
    EXOTEL_API_TOKEN: str = "mock_exotel_token_abc789"
    EXOTEL_ACCOUNT_SID: str = "mock_account_sid_classroom01"
    EXOTEL_CALLER_ID: str = "08045678900"
    EXOTEL_VIRTUAL_NUMBER: str = "08045678900"
    EXOTEL_WEBHOOK_URL: str = "http://localhost:8000/api/exotel/webhook"

    # Multilingual AI Voice Assistant
    AI_PROVIDER: str = "rule_based"  # "rule_based", "gemini", "openai"
    AI_API_KEY: str = "optional_ai_api_key_here"

    # Telephony Retry Logic
    MAX_CALL_RETRIES: int = 3
    RETRY_DELAY_SECONDS: int = 5

    # IoT Hardware Config
    IOT_DEVICE_ID: str = "CLASSROOM_01"
    IOT_HEARTBEAT_TIMEOUT_SECONDS: int = 60
    DEFAULT_CLASS: str = "TE AIML"
    DEFAULT_DIVISION: str = "A"

    # Privacy and Compliance
    CALL_RECORDING_CONSENT: bool = True
    TRANSCRIPTION_ENABLED: bool = True
    MASK_PHONE_NUMBERS: bool = True

    # Feature Flags
    TEACHER_TRANSFER_ENABLED: bool = False

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()

def is_teacher_transfer_enabled() -> bool:
    """Helper function to check if teacher transfer feature is enabled."""
    return settings.TEACHER_TRANSFER_ENABLED
