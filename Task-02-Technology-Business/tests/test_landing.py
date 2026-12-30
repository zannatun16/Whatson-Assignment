import json
import re
import sqlite3
import threading

import pytest
from werkzeug.serving import make_server

from integrations.mock_crm import create_crm
from landing import create_app, content, leads

LEAD = {"name": "Test Person", "email": "test@company.example", "company": "Test Ltd", "phone": "020 7946 0000",
        "service": "AI chatbot", "message": "Hello", "source": "newsletter"}


@pytest.fixture
def make_app(tmp_path):
    def make(**config):
        return create_app({"TESTING": True, "SECRET_KEY": "k", "LEAD_WEBHOOK_SECRET": "shared",
                           "DATABASE": str(tmp_path / "leads.db"), "LEAD_WEBHOOK_TIMEOUT": 2, **config})
    return make


@pytest.fixture
def crm(tmp_path):
    """The mock CRM on a real local port."""
    server = make_server("127.0.0.1", 0, create_crm("shared", tmp_path / "crm.json"))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.port}/leads", tmp_path / "crm.json"
    server.shutdown()


def submit(app, data=LEAD):
    client = app.test_client()
    token = re.search(r'name="csrf" value="([^"]+)"', client.get("/").text).group(1)
    return client.post("/enquire", data={"csrf": token, **data})


def stored(app, columns="*"):
    with sqlite3.connect(app.config["DATABASE"]) as db:
        db.execute(leads.SCHEMA)
        return db.execute(f"SELECT {columns} FROM leads").fetchall()


# --- Lead capture ---

def test_lead_is_stored_and_reaches_the_crm(make_app, crm):
    url, file = crm
    app = make_app(LEAD_WEBHOOK_URL=url)
    assert submit(app).status_code == 302
    assert stored(app, "name, source, sync_status") == [("Test Person", "newsletter", "sent")]
    assert json.loads(file.read_text())[0]["email"] == LEAD["email"]


def test_lead_survives_a_crm_outage_and_is_sent_once_later(make_app, crm):
    url, file = crm
    app = make_app(LEAD_WEBHOOK_URL="http://127.0.0.1:9/leads")
    assert submit(app).status_code == 302                       # The visitor still sees success.
    assert stored(app, "sync_status") == [("waiting",)]
    app.config["LEAD_WEBHOOK_URL"] = url
    [row] = leads.waiting(app.config["DATABASE"])
    assert leads.deliver(app.config["DATABASE"], row, app.config)
    assert leads.deliver(app.config["DATABASE"], row, app.config)  # A repeat must not duplicate it.
    assert len(json.loads(file.read_text())) == 1
    assert stored(app, "sync_status") == [("sent",)]


def test_crm_rejects_a_wrong_signature(make_app, crm):
    url, file = crm
    app = make_app(LEAD_WEBHOOK_URL=url, LEAD_WEBHOOK_SECRET="wrong")
    submit(app)
    assert not file.exists()
    [(status, error)] = stored(app, "sync_status, sync_error")
    assert status == "waiting" and "401" in error


@pytest.mark.parametrize("field, value", [
    ("name", ""), ("email", "nope"), ("email", "a@b"), ("company", " "), ("phone", "call me"),
    ("phone", "-------"), ("service", "Other"), ("message", "x" * 2001),
])
def test_invalid_leads_are_refused_and_input_is_kept(make_app, field, value):
    app = make_app()
    response = submit(app, {**LEAD, field: value})
    assert response.status_code == 422
    assert f'id="{field}-error"' in response.text
    assert ("Test Person" if field != "name" else "Test Ltd") in response.text
    assert stored(app) == []


def test_bots_expired_forms_and_floods(make_app):
    app = make_app()
    assert submit(app, {**LEAD, "website": "x"}).status_code == 302
    assert app.test_client().post("/enquire", data=LEAD).status_code == 400
    assert stored(app) == []
    assert [submit(app).status_code for _ in range(6)] == [302] * 5 + [429]


def test_formulas_cannot_reach_a_spreadsheet():
    assert leads.spreadsheet_safe('=HYPERLINK("http://x")').startswith("'=")
    assert leads.spreadsheet_safe("Smith & Co") == "Smith & Co"


# --- SEO and AEO ---

def test_search_basics(make_app):
    html = make_app(SITE_URL="https://site.example/").test_client().get("/").text
    title = re.search(r"<title>(.*?)</title>", html).group(1)
    description = re.search(r'name="description" content="(.*?)"', html).group(1)
    assert 30 <= len(title) <= 65 and 110 <= len(description) <= 160
    assert html.count("<h1") == 1
    assert '<link rel="canonical" href="https://site.example/">' in html
    levels = [int(n) for n in re.findall(r"<h([1-6])", html)]
    assert all(after - before <= 1 for before, after in zip(levels, levels[1:]))


def test_structured_data_matches_the_visible_faq(make_app):
    html = make_app().test_client().get("/").text
    data = json.loads(re.search(r'ld\+json">(.*?)</script>', html, re.S).group(1))
    faq = next(item for item in data["@graph"] if item["@type"] == "FAQPage")
    assert len(faq["mainEntity"]) == len(content.FAQS)
    visible = html.replace("&#39;", "'")
    for item in faq["mainEntity"]:
        assert f"<h3>{item['name']}</h3>" in visible and f"<p>{item['acceptedAnswer']['text']}</p>" in visible


def test_robots_and_sitemap(make_app):
    client = make_app(SITE_URL="https://site.example").test_client()
    assert "Sitemap: https://site.example/sitemap.xml" in client.get("/robots.txt").text
    assert "<loc>https://site.example/</loc>" in client.get("/sitemap.xml").text


# --- Chatbot demo ---

@pytest.mark.parametrize("question, expected", [
    ("How much does it cost?", "The cost depends"),
    ("Is it GDPR compliant?", "It can be, if it is set up properly"),
    ("Does it work with HubSpot?", "Usually, yes"),
    ("Can I speak to a human?", "Yes. Our chatbots"),
    ("What's the capital of France?", "I can't answer that"),
    ("", "I can't answer that"),
])
def test_demo_answers(make_app, question, expected):
    answer = make_app().test_client().get("/api/demo-chat", query_string={"q": question}).json["answer"]
    assert answer.startswith(expected)
