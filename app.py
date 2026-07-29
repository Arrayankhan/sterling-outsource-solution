"""
Sterling Outsource Solution (SOS) — Complete Python Flask Website
=================================================================
Backed by MongoDB for appointments and customer (contact-form) storage.

Setup:
    pip install -r requirements.txt
    Copy .env.example to .env and fill in real values.
    python app.py

Visit: http://localhost:5000
Admin panel: http://localhost:5000/admin
"""

import os
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_cors import CORS
from dotenv import load_dotenv

load_dotenv()  # reads .env locally; on Vercel, env vars come from the dashboard instead
from flask import send_from_directory

@app.route("/sitemap.xml")
def sitemap():
    return send_from_directory(".", "sitemap.xml", mimetype="application/xml")
import db

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-fallback-change-me")
CORS(app)

@app.context_processor
def inject_globals():
    return {
        "current_year": datetime.utcnow().year,
        "today": datetime.utcnow().strftime("%Y-%m-%d"),
    }

ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "dev-only-fallback-change-me")
ADMIN_TOKEN    = os.environ.get("ADMIN_TOKEN", "dev-only-fallback-change-me")


# ---------------------------------------------------------------------------
# Time slots helper
# ---------------------------------------------------------------------------
def get_time_slots():
    slots = []
    for h in range(9, 18):
        ampm = "PM" if h >= 12 else "AM"
        hour12 = h - 12 if h > 12 else h
        slots.append(f"{hour12}:00 {ampm}")
        slots.append(f"{hour12}:30 {ampm}")
    return slots


# ---------------------------------------------------------------------------
# Admin auth decorator
# ---------------------------------------------------------------------------
def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("admin"))
        return f(*args, **kwargs)
    return decorated


# ---------------------------------------------------------------------------
# Shared validation helpers
# ---------------------------------------------------------------------------
def validate_appointment_form(form_data):
    errors = {}
    if not form_data.get("name", "").strip():
        errors["name"] = "Full name is required."
    if not form_data.get("company_name", "").strip():
        errors["company_name"] = "Company name is required."
    email = form_data.get("email", "").strip()
    if not email or "@" not in email:
        errors["email"] = "A valid email address is required."
    if not form_data.get("phone", "").strip():
        errors["phone"] = "Phone number is required."
    if not form_data.get("date", "").strip():
        errors["date"] = "Please select a preferred date."
    if not form_data.get("time", "").strip():
        errors["time"] = "Please select a preferred time."
    return errors


def validate_customer_form(form_data):
    errors = {}
    if not form_data.get("name", "").strip():
        errors["name"] = "Full name is required."
    email = form_data.get("email", "").strip()
    if not email or "@" not in email:
        errors["email"] = "A valid email address is required."
    if len(form_data.get("message", "").strip()) < 10:
        errors["message"] = "Message must be at least 10 characters."
    return errors


# ---------------------------------------------------------------------------
# PUBLIC PAGES
# ---------------------------------------------------------------------------

@app.route("/")
def home():
    return render_template("home.html")


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/services")
def services():
    return render_template("services.html")


@app.route("/contact", methods=["GET", "POST"])
def contact():
    success = False
    errors = {}
    form_data = {}

    if request.method == "POST":
        form_data = request.form.to_dict()
        errors = validate_customer_form(form_data)

        if not errors:
            db.create_customer({
                "name": form_data.get("name", "").strip(),
                "email": form_data.get("email", "").strip(),
                "phone": form_data.get("phone", ""),
                "subject": form_data.get("subject", ""),
                "message": form_data.get("message", "").strip(),
            })
            success = True
            form_data = {}

    return render_template("contact.html", success=success, errors=errors, form_data=form_data)


@app.route("/appointment", methods=["GET", "POST"])
def appointment():
    success = False
    errors = {}
    form_data = {}
    time_slots = get_time_slots()

    if request.method == "POST":
        form_data = request.form.to_dict()
        errors = validate_appointment_form(form_data)

        if not errors:
            db.create_appointment({
                "name": form_data.get("name", "").strip(),
                "company_name": form_data.get("company_name", "").strip(),
                "email": form_data.get("email", "").strip(),
                "phone": form_data.get("phone", "").strip(),
                "date": form_data.get("date", "").strip(),
                "time": form_data.get("time", "").strip(),
                "message": form_data.get("message", ""),
            })
            success = True
            form_data = {}

    return render_template("appointment.html", success=success, errors=errors,
                           form_data=form_data, time_slots=time_slots)


