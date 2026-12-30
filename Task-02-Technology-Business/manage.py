"""Set-up and lead commands.

    python manage.py init     create .env and the lead database
    python manage.py run      start the landing page
    python manage.py leads    list stored leads and whether each reached the CRM
    python manage.py sync     send any leads that are still waiting
    python manage.py export   write all leads to leads.csv
"""
import csv
import secrets
import sys
from pathlib import Path

from landing import create_app, leads

ROOT = Path(__file__).resolve().parent


def app():
    try:
        return create_app()
    except RuntimeError as error:
        sys.exit(str(error))


def init():
    target = ROOT / ".env"
    if target.exists():
        print("Already set up: .env exists.")
        return
    text = (ROOT / ".env.example").read_text(encoding="utf-8")
    for key in ("SECRET_KEY", "LEAD_WEBHOOK_SECRET"):
        text = text.replace(f"\n{key}='generate-with-manage.py-init'", f"\n{key}='{secrets.token_hex(32)}'")
    target.write_text(text, encoding="utf-8")
    print("Created .env. Next: python integrations/mock_crm.py, then python manage.py run in a second terminal")


def run():
    print("Landing page: http://127.0.0.1:8001/")
    app().run(host="127.0.0.1", port=8001)


def show():
    rows = leads.everything(app().config["DATABASE"])
    for row in rows:
        print(f"{row['created_at'][:16]}  {row['sync_status']:<8} {row['name']}, {row['company']} ({row['service']}, from {row['source']}) {row['sync_error']}")
    print(f"{len(rows)} leads")


def sync():
    config = app().config
    rows = leads.waiting(config["DATABASE"])
    sent = sum(leads.deliver(config["DATABASE"], row, config) for row in rows)
    print(f"Sent {sent} of {len(rows)} waiting leads.")


def export():
    rows = leads.everything(app().config["DATABASE"])
    with open(ROOT / "leads.csv", "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(leads.FIELDS)
        writer.writerows([leads.spreadsheet_safe(row[field]) for field in leads.FIELDS] for row in rows)
    print(f"Wrote {len(rows)} leads to leads.csv. It contains personal data, so keep it out of Git.")


if __name__ == "__main__":
    commands = {"init": init, "run": run, "leads": show, "sync": sync, "export": export}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        sys.exit(__doc__)
    commands[sys.argv[1]]()
