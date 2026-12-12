from flask import Flask, render_template, request, jsonify
import sqlite3
from pathlib import Path
from datetime import datetime
import uuid

app = Flask(__name__)
DB_PATH = Path(__file__).with_name("campuscare.db")

CATEGORIES = {
    "Academic": "Academic Team",
    "Emotional / Personal": "Counselling Team",
    "Financial": "Financial Support",
    "Bullying / Harassment / Safety": "Student Affairs",
    "Hostel / Accommodation": "Hostel Administration",
    "Other": "Student Affairs",
}
URGENCIES = {"Normal", "High", "Critical"}
STATUSES = {"Submitted", "Assigned", "Under review", "Follow-up scheduled", "Resolved"}

def connect():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    return db

def init_db():
    with connect() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket TEXT UNIQUE NOT NULL,
                student_name TEXT NOT NULL,
                student_email TEXT NOT NULL,
                category TEXT NOT NULL,
                description TEXT NOT NULL,
                urgency TEXT NOT NULL,
                department TEXT NOT NULL,
                confidential INTEGER NOT NULL DEFAULT 1,
                personal_assistance INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'Submitted',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS updates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                request_id INTEGER NOT NULL,
                status TEXT NOT NULL,
                note TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(request_id) REFERENCES requests(id)
            )
        """)
        count = db.execute("SELECT COUNT(*) FROM requests").fetchone()[0]
        if count == 0:
            now = datetime.now().strftime("%d %b %Y, %I:%M %p")
            samples = [
                ("CC-DEMO101", "Ananya Rao", "ananya@example.edu", "Academic", "I am struggling to manage exam preparation and coursework.", "High", "Academic Team", 1, 1, "Under review"),
                ("CC-DEMO102", "Rahul Kumar", "rahul@example.edu", "Hostel / Accommodation", "There is a water supply issue in my hostel block.", "Normal", "Hostel Administration", 0, 0, "Assigned"),
                ("CC-DEMO103", "Meera S", "meera@example.edu", "Financial", "I need information about scholarship support.", "Normal", "Financial Support", 1, 0, "Submitted"),
            ]
            for row in samples:
                cur = db.execute("""INSERT INTO requests
                    (ticket, student_name, student_email, category, description, urgency, department,
                     confidential, personal_assistance, status, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (*row[:9], row[9], now, now))
                db.execute("INSERT INTO updates (request_id, status, note, created_at) VALUES (?, ?, ?, ?)",
                           (cur.lastrowid, row[9], "Demo request created.", now))

def route_department(category):
    return CATEGORIES.get(category, "Student Affairs")

@app.route("/")
def home():
    return render_template("index.html")

@app.get("/api/requests")
def list_requests():
    with connect() as db:
        rows = db.execute("SELECT * FROM requests ORDER BY id DESC").fetchall()
    return jsonify([dict(r) for r in rows])

@app.post("/api/requests")
def create_request():
    data = request.get_json(silent=True) or {}
    required = ["student_name", "student_email", "category", "description", "urgency"]
    if any(not str(data.get(k, "")).strip() for k in required):
        return jsonify({"error": "Please complete all required fields."}), 400
    if data["category"] not in CATEGORIES or data["urgency"] not in URGENCIES:
        return jsonify({"error": "Invalid category or urgency."}), 400

    department = route_department(data["category"])
    ticket = "CC-" + uuid.uuid4().hex[:7].upper()
    now = datetime.now().strftime("%d %b %Y, %I:%M %p")
    with connect() as db:
        cur = db.execute("""INSERT INTO requests
            (ticket, student_name, student_email, category, description, urgency, department,
             confidential, personal_assistance, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Submitted', ?, ?)""",
            (ticket, data["student_name"].strip(), data["student_email"].strip(),
             data["category"], data["description"].strip(), data["urgency"], department,
             int(bool(data.get("confidential", True))), int(bool(data.get("personal_assistance", False))),
             now, now))
        db.execute("INSERT INTO updates (request_id, status, note, created_at) VALUES (?, 'Submitted', ?, ?)",
                   (cur.lastrowid, f"Request received and routed to {department}.", now))
    return jsonify({"ticket": ticket, "department": department, "status": "Submitted"}), 201

@app.get("/api/requests/<ticket>")
def get_request(ticket):
    with connect() as db:
        row = db.execute("SELECT * FROM requests WHERE ticket = ?", (ticket.upper(),)).fetchone()
        if not row:
            return jsonify({"error": "Ticket not found."}), 404
        history = db.execute("""SELECT status, note, created_at FROM updates
                                WHERE request_id = ? ORDER BY id ASC""", (row["id"],)).fetchall()
    result = dict(row)
    result["history"] = [dict(h) for h in history]
    return jsonify(result)

@app.patch("/api/requests/<ticket>")
def update_request(ticket):
    data = request.get_json(silent=True) or {}
    status = data.get("status")
    department = data.get("department")
    note = str(data.get("note", "")).strip() or "Request updated by support staff."
    if status not in STATUSES:
        return jsonify({"error": "Choose a valid status."}), 400
    with connect() as db:
        row = db.execute("SELECT id FROM requests WHERE ticket = ?", (ticket.upper(),)).fetchone()
        if not row:
            return jsonify({"error": "Ticket not found."}), 404
        if department and department not in set(CATEGORIES.values()):
            return jsonify({"error": "Invalid department."}), 400
        if department:
            db.execute("UPDATE requests SET status=?, department=?, updated_at=? WHERE id=?",
                       (status, department, datetime.now().strftime("%d %b %Y, %I:%M %p"), row["id"]))
        else:
            db.execute("UPDATE requests SET status=?, updated_at=? WHERE id=?",
                       (status, datetime.now().strftime("%d %b %Y, %I:%M %p"), row["id"]))
        db.execute("INSERT INTO updates (request_id, status, note, created_at) VALUES (?, ?, ?, ?)",
                   (row["id"], status, note, datetime.now().strftime("%d %b %Y, %I:%M %p")))
    return jsonify({"success": True})

@app.get("/api/stats")
def stats():
    with connect() as db:
        total = db.execute("SELECT COUNT(*) FROM requests").fetchone()[0]
        open_count = db.execute("SELECT COUNT(*) FROM requests WHERE status != 'Resolved'").fetchone()[0]
        critical = db.execute("SELECT COUNT(*) FROM requests WHERE urgency='Critical' AND status != 'Resolved'").fetchone()[0]
        resolved = db.execute("SELECT COUNT(*) FROM requests WHERE status='Resolved'").fetchone()[0]
    return jsonify({"total": total, "open": open_count, "critical": critical, "resolved": resolved})

init_db()

if __name__ == "__main__":
    app.run(debug=True)
