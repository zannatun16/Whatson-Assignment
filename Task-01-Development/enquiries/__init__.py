"""Application factory for the enquiry management system."""
import os
from pathlib import Path

from dotenv import dotenv_values
from flask import Flask, render_template

from . import admin, auth, db, public, security, timefmt

ROOT = Path(__file__).resolve().parent.parent

DEFAULTS = {
    "SECRET_KEY": "",
    "ADMIN_USERNAME": "admin",
    "ADMIN_PASSWORD_HASH": "",
    "SESSION_COOKIE_SECURE": "0",
    "AI_PROVIDER": "mock",
    "AI_API_KEY": "",
    "AI_MODEL": "",
    "AI_BASE_URL": "https://api.openai.com/v1",
}


def create_app(overrides=None):
    app = Flask(__name__, instance_path=str(ROOT / "instance"))

    # Lowest to highest priority: defaults, .env file, real environment, test overrides.
    settings = dict(DEFAULTS)
    if overrides is None:
        settings.update({k: v for k, v in dotenv_values(ROOT / ".env").items() if k in DEFAULTS})
        settings.update({k: os.environ[k] for k in DEFAULTS if k in os.environ})
    app.config.update(settings)
    app.config.update(
        DATABASE=str(ROOT / "instance" / "enquiries.db"),
        MAX_CONTENT_LENGTH=64 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=settings["SESSION_COOKIE_SECURE"] == "1",
        PERMANENT_SESSION_LIFETIME=60 * 60 * 8,
        AI_TIMEOUT=30,
    )
    app.config.update(overrides or {})

    if not app.config["SECRET_KEY"] or not app.config["ADMIN_PASSWORD_HASH"]:
        raise RuntimeError("The app is not set up yet. Run: python manage.py init")

    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)
    db.init_app(app)
    security.init_app(app)
    timefmt.init_app(app)
    app.register_blueprint(public.bp)
    app.register_blueprint(auth.bp)
    app.register_blueprint(admin.bp)
    register_error_pages(app)
    return app


def register_error_pages(app):
    messages = {
        400: ("This form has expired", "Go back, reload the page and send it again."),
        404: ("Page not found", "The link may be old, or the enquiry may have been deleted."),
        405: ("That action isn't available here", "Go back and use the buttons on the page."),
        413: ("That message is too large", "Shorten it and send it again."),
        429: ("Too many attempts", "Wait a few minutes, then try again."),
        500: ("Something broke on our side", "The error has been logged. Try again in a minute."),
    }
    for code, (title, advice) in messages.items():
        def handler(_error, code=code, title=title, advice=advice):
            return render_template("error.html", title=title, advice=advice), code
        app.register_error_handler(code, handler)
