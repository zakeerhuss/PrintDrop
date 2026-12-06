import os
import io
import json
import time
import uuid
import urllib.parse
import threading
from datetime import datetime, timedelta
import httpx
import qrcode
from fastapi import FastAPI, UploadFile, File, Form, Request, HTTPException
from fastapi.responses import HTMLResponse, Response, PlainTextResponse
from fastapi.templating import Jinja2Templates

from app.database import (
    UPLOAD_DIR, PROCESSED_DIR, init_db, get_db, get_settings, update_settings, next_job_id
)
from app.pdf_engine import convert_to_pdf, unlock_pdf, render_preview_png, calculate_item_price
from app.printer_manager import list_installed_printers, execute_job_print
from app.tunnel_manager import start_named_tunnel, is_tunnel_running, get_local_ip
from app.whatsapp_bridge import (
    WA_SESSIONS, WA_STATE, ingest_whatsapp_bytes, send_whatsapp_notification, start_local_whatsapp_bridge
)

BASE_DIR = os.environ.get("PRINTDROP_BASE_DIR", os.getcwd())
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "app", "templates"))

app = FastAPI(title="PrintDrop")
DRAFT_FILES = {}

def cleanup_worker():
    while True:
        try:
            now = datetime.utcnow()
            conn = get_db()
            rows = conn.execute("SELECT job_id, status, items_json, created_at, printed_at FROM jobs WHERE files_deleted=0").fetchall()
            for r in rows:
                should_delete = False
                if r["status"] == "PRINTED" and r["printed_at"]:
                    if now - datetime.fromisoformat(r["printed_at"]) > timedelta(minutes=15):
                        should_delete = True
                elif r["status"] == "UNPAID":
                    if now - datetime.fromisoformat(r["created_at"]) > timedelta(minutes=30):
                        should_delete = True

                if should_delete:
                    for item in json.loads(r["items_json"]):
                        for key in ("pdf_path", "back_pdf_path"):
                            p = item.get(key)
                            if p and os.path.exists(p):
                                os.remove(p)
                    conn.execute("UPDATE jobs SET files_deleted=1 WHERE job_id=?", (r["job_id"],))
            conn.commit()
            conn.close()
        except Exception:
            pass
        time.sleep(60)

def start_background_services():
    init_db()
    settings = get_settings()
    if settings.get("cf_tunnel_token"):
        start_named_tunnel(settings["cf_tunnel_token"])
    if settings.get("wa_enabled") == "1":
        start_local_whatsapp_bridge(DRAFT_FILES)
    threading.Thread(target=cleanup_worker, daemon=True).start()

# ---------------- CUSTOMER PORTAL ----------------

@app.get("/", response_class=HTMLResponse)
def customer_home(request: Request, session: str = ""):
    settings = get_settings()
    preloaded_files = []
    wa_chat_id = ""
    if session and session in WA_SESSIONS:
        wa_data = WA_SESSIONS[session]
        wa_chat_id = wa_data["chat_id"]
        for fid in wa_data["file_ids"]:
            if fid in DRAFT_FILES:
                meta = DRAFT_FILES[fid]
                preloaded_files.append({
                    "file_id": meta["file_id"],
                    "filename": meta["filename"],
                    "status": meta["status"],
                    "page_count": meta["page_count"],
                    "page_size": meta["page_size"]
                })

    wa_num = "".join(ch for ch in settings.get("wa_number", "") if ch.isdigit())
    wa_direct_link = f"https://wa.me/{wa_num}?text=Hi" if (settings.get("wa_enabled") == "1" and wa_num) else ""

    return templates.TemplateResponse(request, "customer.html", {
        "shop_name": settings["shop_name"],
        "shop_open": settings["shop_open"] == "1",
        "allow_cash": settings["allow_cash"] == "1",
        "rates": settings["rate_card_obj"],
        "preloaded_json": json.dumps(preloaded_files),
        "wa_chat_id": wa_chat_id,
        "wa_direct_link": wa_direct_link
    })