# ---------------------------------------------------------------------------
# ADMIN AUTH
# ---------------------------------------------------------------------------

@app.route("/admin", methods=["GET", "POST"])
def admin():

    if session.get("admin_logged_in"):
        return redirect(url_for("admin_dashboard"))

    if request.method == "POST":

        username = request.form.get("username")
        password = request.form.get("password")

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:

            session["admin_logged_in"] = True
            flash("Login Successful!", "success")
            return redirect(url_for("admin_dashboard"))

        flash("Invalid username or password.", "error")

    return render_template("admin_login.html")


@app.route("/admin/logout")
def admin_logout():
    session.clear()
    flash("Logged out successfully.", "success")
    return redirect(url_for("admin"))


# ---------------------------------------------------------------------------
# ADMIN DASHBOARD
# ---------------------------------------------------------------------------

@app.route("/admin/dashboard")
@admin_required
def admin_dashboard():
    return render_template(
        "admin_dashboard.html",
        appointments=db.list_appointments(),
        customers=db.list_customers(),
    )


# ----- Appointments CRUD (admin) -----

@app.route("/admin/appointments/add", methods=["GET", "POST"])
@admin_required
def admin_appointment_add():
    errors = {}
    form_data = {}
    if request.method == "POST":
        form_data = request.form.to_dict()
        errors = validate_appointment_form(form_data)
        if not errors:
            db.create_appointment({
                "name": form_data.get("name", "").strip(),
                "company_name": form_data.get("company_name", "").strip(),
                "email": form_data.get("email", "").strip(),
                "phone": form_data.get("phone", "").strip(),
                "date": form_data.get("date", "").strip(),
                "time": form_data.get("time", "").strip(),
                "message": form_data.get("message", ""),
            })
            flash("Appointment added successfully.", "success")
            return redirect(url_for("admin_dashboard"))

    return render_template("admin_appointment_form.html", mode="add", apt_id=None,
                           errors=errors, form_data=form_data, time_slots=get_time_slots())


@app.route("/admin/appointments/edit/<apt_id>", methods=["GET", "POST"])
@admin_required
def admin_appointment_edit(apt_id):
    existing = db.get_appointment(apt_id)
    if not existing:
        flash("Appointment not found.", "error")
        return redirect(url_for("admin_dashboard"))

    errors = {}
    form_data = existing

    if request.method == "POST":
        form_data = request.form.to_dict()
        errors = validate_appointment_form(form_data)
        if not errors:
            db.update_appointment(apt_id, {
                "name": form_data.get("name", "").strip(),
                "company_name": form_data.get("company_name", "").strip(),
                "email": form_data.get("email", "").strip(),
                "phone": form_data.get("phone", "").strip(),
                "date": form_data.get("date", "").strip(),
                "time": form_data.get("time", "").strip(),
                "message": form_data.get("message", ""),
            })
            flash("Appointment updated successfully.", "success")
            return redirect(url_for("admin_dashboard"))

    return render_template("admin_appointment_form.html", mode="edit", apt_id=apt_id,
                           errors=errors, form_data=form_data, time_slots=get_time_slots())


@app.route("/admin/appointments/delete/<apt_id>", methods=["POST"])
@admin_required
def admin_appointment_delete(apt_id):
    if db.delete_appointment(apt_id):
        flash("Appointment deleted successfully.", "success")
    else:
        flash("Appointment not found.", "error")
    return redirect(url_for("admin_dashboard"))


# ----- Customers CRUD (admin) -----

@app.route("/admin/customers/add", methods=["GET", "POST"])
@admin_required
def admin_customer_add():
    errors = {}
    form_data = {}
    if request.method == "POST":
        form_data = request.form.to_dict()
        errors = validate_customer_form(form_data)
        if not errors:
            db.create_customer({
                "name": form_data.get("name", "").strip(),
                "email": form_data.get("email", "").strip(),
                "phone": form_data.get("phone", ""),
                "subject": form_data.get("subject", ""),
                "message": form_data.get("message", "").strip(),
            })
            flash("Customer added successfully.", "success")
            return redirect(url_for("admin_dashboard"))

    return render_template("admin_customer_form.html", mode="add", cust_id=None,
                           errors=errors, form_data=form_data)


