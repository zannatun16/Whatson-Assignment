"""The customer-facing enquiry form."""
import secrets

from flask import Blueprint, abort, redirect, render_template, request, session, url_for

from .db import get_db, log_event, now
from .security import is_limited, record_attempt
from .validation import SERVICES, validate_enquiry

bp = Blueprint("public", __name__)
REFERENCE_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"  # No 0/O or 1/I/L to misread.


def new_reference():
    return "WO-" + "".join(secrets.choice(REFERENCE_ALPHABET) for _ in range(6))


def save_enquiry(values):
    connection = get_db()
    reference = new_reference()
    cursor = connection.execute(
        "INSERT INTO enquiries (reference, name, email, company, service, message, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (reference, values["name"], values["email"], values["company"],
         values["service"], values["message"], now()),
    )
    log_event(cursor.lastrowid, "Enquiry received")
    connection.commit()
    return reference


@bp.route("/", methods=["GET", "POST"])
def enquiry_form():
    if request.method == "GET":
        return render_template("form.html", services=SERVICES, values={}, errors={})

    # People can't see this field, so anything in it came from a bot. Pretend it worked.
    if request.form.get("website"):
        session["reference"] = new_reference()
        return redirect(url_for("public.thanks"))

    values, errors = validate_enquiry(request.form)
    if errors:
        return render_template("form.html", services=SERVICES, values=values, errors=errors), 422
    if is_limited("enquiry", limit=5, window_seconds=600):
        abort(429)
    record_attempt("enquiry")
    session["reference"] = save_enquiry(values)
    return redirect(url_for("public.thanks"))


@bp.get("/thanks")
def thanks():
    if "reference" not in session:
        return redirect(url_for("public.enquiry_form"))
    return render_template("thanks.html", reference=session["reference"])
