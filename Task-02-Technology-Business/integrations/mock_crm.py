"""MOCK CRM, for demonstration only.

Stands in for HubSpot, Zoho, Zapier or n8n. It receives leads at POST /leads, checks the
signature, ignores duplicates and lists what it holds at http://127.0.0.1:8002/
"""
import hashlib
import hmac
import json
import sys
from pathlib import Path

from dotenv import dotenv_values
from flask import Flask, jsonify, render_template_string, request

ROOT = Path(__file__).resolve().parent.parent

PAGE = """<!doctype html><html lang="en-GB"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Mock CRM</title><link rel="stylesheet" href="/style.css">
<h1>Mock CRM</h1><p>A stand-in for a real CRM. It shows leads received by webhook.</p>
{% if leads %}<table><tr><th>Name<th>Company<th>Email<th>Service<th>Source<th>Marketing emails<th>Received</tr>
{% for l in leads %}<tr><td>{{ l.name }}<td>{{ l.company }}<td>{{ l.email }}<td>{{ l.service }}<td>{{ l.source }}<td>{{ "Yes" if l.marketing else "No" }}<td>{{ l.created_at[:16]|replace("T", " ") }} UTC</tr>{% endfor %}</table>
{% else %}<p>No leads yet. Send the form on the landing page.</p>{% endif %}"""
STYLE = "body{font:16px/1.5 Arial,sans-serif;margin:2rem;color:#1a1a1a}table{border-collapse:collapse}th,td{padding:.6rem .9rem;border-bottom:1px solid #d6d6d6;text-align:left}th{background:#f4f4f4}"


def create_crm(secret, store):
    app = Flask(__name__)
    store = Path(store)

    def load():
        return json.loads(store.read_text(encoding="utf-8")) if store.exists() else []

    @app.post("/leads")
    def receive():
        expected = hmac.new(secret.encode(), request.get_data(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected.encode(), request.headers.get("X-Signature-SHA256", "").encode()):
            return jsonify(ok=False, error="Bad signature"), 401
        lead, held = request.get_json(), load()
        if all(existing["id"] != lead["id"] for existing in held):  # A retry must not create a duplicate.
            store.write_text(json.dumps([lead, *held], ensure_ascii=False, indent=2), encoding="utf-8")
        return jsonify(ok=True)

    @app.get("/")
    def show():
        return render_template_string(PAGE, leads=load())

    @app.get("/style.css")
    def style():
        return STYLE, {"Content-Type": "text/css"}

    return app


if __name__ == "__main__":
    shared_secret = dotenv_values(ROOT / ".env").get("LEAD_WEBHOOK_SECRET")
    if not shared_secret:
        sys.exit("Run this first: python manage.py init")
    print("Mock CRM: http://127.0.0.1:8002/")
    create_crm(shared_secret, ROOT / "integrations" / "crm_leads.json").run(host="127.0.0.1", port=8002)
