import os
import json
import sqlite3

BASE_DIR = os.environ.get("PRINTDROP_BASE_DIR", os.getcwd())
DATA_DIR = os.path.join(BASE_DIR, "data")
UPLOAD_DIR = os.path.join(DATA_DIR, "uploads")
PROCESSED_DIR = os.path.join(DATA_DIR, "processed")
DB_PATH = os.path.join(DATA_DIR, "printdrop.db")

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(PROCESSED_DIR, exist_ok=True)

DEFAULT_RATE_CARD = {
    "bw_single": 2.0,
    "bw_duplex": 3.0,
    "color_single": 10.0,
    "color_duplex": 18.0,
    "a3_multiplier": 2.0,
    "id_card_merge": 10.0,
    "spiral_binding": 30.0,
    "lamination": 20.0
}

def get_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.executescript("""
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS jobs (
        job_id TEXT PRIMARY KEY,
        status TEXT NOT NULL DEFAULT 'UNPAID',
        payment_method TEXT DEFAULT 'UPI',
        total_amount REAL NOT NULL DEFAULT 0,
        items_json TEXT NOT NULL,
        wa_chat_id TEXT DEFAULT '',
        created_at TEXT NOT NULL,
        printed_at TEXT,
        files_deleted INTEGER NOT NULL DEFAULT 0
    );
    """)
    cols = [r["name"] for r in cur.execute("PRAGMA table_info(jobs)").fetchall()]
    if "wa_chat_id" not in cols:
        cur.execute("ALTER TABLE jobs ADD COLUMN wa_chat_id TEXT DEFAULT ''")

    defaults = {
        "setup_complete": "0",
        "shop_name": "My Xerox & Print Shop",
        "upi_id": "",
        "admin_pin": "1234",
        "shop_open": "1",
        "allow_cash": "1",
        "cf_tunnel_token": "",
        "public_url": "",
        "printer_bw": "",
        "printer_color": "",
        "printer_a3": "",
        "wa_enabled": "0",
        "wa_number": "",
        "wa_cloud_token": "",
        "wa_phone_id": "",
        "wa_verify_token": "printdrop_verify",
        "rate_card": json.dumps(DEFAULT_RATE_CARD),
        "job_counter": "100"
    }
    for k, v in defaults.items():
        cur.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (k, v))
    conn.commit()
    conn.close()

def get_settings() -> dict:
    conn = get_db()
    rows = conn.execute("SELECT key, value FROM settings").fetchall()
    conn.close()
    res = {r["key"]: r["value"] for r in rows}
    res["rate_card_obj"] = json.loads(res.get("rate_card", json.dumps(DEFAULT_RATE_CARD)))
    return res

def update_settings(updates: dict):
    conn = get_db()
    for k, v in updates.items():
        if isinstance(v, (dict, list)):
            v = json.dumps(v)
        conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (k, str(v)))
    conn.commit()
    conn.close()

def next_job_id() -> str:
    conn = get_db()
    row = conn.execute("SELECT value FROM settings WHERE key='job_counter'").fetchone()
    num = int(row["value"]) + 1 if row else 101
    conn.execute("UPDATE settings SET value=? WHERE key='job_counter'", (str(num),))
    conn.commit()
    conn.close()
    return f"XRX-{num}"
