import os
import shutil
import socket
import subprocess

BASE_DIR = os.environ.get("PRINTDROP_BASE_DIR", os.getcwd())
_tunnel_proc = None

def find_cloudflared() -> str | None:
    candidates = [
        os.path.join(BASE_DIR, "bin", "cloudflared.exe"),
        os.path.join(BASE_DIR, "cloudflared.exe"),
        shutil.which("cloudflared") or ""
    ]
    for path in candidates:
        if path and os.path.exists(path):
            return path
    return None

def get_local_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

def start_named_tunnel(token: str) -> tuple[bool, str]:
    global _tunnel_proc
    stop_tunnel()
    token = (token or "").strip()
    if not token:
        return False, "No Cloudflare Tunnel token configured."
    cf = find_cloudflared()
    if not cf:
        return False, "cloudflared binary not found in /bin folder."
    try:
        _tunnel_proc = subprocess.Popen(
            [cf, "tunnel", "--no-autoupdate", "run", "--token", token],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        return True, "Cloudflare Permanent Named Tunnel is active."
    except Exception as e:
        return False, f"Tunnel failed to start: {e}"

def stop_tunnel():
    global _tunnel_proc
    if _tunnel_proc and _tunnel_proc.poll() is None:
        _tunnel_proc.terminate()
    _tunnel_proc = None

def is_tunnel_running() -> bool:
    return _tunnel_proc is not None and _tunnel_proc.poll() is None
