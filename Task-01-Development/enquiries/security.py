"""CSRF tokens, login check, rate limiting and response headers."""
import hashlib
import hmac
import secrets
import time
from functools import wraps

from flask import abort, current_app, redirect, request, session, url_for

from .db import get_db


def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


def init_app(app):
    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def check_csrf():
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return
        sent = request.form.get("csrf", "")
        if not hmac.compare_digest(sent.encode(), session.get("csrf", "").encode()) or not sent:
            abort(400)

    @app.after_request
    def add_headers(response):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; object-src 'none'; base-uri 'none'; "
            "form-action 'self'; frame-ancestors 'none'"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        if request.endpoint != "static":
            response.headers["Cache-Control"] = "no-store"
        return response


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped


def _bucket(action):
    key = current_app.config["SECRET_KEY"].encode()
    address = (request.remote_addr or "unknown").encode()
    return action + ":" + hmac.new(key, address, hashlib.sha256).hexdigest()[:24]


def is_limited(action, limit, window_seconds):
    """True when this visitor has already used up `limit` attempts in the window."""
    since = time.time() - window_seconds
    count = get_db().execute(
        "SELECT COUNT(*) FROM attempts WHERE bucket = ? AND at > ?", (_bucket(action), since)
    ).fetchone()[0]
    return count >= limit


def record_attempt(action):
    connection = get_db()
    connection.execute("DELETE FROM attempts WHERE at < ?", (time.time() - 86400,))
    connection.execute("INSERT INTO attempts (bucket, at) VALUES (?, ?)", (_bucket(action), time.time()))
    connection.commit()


def clear_attempts(action):
    get_db().execute("DELETE FROM attempts WHERE bucket = ?", (_bucket(action),))
    get_db().commit()
