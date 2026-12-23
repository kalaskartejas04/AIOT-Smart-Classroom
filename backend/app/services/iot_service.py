from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple
from sqlalchemy.orm import Session
from backend.app.models.models import IoTDevice, Attendance
from backend.app.websocket.connection_manager import manager
from backend.app.core.config import settings
import logging

logger = logging.getLogger("smart_classroom.iot")

class IoTService:
    @staticmethod
    def get_or_create_device(db: Session, device_id: str = "CLASSROOM_01") -> IoTDevice:
        device = db.query(IoTDevice).filter(IoTDevice.device_id == device_id).first()
        if not device:
            device = IoTDevice(
                device_id=device_id,
                status="READY",
                wifi_status="CONNECTED",
                ip_address="192.168.1.105",
                last_seen=datetime.utcnow(),
                current_operation="Idle / Standby",
                device_health="NORMAL",
                oled_line1="AIoT CLASSROOM",
                oled_line2="ASSISTANT",
                oled_line3="Status: READY",
                oled_line4="Wi-Fi: Connected"
            )
            db.add(device)
            db.commit()
            db.refresh(device)
        return device

    @staticmethod
    def update_heartbeat(db: Session, device_id: str, wifi_status: str = "CONNECTED", ip_address: str = "192.168.1.105") -> IoTDevice:
        device = IoTService.get_or_create_device(db, device_id)
        device.last_seen = datetime.utcnow()
        device.wifi_status = wifi_status
        device.ip_address = ip_address
        db.commit()
        db.refresh(device)
        return device

    @staticmethod
    async def update_oled_and_status(
        db: Session,
        device_id: str = "CLASSROOM_01",
        status: str = "READY",
        line3: Optional[str] = None,
        line4: Optional[str] = None,
        operation: Optional[str] = None,
        green_led: bool = True,
        red_led: bool = False
    ) -> IoTDevice:
        device = IoTService.get_or_create_device(db, device_id)
        device.status = status
        device.last_seen = datetime.utcnow()
        if operation:
            device.current_operation = operation
        if line3:
            device.oled_line3 = line3
        if line4:
            device.oled_line4 = line4

        db.commit()
        db.refresh(device)

        # Count absent students for today
        today = datetime.utcnow().date()
        absent_count = db.query(Attendance).filter(
            Attendance.date == today,
            Attendance.status == "ABSENT"
        ).count()

        # Broadcast update to web clients & ESP32 WebSockets
        payload = {
            "device_id": device.device_id,
            "status": device.status,
            "wifi_status": device.wifi_status,
            "ip_address": device.ip_address,
            "last_seen": device.last_seen.isoformat(),
            "current_operation": device.current_operation,
            "device_health": device.device_health,
            "absent_count": absent_count,
            "green_led": green_led,
            "red_led": red_led,
            "oled_lines": [
                device.oled_line1,
                device.oled_line2,
                device.oled_line3,
                device.oled_line4
            ]
        }
        await manager.broadcast_iot_state(payload)
        return device

    @staticmethod
    def format_oled_absent_display(roll_numbers: List[int]) -> Tuple[str, str]:
        if len(roll_numbers) == 1:
            line3 = f"Roll {roll_numbers[0]} ABSENT"
            line4 = "Waiting Confirm..."
        else:
            rolls_str = ",".join(str(r) for r in roll_numbers[:3])
            if len(roll_numbers) > 3:
                rolls_str += "..."
            line3 = f"Rolls: {rolls_str}"
            line4 = f"Total: {len(roll_numbers)} ABSENT"
        return line3, line4
