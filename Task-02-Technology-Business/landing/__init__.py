"""Landing page for AI automation services, with lead capture."""
import hmac
import json
import os
import secrets
import time
from collections import defaultdict, deque
from pathlib import Path

from dotenv import dotenv_values
from flask import Flask, Response, jsonify, redirect, render_template, request, session, url_for

from . import content, leads

ROOT = Path(__file__).resolve().parent.parent
DEFAULTS = {
    "SECRET_KEY": "", "SESSION_COOKIE_SECURE": "0", "SITE_URL": "http://127.0.0.1:8001",
    "LEAD_WEBHOOK_URL": "", "LEAD_WEBHOOK_SECRET": "", "LEAD_WEBHOOK_SECRET_IN_BODY": "0",
}


def create_app(overrides=None):
    app = Flask(__name__, instance_path=str(ROOT / "instance"))
    settings = dict(DEFAULTS)
    if overrides is None:
        settings.update({k: v for k, v in dotenv_values(ROOT / ".env").items() if k in DEFAULTS})
        settings.update({k: os.environ[k] for k in DEFAULTS if k in os.environ})
    app.config.update(settings)
    app.config.update(
        DATABASE=str(ROOT / "instance" / "leads.db"), MAX_CONTENT_LENGTH=32 * 1024, LEAD_WEBHOOK_TIMEOUT=4,
        SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=settings["SESSION_COOKIE_SECURE"] == "1",
    )
    app.config.update(overrides or {})
    if not app.config["SECRET_KEY"]:
        raise RuntimeError("The site is not set up yet. Run: python manage.py init")
    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)
    app.config["SITE_URL"] = app.config["SITE_URL"].rstrip("/")

    recent = defaultdict(deque)  # Submissions per visitor. In memory, so it resets on restart.

    def too_many():
        times, now = recent[request.remote_addr], time.time()
        while times and times[0] < now - 600:
            times.popleft()
        if len(times) >= 5:
            return True
        times.append(now)
        return False

    def csrf_token():
        return session.setdefault("csrf", secrets.token_urlsafe(32))

    def page(status=200, values=None, errors=None, problem=None):
        values = values or {"source": request.args.get("utm_source", "")[:60]}
        return render_template(
            "index.html", c=content, values=values, errors=errors or {}, problem=problem,
            structured_data=structured_data(app.config["SITE_URL"]),
        ), status

    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.get("/")
    def home():
        return page()

    @app.post("/enquire")
    def enquire():
        token = session.get("csrf", "")
        if not token or not hmac.compare_digest(token.encode(), request.form.get("csrf", "").encode()):
            return page(400, dict(request.form), problem="The form had expired, so nothing was sent. Send it again now.")
        if request.form.get("website"):  # Hidden field, filled in only by bots.
            return redirect(url_for("thanks"))
        lead, errors = leads.validate(request.form)
        if errors:
            return page(422, lead, errors)
        if too_many():
            return page(429, lead, problem="You've sent several enquiries already. Wait ten minutes, then try again.")
        lead = leads.save(app.config["DATABASE"], lead)
        if not leads.deliver(app.config["DATABASE"], lead, app.config):
            app.logger.warning("Lead %s is saved but not yet in the CRM", lead["id"])
        return redirect(url_for("thanks"))

    @app.get("/thanks")
    def thanks():
        return render_template("message.html", title="Enquiry sent",
                               text="We'll reply to the email address you gave, with a few questions or a suggested time to talk.")

    @app.get("/privacy")
    def privacy():
        return render_template("privacy.html")

    @app.get("/api/demo-chat")
    def demo_chat():
        return jsonify(answer=content.demo_answer(request.args.get("q", "")[:300]))

    @app.get("/robots.txt")
    def robots():
        return Response(f"User-agent: *\nDisallow: /thanks\nDisallow: /api/\n\nSitemap: {app.config['SITE_URL']}/sitemap.xml\n", mimetype="text/plain")

    @app.get("/sitemap.xml")
    def sitemap():
        urls = "".join(f"<url><loc>{app.config['SITE_URL']}{path}</loc></url>" for path in ("/", "/privacy"))
        return Response(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>', mimetype="application/xml")

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("message.html", title="Page not found", text="The link may be old or mistyped."), 404

    @app.errorhandler(500)
    def broken(_error):
        return render_template("message.html", title="Something broke on our side", text="Your enquiry may not have been saved. Go back and try again in a minute."), 500

    @app.after_request
    def headers(response):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    return app


def structured_data(site):
    organisation = {"@type": "Organization", "@id": f"{site}/#organisation", "name": "WhatsOn", "url": f"{site}/"}
    offers = [
        ("AI customer support chatbots", "Chatbots that answer customer questions from approved content and hand over to a person."),
        ("AI voice agents", "Voice agents that answer calls, take details and book appointments."),
        ("AI social media automation", "Drafting and scheduling of social media posts, with human approval."),
        ("Business workflow automation", "Connected forms, inboxes, calendars and CRMs that remove manual data entry."),
    ]
    graph = [organisation] + [
        {"@type": "Service", "name": name, "description": text, "areaServed": {"@type": "Country", "name": "United Kingdom"},
         "provider": {"@id": organisation["@id"]}} for name, text in offers
    ] + [{
        "@type": "FAQPage", "@id": f"{site}/#faq",
        "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a, _ in content.FAQS],
    }]
    # "<" is escaped so that no text can ever close the script element early.
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("<", "\\u003c")
