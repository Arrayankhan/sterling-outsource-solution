# ── ADD THIS ROUTE to your app.py ────────────────────────────────
# Place it alongside your other public routes (index, about, services, contact)

@app.route("/appointment")
def appointment():
    """Public-facing appointment booking page."""
    return render_template("appointment.html")


# ── Also make sure your API route exists ─────────────────────────
# This should already be in your app.py — if not, add this too:

@app.route("/api/appointment", methods=["POST"])
def api_appointment():
    """Receive appointment JSON from the form, save to MongoDB."""
    from db import save_appointment
    import re

    data = request.get_json()
    if not data:
        return jsonify({"error": "No data received"}), 400

    # Validate required fields
    required = ["name", "company", "email", "date", "time", "notes"]
    missing  = [f for f in required if not data.get(f, "").strip()]
    if missing:
        return jsonify({"error": f"Missing required fields: {', '.join(missing)}"}), 400

    # Validate email format
    if not re.match(r'^[^\s@]+@[^\s@]+\.[^\s@]+$', data.get("email", "")):
        return jsonify({"error": "Invalid email address"}), 400

    try:
        doc_id = save_appointment(data)
        return jsonify({"success": True, "id": doc_id, "message": "Appointment saved"}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500
