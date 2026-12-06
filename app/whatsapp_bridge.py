import os
import uuid
import threading
import httpx
from app.database import DATA_DIR, UPLOAD_DIR, PROCESSED_DIR, get_settings
from app.pdf_engine import convert_to_pdf
from app.tunnel_manager import get_local_ip

WA_SESSIONS: dict[str, dict] = {}
SENDER_TO_SESSION: dict[str, str] = {}

WA_STATE = {
    "connected": False,
    "qr_data": "",
    "status_text": "Disconnected (Enable in Setup)",
    "library_available": False
}

_neonize_client = None

try:
    from neonize.client import NewClient
    from neonize.events import ConnectedEv, MessageEv, QREv
    WA_STATE["library_available"] = True
except ImportError:
    WA_STATE["library_available"] = False

def get_or_create_wa_session(chat_id: str) -> str:
    if chat_id in SENDER_TO_SESSION:
        token = SENDER_TO_SESSION[chat_id]
        if token in WA_SESSIONS:
            return token
    token = f"WA-{uuid.uuid4().hex[:5].upper()}"
    WA_SESSIONS[token] = {"chat_id": chat_id, "file_ids": []}
    SENDER_TO_SESSION[chat_id] = token
    return token

def build_session_url(token: str) -> str:
    settings = get_settings()
    base = settings.get("public_url", "").strip().rstrip("/")
    if not base:
        base = f"http://{get_local_ip()}:8080"
    return f"{base}/?session={token}"

def ingest_whatsapp_bytes(chat_id: str, filename: str, raw_bytes: bytes, draft_store: dict) -> str:
    ext = os.path.splitext(filename or ".pdf")[1].lower() or ".pdf"
    raw_path = os.path.join(UPLOAD_DIR, f"{uuid.uuid4().hex}{ext}")
    with open(raw_path, "wb") as f:
        f.write(raw_bytes)

    res = convert_to_pdf(raw_path, PROCESSED_DIR)
    if res["status"] == "OK" and os.path.exists(raw_path):
        os.remove(raw_path)

    if res["status"] == "ERROR":
        if os.path.exists(raw_path):
            os.remove(raw_path)
        return f"⚠️ Sorry, could not process *{filename}*: {res['error']}"

    file_id = uuid.uuid4().hex
    draft_store[file_id] = {
        "file_id": file_id,
        "filename": filename,
        "status": res["status"],
        "pdf_path": res["pdf_path"],
        "page_count": res.get("page_count", 0),
        "page_size": res.get("page_size", "A4")
    }

    token = get_or_create_wa_session(chat_id)
    WA_SESSIONS[token]["file_ids"].append(file_id)
    count = len(WA_SESSIONS[token]["file_ids"])
    link = build_session_url(token)
    pages_info = "🔒 Password-protected PDF" if res["status"] == "LOCKED" else f"{res['page_count']} page(s) • {res['page_size']}"

    return (
        f"✅ *Received:* {filename} ({pages_info})\n"
        f"📂 *Total files in your cart:* {count}\n\n"
        f"👉 *Tap here to select Copies, Color/B&W & Pay via UPI:*\n{link}\n\n"
        f"_(Or forward more files to add them to the same order)_"
    )

def send_whatsapp_notification(chat_id: str, message: str):
    if not chat_id:
        return
    settings = get_settings()
    if _neonize_client and WA_STATE["connected"]:
        try:
            from neonize.utils import build_jid
            jid = build_jid(chat_id.split("@")[0])
            _neonize_client.send_message(jid, message)
            return
        except Exception:
            pass

    token = settings.get("wa_cloud_token", "").strip()
    phone_id = settings.get("wa_phone_id", "").strip()
    if token and phone_id:
        try:
            httpx.post(
                f"https://graph.facebook.com/v21.0/{phone_id}/messages",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "messaging_product": "whatsapp",
                    "to": chat_id,
                    "type": "text",
                    "text": {"body": message}
                },
                timeout=10
            )
        except Exception:
            pass

def start_local_whatsapp_bridge(draft_store: dict):
    global _neonize_client
    if not WA_STATE["library_available"]:
        WA_STATE["status_text"] = "Install 'neonize' (pip install neonize) for Local QR Pairing, or use Cloud API."
        return
    if _neonize_client is not None:
        return

    def _runner():
        global _neonize_client
        try:
            session_db = os.path.join(DATA_DIR, "wa_session.sqlite3")
            client = NewClient(session_db)
            _neonize_client = client

            @client.event(QREv)
            def on_qr(_, qr_ev: QREv):
                WA_STATE["connected"] = False
                WA_STATE["qr_data"] = qr_ev.Codes[0] if qr_ev.Codes else ""
                WA_STATE["status_text"] = "Scan QR Code with Shop WhatsApp (Linked Devices)"

            @client.event(ConnectedEv)
            def on_connected(_, __):
                WA_STATE["connected"] = True
                WA_STATE["qr_data"] = ""
                WA_STATE["status_text"] = "Connected & Listening for Print Files"

            @client.event(MessageEv)
            def on_message(_, msg: MessageEv):
                try:
                    info = msg.Info
                    if info.MessageSource.IsFromMe:
                        return
                    sender = info.MessageSource.Sender.User
                    m = msg.Message
                    raw_bytes = None
                    fname = "whatsapp_file.pdf"

                    if m.HasField("documentMessage"):
                        fname = m.documentMessage.fileName or "document.pdf"
                        raw_bytes = client.download_any(m)
                    elif m.HasField("imageMessage"):
                        fname = f"photo_{uuid.uuid4().hex[:6]}.jpg"
                        raw_bytes = client.download_any(m)

                    if raw_bytes:
                        reply = ingest_whatsapp_bytes(sender, fname, raw_bytes, draft_store)
                        client.send_message(info.MessageSource.Chat, reply)
                    else:
                        settings = get_settings()
                        base_url = settings.get("public_url", "").strip() or f"http://{get_local_ip()}:8080"
                        client.send_message(
                            info.MessageSource.Chat,
                            f"👋 Welcome to *{settings['shop_name']}*!\nForward any PDF, Word, Excel, or Photo here to print, or open our portal:\n{base_url}"
                        )
                except Exception:
                    pass

            WA_STATE["status_text"] = "Starting WhatsApp Web Bridge..."
            client.connect()
        except Exception as e:
            WA_STATE["status_text"] = f"Bridge stopped: {e}"

    threading.Thread(target=_runner, daemon=True).start()
