import os
import sys
import time
import socket
import threading
import webbrowser
import uvicorn

def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

BASE_DIR = get_base_dir()
os.environ["PRINTDROP_BASE_DIR"] = BASE_DIR

from app.main import app, start_background_services

def wait_and_open_browser(port: int):
    url = f"http://127.0.0.1:{port}/admin"
    for _ in range(30):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                webbrowser.open(url)
                return
        except OSError:
            time.sleep(0.3)

if __name__ == "__main__":
    port = int(os.environ.get("PRINTDROP_PORT", "8080"))
    start_background_services()
    threading.Thread(target=wait_and_open_browser, args=(port,), daemon=True).start()
    print("====================================================")
    print(f"  PrintDrop Server Running at http://localhost:{port}")
    print(f"  Admin Dashboard: http://localhost:{port}/admin")
    print("====================================================")
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="warning")
