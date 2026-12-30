"""SQLite access. Every query in the app uses ? placeholders, never string building."""
import sqlite3
from datetime import datetime, timezone

from flask import current_app, g


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def init_app(app):
    @app.teardown_appcontext
    def close_db(_error):
        connection = g.pop("db", None)
        if connection is not None:
            connection.close()

    with app.app_context():
        with app.open_resource("schema.sql", "r") as schema:
            get_db().executescript(schema.read())


def log_event(enquiry_id, detail):
    get_db().execute(
        "INSERT INTO events (enquiry_id, detail, created_at) VALUES (?, ?, ?)",
        (enquiry_id, detail, now()),
    )


DEFAULT_SETTINGS = {"business_name": "WhatsOn", "sign_off": "The WhatsOn team", "tone": "friendly"}


def get_settings():
    rows = get_db().execute("SELECT key, value FROM settings").fetchall()
    return {**DEFAULT_SETTINGS, **{row["key"]: row["value"] for row in rows}}


def save_settings(values):
    get_db().executemany(
        "INSERT INTO settings (key, value) VALUES (?, ?) "
        "ON CONFLICT (key) DO UPDATE SET value = excluded.value",
        values.items(),
    )
    get_db().commit()
