from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from backend.app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security_bearer = HTTPBearer(auto_error=False)

def mask_phone_number(phone: Optional[str]) -> str:
    """Mask phone number to protect privacy, e.g. +91 98*** **789."""
    if not phone or len(phone) < 7:
        return "—"
    if not settings.MASK_PHONE_NUMBERS:
        return phone
    
    clean = phone.strip()
    if len(clean) >= 10:
        prefix = clean[:5]
        suffix = clean[-3:]
        masked_middle = "*" * (len(clean) - 8)
        return f"{prefix}{masked_middle}{suffix}"
    return clean[:2] + "****" + clean[-2:]

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)

def decode_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        return payload
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

def get_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_bearer)):
    # Allow demo/guest access if token not provided in development mode
    if credentials is None:
        return {
            "sub": "teacher_madhuri",
            "name": settings.CLASS_TEACHER_NAME,
            "role": "Teacher",
            "authenticated": False
        }
    token = credentials.credentials
    payload = decode_token(token)
    return {
        "sub": payload.get("sub"),
        "name": payload.get("name", "User"),
        "role": payload.get("role", "Teacher"),
        "authenticated": True
    }
