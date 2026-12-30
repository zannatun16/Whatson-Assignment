"""Everything behind the login: dashboard, enquiry list, replies and settings."""
import re

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for

from .ai_service import LABELS, MAX_REPLY, TONES, AIError, generate_reply
from .db import get_db, get_settings, log_event, now, save_settings
from .security import login_required
from .validation import SERVICES, STATUSES, one_line

bp = Blueprint("admin", __name__, url_prefix="/admin")
PER_PAGE = 10
PLACEHOLDER = re.compile(r"\[[^\]\n]{2,60}\]")


@bp.app_context_processor
def shared_values():
    return {"STATUSES": STATUSES, "SERVICES": SERVICES, "TONES": TONES, "AI_LABELS": LABELS}


def count_by_status():
    rows = get_db().execute("SELECT status, COUNT(*) AS total FROM enquiries GROUP BY status")
    counts = dict.fromkeys(STATUSES, 0) | {row["status"]: row["total"] for row in rows}
    return {"Total": sum(counts.values()), **counts}


def get_enquiry(enquiry_id):
    row = get_db().execute("SELECT * FROM enquiries WHERE id = ?", (enquiry_id,)).fetchone()
    return row or abort(404)


def get_reply(enquiry_id):
    return get_db().execute("SELECT * FROM replies WHERE enquiry_id = ?", (enquiry_id,)).fetchone()


@bp.get("/")
@login_required
def dashboard():
    waiting = get_db().execute(
        "SELECT * FROM enquiries WHERE status = 'Pending' ORDER BY created_at LIMIT 5"
    ).fetchall()
    services = get_db().execute(
        "SELECT service, COUNT(*) AS total FROM enquiries GROUP BY service ORDER BY total DESC, service"
    ).fetchall()
    return render_template("dashboard.html", counts=count_by_status(), waiting=waiting, by_service=services)


