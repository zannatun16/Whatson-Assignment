"""Server-side validation. The browser checks are only a convenience."""
import re

SERVICES = [
    "Website",
    "AI chatbot",
    "AI voice agent",
    "Social media automation",
    "Workflow automation",
    "CRM integration",
    "Something else",
]
STATUSES = ["Pending", "In Progress", "Completed"]

EMAIL = re.compile(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63}")


def one_line(value, limit):
    """Collapse whitespace (including line breaks) and cap the stored length."""
    return " ".join(value.split())[: limit + 1]


def validate_enquiry(form):
    """Return (clean_values, errors). `errors` maps a field name to its message."""
    values = {
        "name": one_line(form.get("name", ""), 80),
        "email": one_line(form.get("email", ""), 254),
        "company": one_line(form.get("company", ""), 120),
        "service": form.get("service", ""),
        "message": form.get("message", "").replace("\r\n", "\n").strip(),
    }
    errors = {}
    if len(values["name"]) < 2:
        errors["name"] = "Enter your full name."
    elif len(values["name"]) > 80:
        errors["name"] = "Keep your name to 80 characters or fewer."

    if not values["email"]:
        errors["email"] = "Enter an email address so we can reply."
    elif len(values["email"]) > 254 or not EMAIL.fullmatch(values["email"]):
        errors["email"] = "Enter an email address in the format name@company.co.uk."

    if not values["company"]:
        errors["company"] = "Enter your company name."
    elif len(values["company"]) > 120:
        errors["company"] = "Keep the company name to 120 characters or fewer."

    if values["service"] not in SERVICES:
        errors["service"] = "Choose the service you need."

    if len(values["message"]) < 10:
        errors["message"] = "Tell us a little more: at least 10 characters."
    elif len(values["message"]) > 3000:
        errors["message"] = "Keep your message to 3,000 characters or fewer."
    return values, errors
