import os
import requests
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional
from backend.app.core.config import settings
from backend.app.services.twilio_service import TwilioService
import logging

logger = logging.getLogger('smart_classroom.settings')

router = APIRouter(prefix='/api/settings', tags=['Settings'])

class SettingsUpdateRequest(BaseModel):
    # Twilio Telephony Configuration
    telephony_provider: Optional[str] = None
    twilio_mode: Optional[str] = None
    twilio_account_sid: Optional[str] = None
    twilio_auth_token: Optional[str] = None
    twilio_phone_number: Optional[str] = None
    
    # Legacy Exotel fields
    exotel_mode: Optional[str] = None
    exotel_api_key: Optional[str] = None
    exotel_api_token: Optional[str] = None
    exotel_account_sid: Optional[str] = None
    exotel_caller_id: Optional[str] = None
    
    # General System Settings
    max_retries: Optional[int] = None
    mask_phone_numbers: Optional[bool] = None
    teacher_transfer_enabled: Optional[bool] = None

class TwilioTestRequest(BaseModel):
    account_sid: Optional[str] = None
    auth_token: Optional[str] = None

@router.get('')
def get_system_settings():
    twilio_token = settings.TWILIO_AUTH_TOKEN
    twilio_masked = f'{twilio_token[:4]}...{twilio_token[-4:]}' if len(twilio_token) > 8 else '••••••••'
    has_twilio_token = bool(twilio_token) and not twilio_token.startswith('mock_')

    api_key_masked = f'{settings.EXOTEL_API_KEY[:6]}...{settings.EXOTEL_API_KEY[-4:]}' if len(settings.EXOTEL_API_KEY) > 10 else settings.EXOTEL_API_KEY
    has_token = bool(settings.EXOTEL_API_TOKEN) and settings.EXOTEL_API_TOKEN != 'mock_exotel_token_abc789'

    return {
        'environment': settings.ENVIRONMENT,
        'telephony_provider': getattr(settings, 'TELEPHONY_PROVIDER', 'twilio'),
        'twilio_mode': getattr(settings, 'TWILIO_MODE', 'mock'),
        'twilio_account_sid': getattr(settings, 'TWILIO_ACCOUNT_SID', ''),
        'twilio_auth_token_masked': twilio_masked,
        'has_twilio_token': has_twilio_token,
        'twilio_phone_number': getattr(settings, 'TWILIO_PHONE_NUMBER', ''),
        'exotel_mode': settings.EXOTEL_MODE,
        'exotel_account_sid': settings.EXOTEL_ACCOUNT_SID,
        'exotel_api_key_masked': api_key_masked,
        'has_exotel_token': has_token,
        'exotel_caller_id': settings.EXOTEL_CALLER_ID,
        'max_retries': settings.MAX_CALL_RETRIES,
        'class_teacher_name': settings.CLASS_TEACHER_NAME,
        'class_name': settings.DEFAULT_CLASS,
        'mask_phone_numbers': settings.MASK_PHONE_NUMBERS,
        'teacher_transfer_enabled': getattr(settings, 'TEACHER_TRANSFER_ENABLED', False)
    }

