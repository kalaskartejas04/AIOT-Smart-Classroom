#!/usr/bin/env python3
"""
AIoT Smart Classroom Assistant — Virtual ESP32-S3 Hardware Emulator
Mirrors the physical ESP32-S3 hardware with live OLED display rendering,
LED indicators, and interactive pushbuttons (PTT, Confirm, Cancel).
"""

import sys
import time
import os
import requests
import json
import threading

BACKEND_URL = "http://localhost:8000"

class VirtualESP32:
    def __init__(self, backend_url=BACKEND_URL):
        self.backend_url = backend_url
        self.running = True
        self.green_led = True
        self.red_led = False
        self.status = "READY"
        self.oled_lines = [
            "AIoT CLASSROOM",
            "ASSISTANT",
            "Status: READY",
            "Wi-Fi: Connected"
        ]
        self.absent_count = 0
        self.current_operation = "Idle / Ready"

    def fetch_status(self):
        try:
            res = requests.get(f"{self.backend_url}/api/iot/status", timeout=2)
            if res.status_code == 200:
                data = res.json()
                self.status = data.get("status", "READY")
                self.oled_lines = data.get("oled_lines", self.oled_lines)
                self.absent_count = data.get("absent_count", 0)
                self.current_operation = data.get("current_operation", "Standby")
                
                # Update LED simulation
                if self.status in ["CALLING_PARENT", "PROCESSING"]:
                    self.green_led = True
                    self.red_led = True
                elif self.status == "ERROR":
                    self.green_led = False
                    self.red_led = True
                else:
                    self.green_led = True
                    self.red_led = False
        except Exception:
            self.status = "OFFLINE"
            self.oled_lines = ["AIoT CLASSROOM", "STATUS: OFFLINE", "Cannot reach host", "Check 127.0.0.1"]
            self.green_led = False
            self.red_led = True

    def render_screen(self):
        os.system("cls" if os.name == "nt" else "clear")
        g_led = "[ 🟢 GREEN: ON  ]" if self.green_led else "[ ⚫ GREEN: OFF ]"
        r_led = "[ 🔴 RED: ON    ]" if self.red_led else "[ ⚫ RED: OFF   ]"

        print("=" * 50)
        print("  AIoT ESP32-S3 CLASSROOM HARDWARE EMULATOR")
        print("=" * 50)
        print(f"  Status: {self.status:<14} Operation: {self.current_operation[:18]}")
        print(f"  LEDs:   {g_led}  {r_led}")
        print("-" * 50)
        print("  ┌──────────────────────────────────────────┐")
        print(f"  │ {self.oled_lines[0]:^40} │")
        print(f"  │ {self.oled_lines[1]:^40} │")
        print(f"  │ {self.oled_lines[2]:^40} │")
        print(f"  │ {self.oled_lines[3]:^40} │")
        print("  └──────────────────────────────────────────┘")
        print("-" * 50)
        print("  PHYSICAL BUTTONS:")
        print("  [1] BTN 1: Push-to-Talk (Voice: 'Roll 24 is absent')")
        print("  [2] BTN 2: [ CONFIRM & CONTACT PARENTS ]")
        print("  [3] BTN 3: Cancel / Emergency Stop")
        print("  [4] Custom Voice Command (EN / HI / MR)")
        print("  [Q] Exit Emulator")
        print("=" * 50)

    def trigger_button(self, choice):
        if choice == "1":
            print("\n>>> [BTN 1 PRESSED] Speaking: 'Roll number 24 is absent'...")
            try:
                res = requests.post(
                    f"{self.backend_url}/api/attendance/voice-parse",
                    json={"command_text": "Roll number 24 is absent", "language": "auto"},
                    timeout=5
                )
                print("Response:", res.json().get("message", "Staged."))
            except Exception as e:
                print("Error:", e)
            time.sleep(1.5)

        elif choice == "2":
            print("\n>>> [BTN 2 PRESSED] Confirming Attendance & Enqueuing Parent Calls...")
            try:
                res = requests.post(
                    f"{self.backend_url}/api/iot/command",
                    json={"action": "CONFIRM_CALLS"},
                    timeout=5
                )
                print("Response:", res.json())
            except Exception as e:
                print("Error:", e)
            time.sleep(1.5)

        elif choice == "3":
            print("\n>>> [BTN 3 PRESSED] Emergency Stop Calling...")
            try:
                res = requests.post(
                    f"{self.backend_url}/api/iot/command",
                    json={"action": "CANCEL_CALLS"},
                    timeout=5
                )
                print("Response:", res.json())
            except Exception as e:
                print("Error:", e)
            time.sleep(1.5)

        elif choice == "4":
            cmd = input("\nEnter voice command (e.g., 'Roll numbers 12, 18 and 24 are absent' or 'रोल 24 गैरहजर आहे'): ")
            if cmd.strip():
                try:
                    res = requests.post(
                        f"{self.backend_url}/api/attendance/voice-parse",
                        json={"command_text": cmd.strip(), "language": "auto"},
                        timeout=5
                    )
                    print("Response:", res.json().get("message"))
                except Exception as e:
                    print("Error:", e)
                time.sleep(1.5)

    def start(self):
        def polling_loop():
            while self.running:
                self.fetch_status()
                time.sleep(1.5)

        t = threading.Thread(target=polling_loop, daemon=True)
        t.start()

        while self.running:
            self.render_screen()
            try:
                choice = input("Select Action (1-4, Q to quit): ").strip().upper()
                if choice == "Q":
                    self.running = False
                    break
                elif choice in ["1", "2", "3", "4"]:
                    self.trigger_button(choice)
            except (KeyboardInterrupt, EOFError):
                self.running = False
                break

if __name__ == "__main__":
    emulator = VirtualESP32()
    emulator.start()
