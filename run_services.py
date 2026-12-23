import os
import sys
import time
import re
import subprocess
import threading
import requests

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
CLOUDFLARED_EXE = os.path.join(PROJECT_ROOT, "tools", "cloudflared.exe")
PYTHON_EXE = os.path.join(PROJECT_ROOT, "backend", "venv", "Scripts", "python.exe")
TUNNEL_FILE = os.path.join(PROJECT_ROOT, "current_tunnel_url.txt")
ENV_FILE = os.path.join(PROJECT_ROOT, ".env")
CONFIG_FILE = os.path.join(PROJECT_ROOT, "backend", "app", "core", "config.py")

current_active_url = None
cloudflared_proc = None

def update_tunnel_url(url: str):
    global current_active_url
    current_active_url = url
    print(f"\n=======================================================", flush=True)
    print(f"[TUNNEL ACTIVE] Public HTTPS URL: {url}", flush=True)
    print(f"=======================================================\n", flush=True)
    try:
        # 1. Write to current_tunnel_url.txt
        with open(TUNNEL_FILE, "w", encoding="utf-8") as f:
            f.write(url)
        
        # 2. Update .env
        if os.path.exists(ENV_FILE):
            with open(ENV_FILE, "r", encoding="utf-8") as f:
                content = f.read()
            content = re.sub(r"TWILIO_PUBLIC_BASE_URL=.*", f"TWILIO_PUBLIC_BASE_URL={url}", content)
            content = re.sub(r"TWILIO_WEBHOOK_URL=.*", f"TWILIO_WEBHOOK_URL={url}/api/twilio", content)
            content = re.sub(r"TWILIO_VOICE_URL=.*", f"TWILIO_VOICE_URL={url}/api/twilio/voice", content)
            with open(ENV_FILE, "w", encoding="utf-8") as f:
                f.write(content)
                
        # 3. Update config.py
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                content = f.read()
            content = re.sub(r'TWILIO_PUBLIC_BASE_URL:\s*str\s*=\s*"[^"]*"', f'TWILIO_PUBLIC_BASE_URL: str = "{url}"', content)
            content = re.sub(r'TWILIO_WEBHOOK_URL:\s*str\s*=\s*"[^"]*"', f'TWILIO_WEBHOOK_URL: str = "{url}/api/twilio"', content)
            content = re.sub(r'TWILIO_VOICE_URL:\s*str\s*=\s*"[^"]*"', f'TWILIO_VOICE_URL: str = "{url}/api/twilio/voice"', content)
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                f.write(content)
        print(f"[TUNNEL] Successfully configured Voice Webhook: {url}/api/twilio/voice", flush=True)
    except Exception as e:
        print(f"[TUNNEL ERROR] Updating configuration: {e}", flush=True)

def start_backend():
    cmd = [
        PYTHON_EXE, "-m", "uvicorn", "backend.app.main:app",
        "--host", "127.0.0.1", "--port", "8000",
        "--workers", "2",
        "--timeout-keep-alive", "30"
    ]
    return subprocess.Popen(cmd, cwd=PROJECT_ROOT)

def health_watchdog():
    """
    Periodically checks if the tunnel is responsive. If unreachable, restarts cloudflared.
    """
    global current_active_url, cloudflared_proc
    fail_count = 0
    time.sleep(30) # initial grace period for DNS propagation

    session = requests.Session()
    session.trust_env = False

    while True:
        time.sleep(20)
        if current_active_url and cloudflared_proc:
            try:
                # Test the public voice route with 8s timeout without proxy delays
                r = session.get(f"{current_active_url}/api/iot/status", timeout=8)
                if r.status_code == 200:
                    fail_count = 0
                    continue
                else:
                    fail_count += 1
                    print(f"[WATCHDOG WARNING] Tunnel returned HTTP {r.status_code} (fail count: {fail_count}/3)", flush=True)
            except Exception as e:
                # Immediate second chance check before incrementing fail_count
                time.sleep(2)
                try:
                    r2 = session.get(f"{current_active_url}/api/iot/status", timeout=8)
                    if r2.status_code == 200:
                        fail_count = 0
                        continue
                except Exception:
                    pass
                fail_count += 1
                err_text = str(e)
                print(f"[WATCHDOG WARNING] Tunnel check warning: {err_text[:120]} (fail count: {fail_count}/3)", flush=True)
                # If DNS resolution fails completely, the tunnel subdomain was deleted from Cloudflare edge
                if "nameresolutionerror" in err_text.lower() or "11001" in err_text or "getaddrinfo failed" in err_text.lower():
                    if fail_count >= 2:
                        fail_count = 3

            if fail_count >= 3:
                print("[WATCHDOG ALERT] Tunnel is dead. Restarting cloudflared to get a fresh public URL...", flush=True)
                fail_count = 0
                if cloudflared_proc:
                    try:
                        cloudflared_proc.terminate()
                    except Exception:
                        pass

def run_tunnel_loop():
    global cloudflared_proc
    while True:
        print("[TUNNEL] Launching cloudflared tunnel to http://127.0.0.1:8000...", flush=True)
        try:
            cloudflared_proc = subprocess.Popen(
                [
                    CLOUDFLARED_EXE, "tunnel",
                    "--protocol", "http2",
                    "--url", "http://127.0.0.1:8000",
                    "--no-chunked-encoding",
                    "--retries", "5"
                ],
                cwd=PROJECT_ROOT,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1
            )
            for line in iter(cloudflared_proc.stdout.readline, ''):
                line_str = line.strip()
                if "trycloudflare.com" in line_str:
                    match = re.search(r"https://([a-zA-Z0-9-]+)\.trycloudflare\.com", line_str)
                    if match:
                        subdomain = match.group(1).lower()
                        if subdomain not in ["api", "pkg", "dash", "developers", "www"]:
                            url = match.group(0)
                            update_tunnel_url(url)
                elif "ERR" in line_str or "error" in line_str.lower():
                    print(f"[CLOUDFLARED LOG] {line_str}", flush=True)
                    if "tunnel not found" in line_str.lower() or "unauthorized" in line_str.lower():
                        print("[TUNNEL ALERT] Cloudflare edge invalidated the tunnel session. Restarting immediately...", flush=True)
                        try:
                            cloudflared_proc.terminate()
                        except Exception:
                            pass
                        break
            cloudflared_proc.wait()
        except Exception as e:
            print(f"[TUNNEL ERROR] {e}", flush=True)
        print("[TUNNEL] Cloudflared exited. Re-initiating in 2 seconds...", flush=True)
        time.sleep(2)

def main():
    print("[RUNNER] Starting AIoT Smart Classroom Telephony & API services...", flush=True)
    b_proc = start_backend()
    t_thread = threading.Thread(target=run_tunnel_loop, daemon=True)
    t_thread.start()
    w_thread = threading.Thread(target=health_watchdog, daemon=True)
    w_thread.start()
    
    try:
        b_proc.wait()
    except KeyboardInterrupt:
        b_proc.terminate()

if __name__ == "__main__":
    main()