@app.route("/admin/customers/edit/<cust_id>", methods=["GET", "POST"])
@admin_required
def admin_customer_edit(cust_id):
    existing = db.get_customer(cust_id)
    if not existing:
        flash("Customer not found.", "error")
        return redirect(url_for("admin_dashboard"))

    errors = {}
    form_data = existing

    if request.method == "POST":
        form_data = request.form.to_dict()
        errors = validate_customer_form(form_data)
        if not errors:
            db.update_customer(cust_id, {
                "name": form_data.get("name", "").strip(),
                "email": form_data.get("email", "").strip(),
                "phone": form_data.get("phone", ""),
                "subject": form_data.get("subject", ""),
                "message": form_data.get("message", "").strip(),
            })
            flash("Customer updated successfully.", "success")
            return redirect(url_for("admin_dashboard"))

    return render_template("admin_customer_form.html", mode="edit", cust_id=cust_id,
                           errors=errors, form_data=form_data)


@app.route("/admin/customers/delete/<cust_id>", methods=["POST"])
@admin_required
def admin_customer_delete(cust_id):
    if db.delete_customer(cust_id):
        flash("Customer deleted successfully.", "success")
    else:
        flash("Customer not found.", "error")
    return redirect(url_for("admin_dashboard"))


# ---------------------------------------------------------------------------
# JSON API (compatible with an external / React frontend, if used)
# ---------------------------------------------------------------------------

@app.route("/api/healthz")
def api_health():
    return jsonify({"status": "ok"})


@app.route("/api/appointments", methods=["POST"])
def api_create_appointment():
    data = request.get_json(silent=True) or {}
    required = ["name", "companyName", "email", "phone", "date", "time"]
    for field in required:
        if not data.get(field):
            return jsonify({"error": "Validation error", "message": f"Missing: {field}"}), 400

    apt_id = db.create_appointment({
        "name": data["name"],
        "company_name": data["companyName"],
        "email": data["email"],
        "phone": data["phone"],
        "date": data["date"],
        "time": data["time"],
        "message": data.get("message", ""),
    })
    created = db.get_appointment(apt_id)
    return jsonify({
        "id": created["id"], "name": created["name"], "companyName": created["company_name"],
        "email": created["email"], "phone": created["phone"], "date": created["date"],
        "time": created["time"], "message": created.get("message"),
        "createdAt": created.get("created_at", ""),
        "success": True,
    }), 201


@app.route("/api/appointments", methods=["GET"])
def api_list_appointments():
    token = request.headers.get("x-admin-token", "")
    if token != ADMIN_TOKEN:
        return jsonify({"error": "Unauthorized"}), 401
    result = [
        {"id": a["id"], "name": a["name"], "companyName": a.get("company_name", ""),
         "email": a["email"], "phone": a["phone"], "date": a["date"],
         "time": a["time"], "message": a.get("message"), "createdAt": a.get("created_at", "")}
        for a in db.list_appointments()
    ]
    return jsonify(result)


@app.route("/api/appointments/<apt_id>", methods=["DELETE"])
def api_delete_appointment(apt_id):
    token = request.headers.get("x-admin-token", "")
    if token != ADMIN_TOKEN:
        return jsonify({"error": "Unauthorized"}), 401
    if not db.delete_appointment(apt_id):
        return jsonify({"error": "Not found"}), 404
    return jsonify({"success": True, "message": "Appointment deleted"})


@app.route("/api/contact", methods=["POST"])
def api_contact():
    data = request.get_json(silent=True) or {}
    if not data.get("name") or not data.get("email") or not data.get("message"):
        return jsonify({"error": "Validation error", "message": "name, email, message required"}), 400
    db.create_customer({
        "name": data["name"], "email": data["email"],
        "phone": data.get("phone"), "subject": data.get("subject"),
        "message": data["message"],
    })
    return jsonify({"success": True, "message": "Message received. We will be in touch shortly."})


@app.route("/api/admin/login", methods=["POST"])
def api_admin_login():
    data = request.get_json(silent=True) or {}
    if data.get("password") != ADMIN_PASSWORD:
        return jsonify({"error": "Unauthorized", "message": "Invalid password"}), 401
    return jsonify({"token": ADMIN_TOKEN, "success": True})


# ---------------------------------------------------------------------------
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"\n  SOS Website running at: http://localhost:{port}")
    print(f"  Admin panel:             http://localhost:{port}/admin\n")
    app.run(host="0.0.0.0", port=port, debug=True)