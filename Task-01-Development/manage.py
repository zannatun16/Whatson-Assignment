"""Set-up and maintenance commands.

    python manage.py init      create .env, choose the admin password, create the database
    python manage.py seed      add 12 synthetic enquiries
    python manage.py run       start the development server
"""
import getpass
import secrets
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from werkzeug.security import generate_password_hash

ROOT = Path(__file__).resolve().parent
ENV = ROOT / ".env"

# Invented people and companies. The .example domain is reserved and can never receive mail.
SAMPLES = [
    ("John Smith", "Harbour Lane Bakery", "Website", "Pending", 2, "We need a new website for our bakery with online cake orders. How much would something like this cost, and could it be ready by March?"),
    ("Sarah Jones", "Jones & Co Lettings", "AI chatbot", "Completed", 150, "Tenants keep asking the same questions about repairs and deposits. Could a chatbot on our site handle these out of hours?"),
    ("David Brown", "Brown Electrical", "CRM integration", "Pending", 7, "Leads from our website arrive by email and get lost. We'd like them to go into HubSpot automatically."),
    ("Priya Shah", "Meadow Dental", "AI voice agent", "In Progress", 29, "Our reception misses calls at lunchtime. Can a voice agent book check-ups? We also need to be sure it meets GDPR rules."),
    ("Tom Evans", "Evans Garden Design", "Social media automation", "Pending", 20, "I want to post before and after photos every week but never have the time. What would you suggest?"),
    ("Aisha Khan", "Khan Accountancy", "Workflow automation", "In Progress", 52, "We chase clients for documents by hand every January. Can that be automated? Please send a quote."),
    ("Mark Wilson", "Wilson Motors", "AI chatbot", "Completed", 210, "Could a chatbot give MOT booking times from our diary?"),
    ("Emily Clarke", "Clarke Interiors", "Website", "Completed", 260, "Our website is slow on phones and we want it redesigned before the summer launch."),
    ("Owen Hughes", "Hughes Holiday Lets", "Workflow automation", "Pending", 44, "Every booking means five separate emails to cleaners and guests. I'd like that to happen without me."),
    ("Grace Taylor", "Taylor Physio", "AI voice agent", "Completed", 330, "How long does it take to set up a voice agent that can answer questions about opening hours and prices?"),
    ("Ben Foster", "Foster Joinery", "Something else", "Pending", 70, "The contact form on our site has stopped working and we think we have lost enquiries. Can you help?"),
    ("Hannah Reid", "Reid Events", "CRM integration", "In Progress", 96, "We use spreadsheets for everything. What is the first step towards a proper CRM?"),
]


def init():
    if ENV.exists():
        print("Already set up: .env exists. Delete it first if you want to start again.")
    else:
        password = getpass.getpass("Choose an admin password (12 characters or more): ")
        if len(password) < 12:
            sys.exit("That password is too short. Nothing was created.")
        lines = (ROOT / ".env.example").read_text(encoding="utf-8")
        lines = lines.replace("SECRET_KEY='generate-with-manage.py-init'", f"SECRET_KEY='{secrets.token_hex(32)}'")
        lines = lines.replace("ADMIN_PASSWORD_HASH='generate-with-manage.py-init'",
                              f"ADMIN_PASSWORD_HASH='{generate_password_hash(password)}'")
        ENV.write_text(lines, encoding="utf-8")
        print("Created .env. The admin username is: admin")
    app()
    print("Database ready. Next: python manage.py seed")


def seed():
    from enquiries.db import get_db, log_event
    from enquiries.public import new_reference
    with app().app_context():
        connection = get_db()
        if connection.execute("SELECT COUNT(*) FROM enquiries").fetchone()[0]:
            sys.exit("The database already has enquiries, so nothing was added.")
        for name, company, service, status, hours, message in SAMPLES:
            created = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat(timespec="seconds")
            domain = "".join(c for c in company.lower() if c.isalnum()) + ".example"
            cursor = connection.execute(
                "INSERT INTO enquiries (reference, name, email, company, service, message, status, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (new_reference(), name, f"{name.split()[0].lower()}@{domain}", company, service, message, status, created),
            )
            log_event(cursor.lastrowid, "Synthetic enquiry added")
        connection.commit()
    print(f"Added {len(SAMPLES)} synthetic enquiries.")


def run():
    print("Enquiry form: http://127.0.0.1:8000/\nAdmin login:  http://127.0.0.1:8000/admin/login")
    app().run(host="127.0.0.1", port=8000)


def app():
    from enquiries import create_app
    try:
        return create_app()
    except RuntimeError as error:
        sys.exit(str(error))


if __name__ == "__main__":
    commands = {"init": init, "seed": seed, "run": run}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        sys.exit(__doc__)
    commands[sys.argv[1]]()
