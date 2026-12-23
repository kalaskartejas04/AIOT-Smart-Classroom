from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from backend.app.core.security import create_access_token, get_current_user
from backend.app.core.config import settings

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

class LoginRequest(BaseModel):
    username: str
    password: str

class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    name: str

@router.post("/login", response_model=LoginResponse)
def login(req: LoginRequest):
    # Teacher & Admin demo credentials
    if req.username.lower() in ["teacher", "madhuri"] and req.password == "teacher123":
        token = create_access_token({
            "sub": "teacher_madhuri",
            "name": settings.CLASS_TEACHER_NAME,
            "role": "Teacher"
        })
        return LoginResponse(
            access_token=token,
            role="Teacher",
            name=settings.CLASS_TEACHER_NAME
        )
    elif req.username.lower() == "admin" and req.password == "admin123":
        token = create_access_token({
            "sub": "admin_principal",
            "name": "Head of Department / Admin",
            "role": "Admin"
        })
        return LoginResponse(
            access_token=token,
            role="Admin",
            name="Head of Department"
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials. Use teacher/teacher123 or admin/admin123"
        )

@router.get("/me")
def get_profile(current_user: dict = Depends(get_current_user)):
    return current_user
