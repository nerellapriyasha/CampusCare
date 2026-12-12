# CampusCare – Student Support Triage & Routing

A small full-stack demonstration prototype based on the supplied CampusCare concept PDF.

## Technology
- Frontend: HTML, CSS, JavaScript
- Backend: Python + Flask (REST-style JSON endpoints)
- Database: SQLite (created automatically as `campuscare.db`)

## Features
- Student support request form
- Category-based department routing
- Normal / High / Critical urgency selection
- Confidentiality and personal-assistance preferences
- Student request tracking with update history
- Staff dashboard to review, reroute and update cases
- Demo sample records on first run

## Run on Windows

1. Install Python 3.10 or later from https://www.python.org/downloads/
   During installation, select **Add Python to PATH**.
2. Extract the ZIP file.
3. Open the extracted `CampusCare` folder in VS Code.
4. Open Terminal in VS Code (Terminal → New Terminal).
5. Create a virtual environment:

   ```powershell
   py -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, use this once in the current terminal:
   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .venv\Scripts\Activate.ps1
   ```

6. Install dependencies:
   ```powershell
   python -m pip install -r requirements.txt
   ```
7. Start the website:
   ```powershell
   python app.py
   ```
8. Open this address in Chrome:
   `http://127.0.0.1:5000`

Stop the server with `Ctrl + C`.

## Run on Ubuntu / WSL

```bash
cd CampusCare
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```
Then open `http://127.0.0.1:5000` in your Windows browser.

## Project structure

```text
CampusCare/
├── app.py                    # Flask backend, routing, APIs, database logic
├── requirements.txt          # Python packages
├── campuscare.db             # Auto-created SQLite database (after first run)
├── templates/
│   └── index.html            # Website pages / UI
└── static/
    ├── css/
    │   └── style.css         # Website styling and responsive layout
    └── js/
        └── app.js            # Form, tracking, dashboard interactions
```

## How the request flows

1. Student fills the form in `templates/index.html`.
2. `static/js/app.js` sends the form data to `POST /api/requests`.
3. `app.py` validates the data and maps the category to a department.
4. Flask saves the request and first history event in SQLite.
5. The student receives a ticket ID.
6. Student uses Track a request; the app reads `GET /api/requests/<ticket>`.
7. Staff uses the dashboard; updates go to `PATCH /api/requests/<ticket>`.
8. The history is saved in SQLite and appears in the student's tracking view.

## Category routing in this prototype

| Category | Department |
|---|---|
| Academic | Academic Team |
| Emotional / Personal | Counselling Team |
| Financial | Financial Support |
| Bullying / Harassment / Safety | Student Affairs |
| Hostel / Accommodation | Hostel Administration |
| Other | Student Affairs |

Staff can manually change the assigned department.

## Database tables

- `requests`: ticket, student contact, category, description, urgency, assigned department, confidentiality preference, status and timestamps.
- `updates`: request ID, status, staff note and timestamp. This creates the tracking timeline.

## Suggested competition demonstration (2–3 minutes)

1. Open the student portal and submit an Academic request with High urgency.
2. Show the generated ticket ID and assigned Academic Team.
3. Open **Track a request**, enter the ticket ID and show the timeline.
4. Open **Staff dashboard**, manage the same request, change status to **Under review**, add a staff note and save.
5. Return to tracking and show the update.
6. Explain: “We are not replacing counsellors, faculty members or support staff. We are helping students reach the right people without getting lost between departments.”

## Important prototype limitations

This is a local competition/demo MVP, not a production student case-management system.
- Staff dashboard has no login or role-based access. Do not expose it publicly with real student data.
- Confidentiality is a stored preference, not production-grade access control or encryption.
- Email/SMS notifications are not configured; updates appear in the tracking timeline.
- Critical cases are flagged by urgency but no emergency alert is sent. Human staff must review them promptly.
- Do not use real sensitive student information in the demo. Use fictional test data.
- For production, add authentication, authorization, audit logs, secure hosting, encrypted transport/storage, retention rules, consent and an approved university escalation process.

## Sharing the project

- To share the source code: send the ZIP file to teammates/judges. They install Python and follow the run steps.
- To show a live website: deploy it to a hosting service that supports Python/Flask and configure persistent storage for SQLite (or migrate to a managed database). Use a production WSGI server, HTTPS, environment-based configuration and authentication before using any real data.
- For a quick classroom demo on the same Wi-Fi, run Flask with `app.run(host="0.0.0.0")`, allow port 5000 through the computer firewall, and share `http://YOUR-LAN-IP:5000`. This is for demo-only use; do not expose confidential student data.
