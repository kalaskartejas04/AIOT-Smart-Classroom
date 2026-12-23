from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from backend.app.core.config import settings
from backend.app.core.database import engine, Base, SessionLocal
from backend.app.websocket.connection_manager import manager
from backend.app.api import (
    routes_auth,
    routes_students,
    routes_teachers,
    routes_attendance,
    routes_calls,
    routes_twilio,
    routes_exotel,
    routes_iot,
    routes_reports,
    routes_analytics,
    routes_demo,
    routes_settings
)

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("smart_classroom")

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing AIoT Smart Classroom Parent Communication Assistant...")
    # Create all database tables
    Base.metadata.create_all(bind=engine)
    
    # Auto-seed sample students and default teacher if empty
    from backend.seed_data import seed_database
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    
    logger.info("System initialized successfully. Ready for attendance & parent communication.")
    yield
    logger.info("Shutting down AIoT Classroom backend...")

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Automated Multilingual Voice Calling & IoT Classroom Attendance System",
    version=settings.VERSION,
    lifespan=lifespan
)

# CORS Middleware configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins for local development and demo
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API Routers
app.include_router(routes_auth.router)
app.include_router(routes_students.router)
app.include_router(routes_teachers.router)
app.include_router(routes_attendance.router)
app.include_router(routes_calls.router)
app.include_router(routes_twilio.router)
app.include_router(routes_exotel.router)
app.include_router(routes_iot.router)
app.include_router(routes_reports.router)
app.include_router(routes_analytics.router)
app.include_router(routes_demo.router)
app.include_router(routes_settings.router)

# ----------------- WebSockets -----------------
@app.websocket("/ws/live-calls")
async def websocket_live_calls(websocket: WebSocket):
    await manager.connect(websocket, client_type="dashboard")
    try:
        while True:
            # Keep-alive loop
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket, client_type="dashboard")
    except Exception:
        manager.disconnect(websocket, client_type="dashboard")

@app.websocket("/ws/iot")
async def websocket_iot_hardware(websocket: WebSocket):
    await manager.connect(websocket, client_type="iot")
    try:
        while True:
            data = await websocket.receive_text()
            logger.info(f"Received raw WebSocket message from IoT: {data}")
    except WebSocketDisconnect:
        manager.disconnect(websocket, client_type="iot")
    except Exception:
        manager.disconnect(websocket, client_type="iot")

import os
from fastapi.staticfiles import StaticFiles
from starlette.responses import FileResponse

# ----------------- Health & Root -----------------
@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "exotel_mode": settings.EXOTEL_MODE,
        "iot_device": settings.IOT_DEVICE_ID
    }

@app.get("/api/info")
def root_info():
    return {
        "project": settings.PROJECT_NAME,
        "tagline": settings.TAGLINE,
        "version": settings.VERSION,
        "status": "online",
        "telephony_mode": settings.EXOTEL_MODE,
        "ai_provider": settings.AI_PROVIDER,
        "class_teacher": settings.CLASS_TEACHER_NAME,
        "docs_url": "/docs"
    }

# ----------------- Frontend SPA Mounting -----------------
dist_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "dist"))
assets_dir = os.path.join(dist_dir, "assets")

if os.path.exists(assets_dir):
    app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

@app.get("/")
async def root(request: Request):
    accept = request.headers.get("accept", "")
    index_file = os.path.join(dist_dir, "index.html")
    if "text/html" in accept and os.path.exists(index_file):
        return FileResponse(index_file)
    return {
        "project": settings.PROJECT_NAME,
        "tagline": settings.TAGLINE,
        "version": settings.VERSION,
        "status": "online",
        "telephony_mode": settings.EXOTEL_MODE,
        "ai_provider": settings.AI_PROVIDER,
        "class_teacher": settings.CLASS_TEACHER_NAME,
        "docs_url": "/docs"
    }

@app.get("/{full_path:path}")
async def serve_spa_frontend(full_path: str):
    if full_path.startswith("api") or full_path.startswith("ws") or full_path in ["docs", "redoc", "openapi.json"]:
        return None
    file_path = os.path.join(dist_dir, full_path)
    if os.path.exists(file_path) and os.path.isfile(file_path):
        return FileResponse(file_path)
    index_file = os.path.join(dist_dir, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return {"status": "not found"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app.main:app", host="0.0.0.0", port=settings.APP_PORT, reload=True)