@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...)):
    settings = get_settings()
    if settings["shop_open"] != "1":
        raise HTTPException(status_code=403, detail="Shop orders are currently paused.")

    ext = os.path.splitext(file.filename or "")[1].lower()
    raw_path = os.path.join(UPLOAD_DIR, f"{uuid.uuid4().hex}{ext}")
    content = await file.read()
    if len(content) > 30 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File exceeds 30MB limit.")

    with open(raw_path, "wb") as f:
        f.write(content)

    res = convert_to_pdf(raw_path, PROCESSED_DIR)
    if res["status"] == "OK" and os.path.exists(raw_path):
        os.remove(raw_path)

    if res["status"] == "ERROR":
        if os.path.exists(raw_path):
            os.remove(raw_path)
        raise HTTPException(status_code=400, detail=res["error"])

    file_id = uuid.uuid4().hex
    DRAFT_FILES[file_id] = {
        "file_id": file_id,
        "filename": file.filename,
        "status": res["status"],
        "pdf_path": res["pdf_path"],
        "page_count": res.get("page_count", 0),
        "page_size": res.get("page_size", "A4")
    }
    return {
        "file_id": file_id,
        "filename": file.filename,
        "status": res["status"],
        "page_count": res.get("page_count", 0),
        "page_size": res.get("page_size", "A4")
    }

@app.post("/api/unlock")
async def unlock_uploaded_pdf(file_id: str = Form(...), password: str = Form(...)):
    meta = DRAFT_FILES.get(file_id)
    if not meta:
        raise HTTPException(status_code=404, detail="File session expired.")
    res = unlock_pdf(meta["pdf_path"], password, PROCESSED_DIR)
    if res["status"] != "OK":
        raise HTTPException(status_code=400, detail=res.get("error", "Invalid password."))
    if os.path.exists(meta["pdf_path"]):
        os.remove(meta["pdf_path"])
    meta.update({
        "status": "OK",
        "pdf_path": res["pdf_path"],
        "page_count": res["page_count"],
        "page_size": res["page_size"]
    })
    return {
        "file_id": file_id,
        "status": "OK",
        "page_count": res["page_count"],
        "page_size": res["page_size"]
    }

@app.get("/api/preview/{file_id}")
def preview_file(file_id: str, page: int = 0):
    meta = DRAFT_FILES.get(file_id)
    if not meta or meta["status"] != "OK":
        raise HTTPException(status_code=404, detail="Preview unavailable.")
    png = render_preview_png(meta["pdf_path"], page)
    return Response(content=png, media_type="image/png")

@app.post("/api/quote")
async def quote_cart(request: Request):
    body = await request.json()
    settings = get_settings()
    rates = settings["rate_card_obj"]
    total = 0.0
    breakdown = []
    for item in body.get("items", []):
        meta = DRAFT_FILES.get(item.get("file_id"))
        if not meta or meta["status"] != "OK":
            continue
        item["total_pages"] = meta["page_count"]
        price = calculate_item_price(item, rates)
        total += price
        breakdown.append({"file_id": item["file_id"], "price": price})
    return {"total": round(total, 2), "breakdown": breakdown}

@app.post("/api/checkout")
async def checkout_order(request: Request):
    body = await request.json()
    settings = get_settings()
    rates = settings["rate_card_obj"]
    payment_method = body.get("payment_method", "UPI")
    wa_chat_id = body.get("wa_chat_id", "").strip()

    prepared_items = []
    total = 0.0
    for item in body.get("items", []):
        meta = DRAFT_FILES.get(item.get("file_id"))
        if not meta or meta["status"] != "OK":
            continue
        back_meta = DRAFT_FILES.get(item.get("back_file_id")) if item.get("back_file_id") else None
        item_record = {
            "filename": meta["filename"],
            "pdf_path": meta["pdf_path"],
            "back_pdf_path": back_meta["pdf_path"] if back_meta else "",
            "total_pages": meta["page_count"],
            "copies": max(1, int(item.get("copies", 1))),
            "color_mode": item.get("color_mode", "bw"),
            "color_pages": item.get("color_pages", ""),
            "page_range": item.get("page_range", "all"),
            "duplex": bool(item.get("duplex", False)),
            "nup": int(item.get("nup", 1)),
            "paper_size": item.get("paper_size", meta.get("page_size", "A4")),
            "is_id_card": bool(item.get("is_id_card", False)),
            "spiral_binding": bool(item.get("spiral_binding", False)),
            "lamination": bool(item.get("lamination", False))
        }
        price = calculate_item_price(item_record, rates)
        item_record["price"] = price
        total += price
        prepared_items.append(item_record)

    if not prepared_items:
        raise HTTPException(status_code=400, detail="No valid unlocked files in cart.")

    total = round(total, 2)
    job_id = next_job_id()
    status = "CASH_PENDING" if payment_method == "CASH" else "UPI_PENDING"

    conn = get_db()
    conn.execute(
        "INSERT INTO jobs (job_id, status, payment_method, total_amount, items_json, wa_chat_id, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (job_id, status, payment_method, total, json.dumps(prepared_items), wa_chat_id, datetime.utcnow().isoformat())
    )
    conn.commit()
    conn.close()

    upi_id = settings["upi_id"]
    upi_uri = ""
    if upi_id:
        params = urllib.parse.urlencode({
            "pa": upi_id,
            "pn": settings["shop_name"],
            "am": f"{total:.2f}",
            "tr": job_id,
            "tn": f"PrintDrop {job_id}",
            "cu": "INR"
        })
        upi_uri = f"upi://pay?{params}"

    if wa_chat_id:
        send_whatsapp_notification(
            wa_chat_id,
            f"🧾 *PrintDrop Order Created!*\nJob ID: *{job_id}*\nTotal: *₹{total}* ({payment_method})\nShow *{job_id}* at the counter to print."
        )

    return {
        "job_id": job_id,
        "total": total,
        "status": status,
        "upi_id": upi_id,
        "upi_uri": upi_uri
    }

