# EventSync - Live Workshop Check-In (Flask)

## Run (Windows 7 or newer)
1. Install Python 3.8.10 and tick "Add Python to PATH".
2. Extract this zip into a NEW folder. Close any old EventSync window.
3. Double-click run.bat (needs internet the first time).
4. Open http://eventsync.localhost:5000 in Chrome (http://127.0.0.1:5000 also works).

Login page: Organizer / Volunteer / Participant demo buttons (this laptop only).
Passwords are in instance\demo_credentials.txt.
**Before submission set DEMO_LOGIN=0 in .env** (copy .env.example to .env).

## Clean URLs
/  /login  /register  /sessions  /sessions/flask-basics-XXXXXXXX  /my-pass  /dashboard  /check-in
/organizer  /audit-log  /profile

## 10 added features
1. 3D seat map  2. Animated 3D KPI cards  3. Live activity feed  4. Live announcements
5. Star rating  6. Printable certificate  7. Calendar (.ics) download  8. Profile and password change
9. Full-screen projector mode  10. Check-in sound alert
Also: rotatable 3D bar chart, 3D tilt cards, dark mode, demo login.

## SRS mapping
FR-01 register/login, organizer create/update - FR-02 schema.sql - FR-03 roles checked on the server
FR-04 Server-Sent Events + polling, last update, Disconnected - FR-05 transactions, UNIQUE, idempotency key
FR-06 search/filter, 403/404 pages, empty states - FR-07 /audit-log - FR-08 tests, seed.py, run.bat

## Tests
venv\Scripts\python -m unittest discover -s tests -t . -v

## Limits
Typed code or USB scanner only (no camera). Flask's built-in server is for demo use.
Tell your mentor which parts were AI-assisted.