@router.post('')
def update_system_settings(req: SettingsUpdateRequest):
    env_updates = {}
    
    # Twilio Updates
    if req.telephony_provider:
        settings.TELEPHONY_PROVIDER = req.telephony_provider
        env_updates['TELEPHONY_PROVIDER'] = req.telephony_provider
    if req.twilio_mode in ['mock', 'real']:
        settings.TWILIO_MODE = req.twilio_mode
        env_updates['TWILIO_MODE'] = req.twilio_mode
    if req.twilio_account_sid:
        settings.TWILIO_ACCOUNT_SID = req.twilio_account_sid.strip()
        env_updates['TWILIO_ACCOUNT_SID'] = req.twilio_account_sid.strip()
    if req.twilio_auth_token:
        settings.TWILIO_AUTH_TOKEN = req.twilio_auth_token.strip()
        env_updates['TWILIO_AUTH_TOKEN'] = req.twilio_auth_token.strip()
    if req.twilio_phone_number:
        settings.TWILIO_PHONE_NUMBER = req.twilio_phone_number.strip()
        env_updates['TWILIO_PHONE_NUMBER'] = req.twilio_phone_number.strip()

    # Legacy Exotel Updates
    if req.exotel_mode in ['mock', 'real']:
        settings.EXOTEL_MODE = req.exotel_mode
        env_updates['EXOTEL_MODE'] = req.exotel_mode
    if req.exotel_api_key:
        settings.EXOTEL_API_KEY = req.exotel_api_key.strip()
        env_updates['EXOTEL_API_KEY'] = req.exotel_api_key.strip()
    if req.exotel_api_token:
        settings.EXOTEL_API_TOKEN = req.exotel_api_token.strip()
        env_updates['EXOTEL_API_TOKEN'] = req.exotel_api_token.strip()
    if req.exotel_account_sid:
        settings.EXOTEL_ACCOUNT_SID = req.exotel_account_sid.strip()
        env_updates['EXOTEL_ACCOUNT_SID'] = req.exotel_account_sid.strip()
    if req.exotel_caller_id:
        settings.EXOTEL_CALLER_ID = req.exotel_caller_id.strip()
        env_updates['EXOTEL_CALLER_ID'] = req.exotel_caller_id.strip()

    # General Updates
    if req.max_retries is not None and 1 <= req.max_retries <= 10:
        settings.MAX_CALL_RETRIES = req.max_retries
        env_updates['MAX_CALL_RETRIES'] = str(req.max_retries)
    if req.mask_phone_numbers is not None:
        settings.MASK_PHONE_NUMBERS = req.mask_phone_numbers
        env_updates['MASK_PHONE_NUMBERS'] = str(req.mask_phone_numbers)
    if req.teacher_transfer_enabled is not None:
        settings.TEACHER_TRANSFER_ENABLED = req.teacher_transfer_enabled
        env_updates['TEACHER_TRANSFER_ENABLED'] = str(req.teacher_transfer_enabled).lower()

    env_path = os.path.join(os.getcwd(), '.env')
    if os.path.exists(env_path) and env_updates:
        try:
            with open(env_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            new_lines = []
            keys_updated = set()
            for line in lines:
                matched_key = None
                for k in env_updates:
                    if line.startswith(f'{k}='):
                        matched_key = k
                        break
                if matched_key:
                    new_lines.append(f'{matched_key}={env_updates[matched_key]}\n')
                    keys_updated.add(matched_key)
                else:
                    new_lines.append(line)
            for k, val in env_updates.items():
                if k not in keys_updated:
                    new_lines.append(f'{k}={val}\n')
            with open(env_path, 'w', encoding='utf-8') as f:
                f.writelines(new_lines)
        except Exception as e:
            logger.error(f'Error persisting .env: {e}')

    return {
        'success': True,
        'message': 'Settings updated successfully.',
        'telephony_provider': getattr(settings, 'TELEPHONY_PROVIDER', 'twilio'),
        'twilio_mode': getattr(settings, 'TWILIO_MODE', 'mock'),
        'twilio_account_sid': getattr(settings, 'TWILIO_ACCOUNT_SID', '')
    }

@router.post('/test-twilio')
def test_twilio_connection(req: Optional[TwilioTestRequest] = None):
    sid = req.account_sid if (req and req.account_sid) else settings.TWILIO_ACCOUNT_SID
    token = req.auth_token if (req and req.auth_token) else settings.TWILIO_AUTH_TOKEN
    return TwilioService.test_credentials(sid, token)

@router.post('/test-exotel')
def test_exotel_connection():
    if not settings.EXOTEL_API_KEY or not settings.EXOTEL_API_TOKEN:
        return {'success': False, 'error': 'Missing API Key or API Token.'}
    sid = settings.EXOTEL_ACCOUNT_SID
    auth = (settings.EXOTEL_API_KEY, settings.EXOTEL_API_TOKEN)
    clusters = [('Mumbai Cluster', f'https://api.in.exotel.com/v1/Accounts/{sid}'), ('Global Cluster', f'https://api.exotel.com/v1/Accounts/{sid}')]
    results = []
    for name, url in clusters:
        try:
            res = requests.get(url, auth=auth, timeout=6)
            if res.status_code == 200:
                return {'success': True, 'cluster': name, 'message': f'Successfully connected to Exotel ({name})! Account SID: {sid} verified.'}
            results.append(f'{name}: HTTP {res.status_code} ({res.text[:100]})')
        except Exception as e:
            results.append(f'{name}: {e}')
    return {'success': False, 'error': 'Exotel authentication failed.', 'details': results}
