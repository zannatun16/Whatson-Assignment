"""Validate a lead, store it in SQLite, then pass it to a CRM or Google Sheet by webhook.

The lead is always saved first. If the CRM is down, the visitor still sees success and
`python manage.py sync` sends the lead later.
"""
import hashlib
import hmac
import json
import re
import sqlite3
import urllib.request
import uuid
from contextlib import closing
from datetime import datetime, timezone

from .content import SERVICES

SCHEMA = """
CREATE TABLE IF NOT EXISTS leads (
    id          TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    email       TEXT NOT NULL,
    company     TEXT NOT NULL,
    phone       TEXT NOT NULL,
    service     TEXT NOT NULL,
    message     TEXT NOT NULL,
    marketing   INTEGER NOT NULL,
    source      TEXT NOT NULL,
    created_at  TEXT NOT NULL,
    sync_status TEXT NOT NULL DEFAULT 'waiting' CHECK (sync_status IN ('waiting', 'sent')),
    sync_error  TEXT NOT NULL DEFAULT ''
)"""
EMAIL = re.compile(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63}")
FIELDS = ("id", "name", "email", "company", "phone", "service", "message", "marketing", "source", "created_at")


def connect(path):
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute(SCHEMA)
    return closing(connection)


def validate(form):
    def line(name):
        return " ".join(form.get(name, "").split())

    lead = {
        "name": line("name"), "email": line("email"), "company": line("company"), "phone": line("phone"),
        "service": form.get("service", ""), "message": form.get("message", "").replace("\r\n", "\n").strip(),
        "marketing": 1 if form.get("marketing") else 0, "source": line("source")[:60] or "direct",
    }
    errors = {}
    if not 2 <= len(lead["name"]) <= 80:
        errors["name"] = "Enter your name, using 2 to 80 characters."
    if len(lead["email"]) > 254 or not EMAIL.fullmatch(lead["email"]):
        errors["email"] = "Enter an email address in the format name@company.co.uk."
    if not 1 <= len(lead["company"]) <= 120:
        errors["company"] = "Enter your company name, using up to 120 characters."
    if lead["phone"] and not (re.fullmatch(r"[0-9+() -]{7,24}", lead["phone"]) and 7 <= len(re.sub(r"\D", "", lead["phone"])) <= 15):
        errors["phone"] = "Enter a phone number with 7 to 15 digits, or leave it empty."
    if lead["service"] not in SERVICES:
        errors["service"] = "Choose a service, or “Not sure yet”."
    if len(lead["message"]) > 2000:
        errors["message"] = "Keep your message to 2,000 characters or fewer."
    return lead, errors


def save(path, lead):
    lead = {**lead, "id": str(uuid.uuid4()), "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    with connect(path) as db:
        db.execute(
            f"INSERT INTO leads ({', '.join(FIELDS)}) VALUES ({', '.join('?' * len(FIELDS))})",
            [lead[field] for field in FIELDS],
        )
        db.commit()
    return lead


def spreadsheet_safe(value):
    """Stop text such as =HYPERLINK(...) being run as a formula in Sheets or Excel."""
    return "'" + value if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")) else value


def send(lead, config):
    """POST one lead to the webhook. Raises OSError or ValueError when it isn't accepted."""
    payload = {field: lead[field] for field in FIELDS}
    if config["LEAD_WEBHOOK_SECRET_IN_BODY"] == "1":
        payload = {key: spreadsheet_safe(value) for key, value in payload.items()}
        payload["secret"] = config["LEAD_WEBHOOK_SECRET"]
    body = json.dumps(payload, ensure_ascii=False).encode()
    signature = hmac.new(config["LEAD_WEBHOOK_SECRET"].encode(), body, hashlib.sha256).hexdigest()
    request = urllib.request.Request(
        config["LEAD_WEBHOOK_URL"], data=body, method="POST",
        headers={"Content-Type": "application/json", "X-Signature-SHA256": signature},
    )
    with urllib.request.urlopen(request, timeout=config["LEAD_WEBHOOK_TIMEOUT"]) as response:
        # Apps Script answers 200 even when a script refuses the lead, so check the body as well.
        if json.load(response).get("ok") is not True:
            raise ValueError("The receiver did not accept the lead")


def deliver(path, lead, config):
    """Try to send a lead and record the outcome. Never raises."""
    if not config["LEAD_WEBHOOK_URL"]:
        return False
    try:
        send(lead, config)
        status, error = "sent", ""
    except (OSError, ValueError, AttributeError) as problem:
        status, error = "waiting", str(problem)[:200]
    with connect(path) as db:
        db.execute("UPDATE leads SET sync_status = ?, sync_error = ? WHERE id = ?", (status, error, lead["id"]))
        db.commit()
    return status == "sent"


def waiting(path):
    with connect(path) as db:
        return db.execute("SELECT * FROM leads WHERE sync_status = 'waiting' ORDER BY created_at").fetchall()


def everything(path):
    with connect(path) as db:
        return db.execute("SELECT * FROM leads ORDER BY created_at DESC").fetchall()
