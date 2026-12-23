from typing import List, Dict, Any
from fastapi import WebSocket
import json
import logging

logger = logging.getLogger("smart_classroom.ws")

class ConnectionManager:
    def __init__(self):
        # Active client connections for live dashboard
        self.active_connections: List[WebSocket] = []
        # Active connections for IoT devices / emulators
        self.iot_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket, client_type: str = "dashboard"):
        await websocket.accept()
        if client_type == "iot":
            self.iot_connections.append(websocket)
            logger.info("New IoT hardware / emulator WebSocket connected")
        else:
            self.active_connections.append(websocket)
            logger.info("New Dashboard WebSocket connected")

    def disconnect(self, websocket: WebSocket, client_type: str = "dashboard"):
        if client_type == "iot" and websocket in self.iot_connections:
            self.iot_connections.remove(websocket)
        elif websocket in self.active_connections:
            self.active_connections.remove(websocket)
        logger.info(f"WebSocket client disconnected ({client_type})")

    async def broadcast_call_event(self, event_type: str, data: Dict[str, Any]):
        """Broadcast live call status updates to all dashboard clients."""
        payload = json.dumps({
            "type": event_type,
            "data": data
        })
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_text(payload)
            except Exception as e:
                logger.warning(f"Failed to send to client: {e}")
                disconnected.append(connection)
        for conn in disconnected:
            if conn in self.active_connections:
                self.active_connections.remove(conn)

    async def broadcast_iot_state(self, device_data: Dict[str, Any]):
        """Broadcast IoT state updates to both dashboard and physical/virtual devices."""
        payload = json.dumps({
            "type": "iot_state_update",
            "data": device_data
        })
        # Broadcast to dashboard clients
        for connection in list(self.active_connections):
            try:
                await connection.send_text(payload)
            except Exception:
                pass
        # Broadcast to IoT device websockets
        for connection in list(self.iot_connections):
            try:
                await connection.send_text(payload)
            except Exception:
                pass

manager = ConnectionManager()
