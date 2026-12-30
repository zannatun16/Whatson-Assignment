from flask import Blueprint, abort, current_app, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from .security import clear_attempts, is_limited, record_attempt

bp = Blueprint("auth", __name__, url_prefix="/admin")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("admin"):
        return redirect(url_for("admin.dashboard"))
    if request.method == "GET":
        return render_template("login.html", error=None)
    if is_limited("login", limit=5, window_seconds=900):
        abort(429)

    # Check both every time, so the response doesn't reveal which one was wrong.
    name_ok = request.form.get("username", "") == current_app.config["ADMIN_USERNAME"]
    password_ok = check_password_hash(
        current_app.config["ADMIN_PASSWORD_HASH"], request.form.get("password", "")
    )
    if not (name_ok and password_ok):
        record_attempt("login")
        return render_template("login.html", error="That username and password don't match."), 401

    clear_attempts("login")
    session.clear()  # Start a fresh session, so an old one can't be reused.
    session["admin"] = True
    session.permanent = True
    return redirect(url_for("admin.dashboard"))


@bp.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