@app.get("/api/job/{job_id}/status")
def job_status(job_id: str):
    conn = get_db()
    row = conn.execute("SELECT job_id, status, total_amount, payment_method FROM jobs WHERE job_id=?", (job_id.upper(),)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Job ID not found.")
    return dict(row)

@app.get("/api/qr")
def generate_qr(data: str):
    img = qrcode.make(data)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return Response(content=buf.getvalue(), media_type="image/png")

# ---------------- WHATSAPP CLOUD API WEBHOOK & BRIDGE STATUS ----------------

@app.get("/api/whatsapp/status")
def whatsapp_status():
    return WA_STATE

@app.get("/api/whatsapp/webhook")
def verify_wa_webhook(request: Request):
    settings = get_settings()
    mode = request.query_params.get("hub.mode")
    token = request.query_params.get("hub.verify_token")
    challenge = request.query_params.get("hub.challenge", "")
    if mode == "subscribe" and token == settings.get("wa_verify_token", "printdrop_verify"):
        return PlainTextResponse(challenge)
    raise HTTPException(status_code=403, detail="Verification failed")

@app.post("/api/whatsapp/webhook")
async def handle_wa_webhook(request: Request):
    settings = get_settings()
    token = settings.get("wa_cloud_token", "").strip()
    body = await request.json()
    try:
        for entry in body.get("entry", []):
            for change in entry.get("changes", []):
                val = change.get("value", {})
                for msg in val.get("messages", []):
                    sender = msg.get("from", "")
                    mtype = msg.get("type", "")
                    media_id, fname = None, "whatsapp_doc.pdf"
                    if mtype == "document":
                        media_id = msg["document"]["id"]
                        fname = msg["document"].get("filename", "document.pdf")
                    elif mtype == "image":
                        media_id = msg["image"]["id"]
                        fname = f"photo_{uuid.uuid4().hex[:6]}.jpg"

                    if media_id and token:
                        meta_res = httpx.get(
                            f"https://graph.facebook.com/v21.0/{media_id}",
                            headers={"Authorization": f"Bearer {token}"}, timeout=10
                        ).json()
                        dl_url = meta_res.get("url")
                        if dl_url:
                            raw = httpx.get(dl_url, headers={"Authorization": f"Bearer {token}"}, timeout=20).content
                            reply = ingest_whatsapp_bytes(sender, fname, raw, DRAFT_FILES)
                            send_whatsapp_notification(sender, reply)
                    elif sender:
                        base_url = settings.get("public_url", "").strip() or f"http://{get_local_ip()}:8080"
                        send_whatsapp_notification(
                            sender,
                            f"👋 Forward any PDF, Word, or Photo here to print at *{settings['shop_name']}*, or open:\n{base_url}"
                        )
    except Exception:
        pass
    return {"ok": True}

# ---------------- ADMIN DASHBOARD & SETUP WIZARD ----------------

@app.get("/admin", response_class=HTMLResponse)
def admin_dashboard(request: Request):
    settings = get_settings()
    conn = get_db()
    rows = conn.execute("SELECT * FROM jobs ORDER BY created_at DESC LIMIT 100").fetchall()
    conn.close()

    jobs = []
    today_str = datetime.utcnow().date().isoformat()
    upi_total, cash_total, pages_total = 0.0, 0.0, 0
    for r in rows:
        j = dict(r)
        j["items"] = json.loads(j["items_json"])
        jobs.append(j)
        if j["created_at"].startswith(today_str) and j["status"] == "PRINTED":
            if j["payment_method"] == "CASH":
                cash_total += j["total_amount"]
            else:
                upi_total += j["total_amount"]
            for it in j["items"]:
                pages_total += it["total_pages"] * it["copies"]

    local_url = f"http://{get_local_ip()}:8080"
    shop_qr_url = settings["public_url"].strip() or local_url

    return templates.TemplateResponse(request, "admin.html", {
        "settings": settings,
        "printers": list_installed_printers(),
        "jobs": jobs,
        "tunnel_active": is_tunnel_running(),
        "wa_state": WA_STATE,
        "local_url": local_url,
        "shop_qr_url": shop_qr_url,
        "stats": {"upi": round(upi_total, 2), "cash": round(cash_total, 2), "pages": pages_total}
    })

@app.post("/api/admin/setup")
async def save_admin_setup(request: Request):
    body = await request.json()
    updates = {
        "setup_complete": "1",
        "shop_name": body.get("shop_name", "My Xerox Shop"),
        "upi_id": body.get("upi_id", "").strip(),
        "cf_tunnel_token": body.get("cf_tunnel_token", "").strip(),
        "public_url": body.get("public_url", "").strip().rstrip("/"),
        "printer_bw": body.get("printer_bw", ""),
        "printer_color": body.get("printer_color", ""),
        "printer_a3": body.get("printer_a3", ""),
        "allow_cash": "1" if body.get("allow_cash", True) else "0",
        "wa_enabled": "1" if body.get("wa_enabled", False) else "0",
        "wa_number": body.get("wa_number", "").strip(),
        "wa_cloud_token": body.get("wa_cloud_token", "").strip(),
        "wa_phone_id": body.get("wa_phone_id", "").strip(),
        "wa_verify_token": body.get("wa_verify_token", "printdrop_verify").strip(),
        "rate_card": body.get("rate_card")
    }
    update_settings(updates)
    ok, msg = True, "Saved."
    if updates["cf_tunnel_token"]:
        ok, msg = start_named_tunnel(updates["cf_tunnel_token"])
    if updates["wa_enabled"] == "1":
        start_local_whatsapp_bridge(DRAFT_FILES)
    return {"ok": ok, "message": msg}

@app.post("/api/admin/toggle-shop")
async def toggle_shop():
    s = get_settings()
    new_val = "0" if s["shop_open"] == "1" else "1"
    update_settings({"shop_open": new_val})
    return {"shop_open": new_val == "1"}

@app.post("/api/admin/approve/{job_id}")
async def approve_and_print(job_id: str, request: Request):
    body = await request.json() if request.headers.get("content-type") == "application/json" else {}
    override_printer = body.get("override_printer", "")
    conn = get_db()
    row = conn.execute("SELECT * FROM jobs WHERE job_id=?", (job_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Job not found.")
    if row["files_deleted"] == 1:
        conn.close()
        raise HTTPException(status_code=410, detail="Files already auto-deleted for customer privacy.")

    items = json.loads(row["items_json"])
    settings = get_settings()
    try:
        execute_job_print(items, settings, PROCESSED_DIR, override_printer)
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))

    conn.execute(
        "UPDATE jobs SET status='PRINTED', printed_at=? WHERE job_id=?",
        (datetime.utcnow().isoformat(), job_id)
    )
    conn.commit()
    conn.close()

    if row["wa_chat_id"]:
        send_whatsapp_notification(
            row["wa_chat_id"],
            f"✅ *Job {job_id} is Printed!* Please collect your prints from the counter."
        )

    return {"ok": True, "job_id": job_id}

@app.get("/admin/poster", response_class=HTMLResponse)
def printable_qr_poster(request: Request):
    settings = get_settings()
    local_url = f"http://{get_local_ip()}:8080"
    qr_url = settings["public_url"].strip() or local_url
    wa_num = "".join(ch for ch in settings.get("wa_number", "") if ch.isdigit())
    wa_url = f"https://wa.me/{wa_num}?text=Hi" if (settings.get("wa_enabled") == "1" and wa_num) else ""
    return templates.TemplateResponse(request, "poster.html", {
        "shop_name": settings["shop_name"],
        "qr_url": qr_url,
        "wa_url": wa_url,
        "wa_number": settings.get("wa_number", ""),
        "local_url": local_url,
        "rates": settings["rate_card_obj"]
    })