@bp.get("/enquiries")
@login_required
def enquiries():
    query = one_line(request.args.get("q", ""), 100)
    status = request.args.get("status", "")
    service = request.args.get("service", "")
    page = max(request.args.get("page", 1, type=int), 1)

    where, params = [], []
    if query:
        escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        columns = ("name", "email", "company", "message", "reference")
        where.append("(" + " OR ".join(f"{c} LIKE ? ESCAPE '\\'" for c in columns) + ")")
        params += [f"%{escaped}%"] * len(columns)
    if status in STATUSES:
        where.append("status = ?")
        params.append(status)
    if service in SERVICES:
        where.append("service = ?")
        params.append(service)
    clause = " WHERE " + " AND ".join(where) if where else ""

    connection = get_db()
    total = connection.execute("SELECT COUNT(*) FROM enquiries" + clause, params).fetchone()[0]
    pages = max((total + PER_PAGE - 1) // PER_PAGE, 1)
    page = min(page, pages)
    rows = connection.execute(
        "SELECT * FROM enquiries" + clause + " ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?",
        [*params, PER_PAGE, (page - 1) * PER_PAGE],
    ).fetchall()
    return render_template(
        "enquiries.html", rows=rows, total=total, page=page, pages=pages, counts=count_by_status(),
        filters={"q": query, "status": status, "service": service}, filtered=bool(where),
    )


@bp.get("/enquiries/<int:enquiry_id>")
@login_required
def detail(enquiry_id):
    enquiry = get_enquiry(enquiry_id)
    events = get_db().execute(
        "SELECT * FROM events WHERE enquiry_id = ? ORDER BY id DESC", (enquiry_id,)
    ).fetchall()
    return render_template(
        "detail.html", enquiry=enquiry, reply=get_reply(enquiry_id), events=events,
        settings=get_settings(), provider=current_app.config["AI_PROVIDER"],
        offer_template=request.args.get("offer_template") == "1", max_reply=MAX_REPLY,
    )


@bp.post("/enquiries/<int:enquiry_id>/status")
@login_required
def update_status(enquiry_id):
    enquiry = get_enquiry(enquiry_id)
    status = request.form.get("status", "")
    if status not in STATUSES:
        flash("Choose Pending, In Progress or Completed.", "error")
    elif status != enquiry["status"]:
        get_db().execute("UPDATE enquiries SET status = ? WHERE id = ?", (status, enquiry_id))
        log_event(enquiry_id, f"Status changed from {enquiry['status']} to {status}")
        get_db().commit()
        flash(f"Status changed to {status}.", "ok")
    return redirect(url_for("admin.detail", enquiry_id=enquiry_id))


@bp.post("/enquiries/<int:enquiry_id>/generate")
@login_required
def generate(enquiry_id):
    enquiry = get_enquiry(enquiry_id)
    reply = get_reply(enquiry_id)
    here = url_for("admin.detail", enquiry_id=enquiry_id)

    # Never throw away someone's edits by accident.
    if reply and (reply["edited"] or reply["state"] == "approved") and not request.form.get("replace"):
        flash("Tick “Replace the current reply” first. The reply you have would be lost.", "error")
        return redirect(here + "#reply")

    provider = "mock" if request.form.get("use_template") else None
    try:
        body, source = generate_reply(
            enquiry, get_settings(), request.form.get("tone", ""), current_app.config, provider
        )
    except AIError as error:
        current_app.logger.warning("AI draft failed for enquiry %s: %s", enquiry_id, error)
        flash(f"No draft was created. {error}", "error")
        return redirect(url_for("admin.detail", enquiry_id=enquiry_id, offer_template=1) + "#reply")

    get_db().execute(
        "INSERT INTO replies (enquiry_id, body, state, source, edited, updated_at) "
        "VALUES (?, ?, 'draft', ?, 0, ?) ON CONFLICT (enquiry_id) DO UPDATE SET "
        "body = excluded.body, state = 'draft', source = excluded.source, edited = 0, updated_at = excluded.updated_at",
        (enquiry_id, body, source, now()),
    )
    log_event(enquiry_id, f"Draft generated by {LABELS[source]}")
    get_db().commit()
    flash("Draft ready. Review and edit it before you approve it.", "ok")
    return redirect(here + "#reply")


@bp.post("/enquiries/<int:enquiry_id>/reply")
@login_required
def save_reply(enquiry_id):
    get_enquiry(enquiry_id)
    reply = get_reply(enquiry_id) or abort(404)
    here = url_for("admin.detail", enquiry_id=enquiry_id) + "#reply"
    body = request.form.get("body", "").replace("\r\n", "\n").strip()
    if not body or len(body) > MAX_REPLY:
        flash(f"The reply must be between 1 and {MAX_REPLY:,} characters. Your last saved version is below.", "error")
        return redirect(here)

    approve = request.form.get("action") == "approve"
    missing = PLACEHOLDER.search(body)
    if approve and missing:
        approve = False
        flash(f"Saved as a draft. Fill in {missing.group()} before you approve it.", "error")
    else:
        flash("Reply approved. Copy it or open it in your email app." if approve else "Draft saved.", "ok")

    changed = body != reply["body"]
    get_db().execute(
        "UPDATE replies SET body = ?, state = ?, edited = ?, updated_at = ? WHERE enquiry_id = ?",
        (body, "approved" if approve else "draft", int(changed or reply["edited"]), now(), enquiry_id),
    )
    if changed:
        log_event(enquiry_id, "Reply edited")
    if approve:
        log_event(enquiry_id, "Reply approved")
    get_db().commit()
    return redirect(here)


@bp.post("/enquiries/<int:enquiry_id>/delete")
@login_required
def delete(enquiry_id):
    enquiry = get_enquiry(enquiry_id)
    if not request.form.get("confirm"):
        flash("Tick the box to confirm that you want to delete this enquiry.", "error")
        return redirect(url_for("admin.detail", enquiry_id=enquiry_id))
    get_db().execute("DELETE FROM enquiries WHERE id = ?", (enquiry_id,))
    get_db().commit()
    flash(f"Enquiry {enquiry['reference']} and its reply were deleted.", "ok")
    return redirect(url_for("admin.enquiries"))


@bp.get("/replies")
@login_required
def replies():
    rows = get_db().execute(
        "SELECT r.*, e.name, e.company, e.reference FROM replies r "
        "JOIN enquiries e ON e.id = r.enquiry_id ORDER BY r.state = 'approved', r.updated_at DESC"
    ).fetchall()
    return render_template("replies.html", rows=rows)


@bp.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    if request.method == "POST":
        values = {
            "business_name": one_line(request.form.get("business_name", ""), 80)[:80],
            "sign_off": one_line(request.form.get("sign_off", ""), 80)[:80],
            "tone": request.form.get("tone", ""),
        }
        if not values["business_name"] or not values["sign_off"] or values["tone"] not in TONES:
            flash("Fill in the business name and sign-off, and choose a tone.", "error")
        else:
            save_settings(values)
            flash("Settings saved.", "ok")
        return redirect(url_for("admin.settings"))
    config = current_app.config
    return render_template(
        "settings.html", settings=get_settings(), provider=config["AI_PROVIDER"],
        model=config["AI_MODEL"], has_key=bool(config["AI_API_KEY"]),
    )
