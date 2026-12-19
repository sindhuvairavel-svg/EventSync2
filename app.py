# -*- coding: utf-8 -*-
"""EventSync - Live Workshop Check-In.

Flask + SQLite. Works on Python 3.8 (the last version that runs on Windows 7).
"""
import csv
import hashlib
import io
import json
import logging
import os
import re
import secrets
import sqlite3
import threading
import time
from datetime import datetime, timedelta, timezone
from functools import wraps
from logging.handlers import RotatingFileHandler

from flask import (Flask, Response, abort, flash, g, jsonify, redirect,
                   render_template, request, session, stream_with_context, url_for)
from itsdangerous import BadSignature, URLSafeTimedSerializer
from werkzeug.routing import BaseConverter
from werkzeug.security import check_password_hash, generate_password_hash

try:  # QR codes are optional; the pass still shows the code as text without it
    import segno
except Exception:  # pragma: no cover
    segno = None

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O/1/I to avoid typing mistakes
HASH_METHOD = "pbkdf2:sha256"
STUDENT_RE = re.compile(r"^[A-Za-z0-9_-]{3,20}$")
NAME_RE = re.compile(r"^[A-Za-z][A-Za-z .'-]{1,39}$")
IDEM_RE = re.compile(r"^[A-Za-z0-9]{8,64}$")
DUMMY_HASH = generate_password_hash("not-a-real-password", HASH_METHOD)

MESSAGES = {
    "accepted": "Checked in",
    "duplicate": "Already checked in. Not counted again.",
    "expired": "Code expired",
    "revoked": "Code revoked",
    "invalid_code": "Code not found",
    "wrong_session": "Wrong session for this code",
    "not_registered": "Not registered. This person is on the waiting list",
    "session_full": "Session is full",
    "invalid_session": "Session not found",
}


class PidConverter(BaseConverter):
    """Only random-looking ids reach the database. Anything else is a 404 straight away."""
    regex = r"[A-Za-z0-9_-]{8,40}"


# ---------------------------------------------------------------- helpers
def load_env(path=None):
    path = path or os.path.join(BASE_DIR, ".env")
    if not os.path.isfile(path):
        return
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            val = val.strip().strip('"').strip("'")
            if val:
                os.environ.setdefault(key.strip(), val)


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)


def fmt(dt):
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def now_s():
    return fmt(utcnow())


def parse(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M:%S")


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def new_pid(n=16):
    return secrets.token_urlsafe(n)


def slug_pid(title):
    """flask-basics-Xy7kQ2ab : readable in the address bar, impossible to guess."""
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:28].strip("-") or "session"
    return slug + "-" + "".join(secrets.choice(ALPHABET) for _ in range(8))


def new_code():
    return "EV-" + "".join(secrets.choice(ALPHABET) for _ in range(6))


def normalize_token(text):
    return re.sub(r"[^A-Z0-9]", "", (text or "").upper())[:16]


def hash_pw(pw):
    return generate_password_hash(pw, HASH_METHOD)


def connect(path):
    conn = sqlite3.connect(path, timeout=15, isolation_level=None, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    conn = connect(path)
    with open(os.path.join(BASE_DIR, "schema.sql"), encoding="utf-8") as fh:
        conn.executescript(fh.read())
    conn.close()


class Tx(object):
    """BEGIN IMMEDIATE ... COMMIT. The write lock makes racing requests take turns."""

    def __init__(self, db):
        self.db = db

    def __enter__(self):
        self.db.execute("BEGIN IMMEDIATE")
        return self.db

    def __exit__(self, et, ev, tb):
        self.db.execute("COMMIT" if et is None else "ROLLBACK")
        return False


class Limiter(object):
    def __init__(self):
        self.hits = {}
        self.lock = threading.Lock()

    def allow(self, key, limit, window):
        now = time.time()
        with self.lock:
            q = [t for t in self.hits.get(key, []) if now - t < window]
            ok = len(q) < limit
            if ok:
                q.append(now)
            self.hits[key] = q
            if len(self.hits) > 5000:
                self.hits = {k: v for k, v in self.hits.items() if v and now - v[-1] < window}
            return ok


def audit(db, actor, action, result, session_pid=None, target=None, old=None, new=None):
    db.execute(
        "INSERT INTO audit(ts,actor,action,session_pid,target,old_state,new_state,result) VALUES(?,?,?,?,?,?,?,?)",
        (now_s(), actor, action, session_pid, target, old, new, result))


def create_user(db, student_id, name, password, role="participant"):
    db.execute("INSERT INTO users(student_id,display_name,pw_hash,role,created_at) VALUES(?,?,?,?,?)",
               (student_id, name, hash_pw(password), role, now_s()))
    return db.execute("SELECT * FROM users WHERE student_id=?", (student_id,)).fetchone()


# ------------------------------------------------------------ domain logic
SESSION_SQL = """
SELECT s.pid, s.title, s.starts_at, s.capacity, e.name AS event_name,
  (SELECT COUNT(*) FROM registrations r WHERE r.session_id=s.id AND r.status='registered') AS registered,
  (SELECT COUNT(*) FROM registrations r WHERE r.session_id=s.id AND r.status='waitlisted') AS waitlisted,
  (SELECT COUNT(*) FROM checkins k WHERE k.session_id=s.id) AS checked_in,
  m.pid AS my_pid, m.status AS my_status
FROM sessions s JOIN events e ON e.id=s.event_id
LEFT JOIN registrations m ON m.session_id=s.id AND m.user_id=?
"""


def list_sessions(db, user_id=None, q="", flt="all", pid=None):
    where, args = [], [user_id or 0]
    if pid:
        where.append("pid=?")
        args.append(pid)
    if q:
        safe = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        where.append("title LIKE ? ESCAPE '\\'")
        args.append("%" + safe + "%")
    if flt == "open":
        where.append("registered<capacity")
    elif flt == "full":
        where.append("registered>=capacity")
    sql = "SELECT * FROM (" + SESSION_SQL + ")"
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY starts_at, title"
    out = []
    for r in db.execute(sql, args).fetchall():
        d = {k: r[k] for k in r.keys()}
        d["seats_left"] = max(d["capacity"] - d["registered"], 0)
        out.append(d)
    return out


def latest_announcement(db):
    r = db.execute("SELECT message FROM announcements ORDER BY id DESC LIMIT 1").fetchone()
    return r["message"] if r else ""


def summary(db):
    rows = list_sessions(db)
    pub = [{k: r[k] for k in ("pid", "title", "starts_at", "capacity", "registered",
                              "waitlisted", "checked_in", "seats_left")} for r in rows]
    unique = db.execute("SELECT COUNT(DISTINCT registration_id) FROM checkins").fetchone()[0]
    total = sum(r["checked_in"] for r in pub)
    version = db.execute("SELECT COALESCE(MAX(id),0) FROM audit").fetchone()[0]
    return {"v": version, "updated": now_s(), "sessions": pub,
            "totals": {"unique": unique, "sum": total, "ok": unique == total},
            "announcement": latest_announcement(db)}


def promote(db, s, actor):
    """Move people from the waiting list into free seats (first come, first served)."""
    while True:
        taken = db.execute("SELECT COUNT(*) FROM registrations WHERE session_id=? AND status='registered'",
                           (s["id"],)).fetchone()[0]
        if taken >= s["capacity"]:
            return
        w = db.execute("SELECT * FROM registrations WHERE session_id=? AND status='waitlisted' "
                       "ORDER BY created_at, id LIMIT 1", (s["id"],)).fetchone()
        if not w:
            return
        db.execute("UPDATE registrations SET status='registered' WHERE id=?", (w["id"],))
        audit(db, actor, "promote", "accepted", s["pid"], w["code"], "waitlisted", "registered")


def join_session(db, user, spid):
    with Tx(db):
        s = db.execute("SELECT * FROM sessions WHERE pid=?", (spid,)).fetchone()
        if not s:
            return "no_session", None
        r = db.execute("SELECT * FROM registrations WHERE user_id=? AND session_id=?",
                       (user["id"], s["id"])).fetchone()
        if r and r["revoked"]:
            audit(db, user["student_id"], "join", "rejected: revoked", spid, r["code"], r["status"], r["status"])
            return "revoked", r
        if r and r["status"] in ("registered", "waitlisted"):
            return "already", r  # safe to press twice
        taken = db.execute("SELECT COUNT(*) FROM registrations WHERE session_id=? AND status='registered'",
                           (s["id"],)).fetchone()[0]
        status = "registered" if taken < s["capacity"] else "waitlisted"
        if r:
            db.execute("UPDATE registrations SET status=?, created_at=? WHERE id=?", (status, now_s(), r["id"]))
            old, code = r["status"], r["code"]
        else:
            old = "none"
            while True:
                code = new_code()
                if not db.execute("SELECT 1 FROM registrations WHERE code=?", (code,)).fetchone():
                    break
            db.execute("INSERT INTO registrations(pid,user_id,session_id,code,status,created_at) VALUES(?,?,?,?,?,?)",
                       (new_pid(), user["id"], s["id"], code, status, now_s()))
        audit(db, user["student_id"], "join", "accepted", spid, code, old, status)
        r = db.execute("SELECT * FROM registrations WHERE user_id=? AND session_id=?",
                       (user["id"], s["id"])).fetchone()
        return status, r


def _drop_registration(db, reg, actor, action, revoke):
    s = db.execute("SELECT * FROM sessions WHERE id=?", (reg["session_id"],)).fetchone()
    db.execute("UPDATE registrations SET status='cancelled', revoked=? WHERE id=?",
               (1 if revoke else reg["revoked"], reg["id"]))
    db.execute("UPDATE tokens SET revoked=1 WHERE registration_id=? AND used_at IS NULL", (reg["id"],))
    audit(db, actor, action, "accepted", s["pid"], reg["code"], reg["status"], "revoked" if revoke else "cancelled")
    promote(db, s, actor)


def cancel_registration(db, user, rpid):
    with Tx(db):
        reg = db.execute("SELECT * FROM registrations WHERE pid=? AND user_id=?", (rpid, user["id"])).fetchone()
        if not reg:
            return "not_found"
        if db.execute("SELECT 1 FROM checkins WHERE registration_id=?", (reg["id"],)).fetchone():
            return "checked_in"
        if reg["status"] == "cancelled":
            return "already"
        _drop_registration(db, reg, user["student_id"], "cancel", False)
        return "cancelled"


def revoke_registration(db, actor, rpid):
    with Tx(db):
        reg = db.execute("SELECT * FROM registrations WHERE pid=?", (rpid,)).fetchone()
        if not reg:
            return "not_found"
        if reg["revoked"]:
            return "already"
        _drop_registration(db, reg, actor["student_id"], "revoke_person", True)
        return "revoked"


def revoke_all_codes(db, actor, spid):
    with Tx(db):
        s = db.execute("SELECT * FROM sessions WHERE pid=?", (spid,)).fetchone()
        if not s:
            return None
        cur = db.execute("UPDATE tokens SET revoked=1 WHERE used_at IS NULL AND revoked=0 AND registration_id IN "
                         "(SELECT id FROM registrations WHERE session_id=?)", (s["id"],))
        audit(db, actor["student_id"], "revoke_all_codes", "accepted", spid, "%d codes" % cur.rowcount, "valid", "revoked")
        return cur.rowcount


def create_session(db, actor, event_id, title, starts_at, capacity):
    with Tx(db):
        if not db.execute("SELECT 1 FROM events WHERE id=?", (event_id,)).fetchone():
            return None
        pid = slug_pid(title)
        db.execute("INSERT INTO sessions(pid,event_id,title,starts_at,capacity,created_at) VALUES(?,?,?,?,?,?)",
                   (pid, event_id, title, starts_at, capacity, now_s()))
        audit(db, actor["student_id"], "create_session", "accepted", pid, title, "none", "capacity %d" % capacity)
        return pid


def update_session(db, actor, spid, title, capacity):
    with Tx(db):
        s = db.execute("SELECT * FROM sessions WHERE pid=?", (spid,)).fetchone()
        if not s:
            return "not_found"
        taken = db.execute("SELECT COUNT(*) FROM registrations WHERE session_id=? AND status='registered'",
                           (s["id"],)).fetchone()[0]
        if capacity < taken:
            audit(db, actor["student_id"], "update_session", "rejected: below registered", spid,
                  s["title"], "capacity %d" % s["capacity"], "capacity %d" % s["capacity"])
            return "too_small"
        db.execute("UPDATE sessions SET title=?, capacity=? WHERE id=?", (title, capacity, s["id"]))
        audit(db, actor["student_id"], "update_session", "accepted", spid, title,
              "capacity %d" % s["capacity"], "capacity %d" % capacity)
        promote(db, dict(s, capacity=capacity), actor["student_id"])
        return "ok"


def issue_token(db, reg, ttl):
    db.execute("DELETE FROM tokens WHERE created_at < ?", (fmt(utcnow() - timedelta(days=1)),))
    for _ in range(8):
        tok = "".join(secrets.choice(ALPHABET) for _ in range(8))
        try:
            db.execute("INSERT INTO tokens(token_hash,registration_id,expires_at,created_at) VALUES(?,?,?,?)",
                       (sha(tok), reg["id"], fmt(utcnow() + timedelta(seconds=ttl)), now_s()))
            return tok
        except sqlite3.IntegrityError:
            continue
    raise RuntimeError("could not issue token")


def _decide(db, user, spid, token_hash, kiosk):
    """Decide one check-in. Runs inside a write transaction."""
    now = utcnow()
    actor = user["student_id"]

    def result(code, reg=None, target="-", **extra):
        ok = code in ("accepted", "duplicate")
        old = "checked_in" if code == "duplicate" else "not_checked_in"
        new = "checked_in" if code in ("accepted", "duplicate") else "not_checked_in"
        outcome = "accepted" if code == "accepted" else ("ignored: already checked in" if code == "duplicate"
                                                         else "rejected: " + code)
        audit(db, actor, "checkin" + (" @" + kiosk if kiosk else ""), outcome, spid, target, old, new)
        out = {"ok": ok, "code": code, "message": MESSAGES[code]}
        out.update(extra)
        return out

    s = db.execute("SELECT * FROM sessions WHERE pid=?", (spid,)).fetchone()
    if not s:
        return result("invalid_session")
    row = db.execute(
        "SELECT t.id AS tid, t.expires_at, t.revoked AS trev, r.id AS rid, r.session_id, r.status, r.revoked AS rrev, "
        "r.code, u.display_name FROM tokens t JOIN registrations r ON r.id=t.registration_id "
        "JOIN users u ON u.id=r.user_id WHERE t.token_hash=?", (token_hash,)).fetchone()
    if not row:
        return result("invalid_code")
    code, name = row["code"], row["display_name"]
    if row["trev"] or row["rrev"]:
        return result("revoked", target=code)
    if row["session_id"] != s["id"]:
        return result("wrong_session", target=code)
    if row["status"] != "registered":
        return result("not_registered", target=code)
    done = db.execute("SELECT created_at FROM checkins WHERE registration_id=?", (row["rid"],)).fetchone()
    if done:  # a second scan never counts again, even if this code has expired
        return result("duplicate", target=code, name=name, at=done["created_at"])
    expires = parse(row["expires_at"])
    if now > expires:
        return result("expired", target=code, seconds_ago=int((now - expires).total_seconds()))
    count = db.execute("SELECT COUNT(*) FROM checkins WHERE session_id=?", (s["id"],)).fetchone()[0]
    if count >= s["capacity"]:
        return result("session_full", target=code)
    try:
        db.execute("INSERT INTO checkins(registration_id,session_id,volunteer_id,kiosk,created_at) VALUES(?,?,?,?,?)",
                   (row["rid"], s["id"], user["id"], kiosk, fmt(now)))
    except sqlite3.IntegrityError:
        return result("duplicate", target=code, name=name, at=fmt(now))
    db.execute("UPDATE tokens SET used_at=? WHERE id=?", (fmt(now), row["tid"]))
    return result("accepted", target=code, name=name, at=fmt(now))


def do_checkin(db, user, spid, token, idem, kiosk):
    token_hash = sha(normalize_token(token))
    with Tx(db):
        old = db.execute("SELECT response FROM idem WHERE key=?", (idem,)).fetchone()
        if old:  # same form sent again (double click, retry): same answer, nothing changes
            res = json.loads(old["response"])
            res["replayed"] = True
            return res
        res = _decide(db, user, spid, token_hash, kiosk)
        db.execute("INSERT INTO idem(key,response,created_at) VALUES(?,?,?)", (idem, json.dumps(res), now_s()))
        db.execute("DELETE FROM idem WHERE created_at < ?", (fmt(utcnow() - timedelta(hours=6)),))
        return res


# ------------------------------------------------------------------ app
def create_app(config=None):
    load_env()
    app = Flask(__name__)
    inst = os.path.join(BASE_DIR, "instance")
    os.makedirs(inst, exist_ok=True)
    key_file = os.path.join(inst, "secret.key")
    secret = os.environ.get("SECRET_KEY")
    if not secret:
        if os.path.isfile(key_file):
            with open(key_file) as fh:
                secret = fh.read().strip()
        else:
            secret = secrets.token_hex(32)
            with open(key_file, "w") as fh:
                fh.write(secret)
    app.config.update(
        DATABASE=os.environ.get("DATABASE", os.path.join(inst, "eventsync.db")),
        SECRET_KEY=secret,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "0") == "1",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
        TOKEN_TTL=int(os.environ.get("TOKEN_TTL_SECONDS", "45")),
        RATE_LIMIT=True,
        DEMO_LOGIN=os.environ.get("DEMO_LOGIN", "1") == "1",
        MAX_CONTENT_LENGTH=64 * 1024,
    )
    if config:
        app.config.update(config)
    app.url_map.converters["pid"] = PidConverter
    init_db(app.config["DATABASE"])
    limiter = Limiter()
    signer = URLSafeTimedSerializer(app.config["SECRET_KEY"], salt="export-link")
    idle_seconds = int(os.environ.get("SESSION_IDLE_MINUTES", "30")) * 60
    allowed_hosts = [h.strip().lower() for h in os.environ.get("ALLOWED_HOSTS", "localhost,127.0.0.1,[::1],eventsync.localhost").split(",")]
    app.config.setdefault("CHECK_HOSTS", os.environ.get("HOST", "127.0.0.1") not in ("0.0.0.0", "::"))

    if not app.config.get("TESTING"):
        os.makedirs(os.path.join(BASE_DIR, "logs"), exist_ok=True)
        handler = RotatingFileHandler(os.path.join(BASE_DIR, "logs", "eventsync.log"),
                                      maxBytes=500000, backupCount=3, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        app.logger.addHandler(handler)
        app.logger.setLevel(logging.INFO)

    def get_db():
        if "db" not in g:
            g.db = connect(app.config["DATABASE"])
        return g.db

    def allow(key, limit, window=60):
        if not app.config["RATE_LIMIT"]:
            return True
        return limiter.allow(key, limit, window)

    def csrf_token():
        if "csrf" not in session:
            session["csrf"] = secrets.token_urlsafe(24)
        return session["csrf"]

    app.jinja_env.globals["csrf_token"] = csrf_token
    app.jinja_env.globals["export_sig"] = lambda spid: signer.dumps({"u": g.user["id"], "s": spid})

    def start_session(user):
        """New session id, tied to this browser, with an idle timeout."""
        session.clear()
        session.permanent = True
        session["uid"] = user["id"]
        session["ua"] = sha(request.headers.get("User-Agent", ""))[:16]
        session["seen"] = int(time.time())

    @app.template_filter("iso")
    def iso_filter(s):
        return (s.replace(" ", "T") + "Z") if s else ""

    @app.template_filter("when")
    def when_filter(s):
        try:
            return datetime.strptime(s, "%Y-%m-%d %H:%M:%S").strftime("%d %b %Y, %H:%M")
        except Exception:
            return s or ""

    @app.teardown_appcontext
    def close_db(_exc):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    @app.before_request
    def check_host():
        if app.config["CHECK_HOSTS"]:
            host = request.host.rsplit(":", 1)[0] if request.host.count(":") == 1 else request.host
            if host.lower() not in allowed_hosts:
                abort(400)

    @app.before_request
    def load_user():
        g.user = None
        uid = session.get("uid")
        if uid and (session.get("ua") != sha(request.headers.get("User-Agent", ""))[:16]
                    or time.time() - session.get("seen", 0) > idle_seconds):
            session.clear()  # different browser, or idle too long
            uid = None
        if uid:
            session["seen"] = int(time.time())
            g.user = get_db().execute("SELECT id, student_id, display_name, role FROM users WHERE id=?",
                                      (uid,)).fetchone()
            if g.user is None:
                session.clear()

    @app.before_request
    def csrf_protect():
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            sent = (request.form.get("csrf_token") or request.headers.get("X-CSRF-Token") or "").encode("utf-8")
            good = session.get("csrf", "").encode("utf-8")
            if not good or not secrets.compare_digest(sent, good):
                abort(400)

    @app.after_request
    def security_headers(resp):
        resp.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; "
            "frame-ancestors 'none'; base-uri 'self'; form-action 'self'")
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Referrer-Policy"] = "no-referrer"
        resp.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        resp.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        resp.headers["Cross-Origin-Resource-Policy"] = "same-origin"
        if app.config["SESSION_COOKIE_SECURE"]:
            resp.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        if request.endpoint != "static":
            resp.headers.setdefault("Cache-Control", "no-store")
        return resp

    def require(*roles):
        def deco(fn):
            @wraps(fn)
            def wrapper(*a, **k):
                if g.user is None:
                    if request.path.startswith("/api/") or request.path == "/stream":
                        return jsonify(error="login_required", message="Please log in again."), 401
                    return redirect(url_for("login", next=request.path))
                if roles and g.user["role"] not in roles:
                    abort(403)
                return fn(*a, **k)
            return wrapper
        return deco

    def safe_next(n):
        if n and n.startswith("/") and not n.startswith("//") and "\\" not in n:
            return n
        return url_for("home")

    def wants_json():
        return request.path.startswith("/api/") or request.path.startswith("/my-pass/") and request.method == "POST"

    # ------------------------------------------------------------ errors
    def err(code, title, text):
        if wants_json():
            return jsonify(error=title, message=text), code
        return render_template("error.html", code=code, title=title, text=text), code

    @app.errorhandler(400)
    def e400(_e):
        return err(400, "Page expired", "This page is out of date. Go back, refresh it and try again.")

    @app.errorhandler(403)
    def e403(_e):
        return err(403, "Access denied", "Your account is not allowed to open this page.")

    @app.errorhandler(404)
    def e404(_e):
        if not allow("scan:" + (request.remote_addr or "-"), 30):  # someone is guessing addresses
            app.logger.warning("Too many unknown URLs from one address")
            return err(429, "Too many requests", "Please wait a minute and try again.")
        return err(404, "Not found", "We could not find that page.")

    @app.errorhandler(413)
    def e413(_e):
        return err(413, "Request too large", "That request was too large.")

    @app.errorhandler(429)
    def e429(_e):
        return err(429, "Too many requests", "Please wait a minute and try again.")

    @app.errorhandler(500)
    def e500(_e):
        app.logger.exception("Unhandled error on %s %s", request.method, request.path)
        return err(500, "Something went wrong", "The problem has been logged. Please try again.")

    # ---- friendly short URLs (all redirect to the real pages) ----
    def _alias(path, endpoint):
        app.add_url_rule(path, "alias_" + path.strip("/").replace("/", "_"), lambda: redirect(url_for(endpoint)))
    for _p, _e in (("/signup", "register"), ("/join-us", "register"), ("/sign-in", "login"),
                   ("/pass", "pass_list"), ("/passes", "pass_list"), ("/ticket", "pass_list"),
                   ("/workshops", "sessions"), ("/events", "sessions"), ("/schedule", "sessions"),
                   ("/kiosk", "kiosk"), ("/scan", "kiosk"), ("/checkin", "kiosk"),
                   ("/admin", "organizer"), ("/manage", "organizer"), ("/live", "dashboard"),
                   ("/stats", "dashboard"), ("/logs", "audit_page"), ("/me", "profile"), ("/account", "profile")):
        _alias(_p, _e)

    @app.route("/favicon.ico")
    def favicon():
        return "", 204

    # ------------------------------------------------------------- pages
    @app.route("/")
    def home():
        return render_template("home.html")

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if g.user:
            return redirect(url_for("sessions"))
        if request.method == "POST":
            if not allow("reg:" + (request.remote_addr or "-"), 10):
                abort(429)
            sid = request.form.get("student_id", "").strip()
            name = " ".join(request.form.get("display_name", "").split())
            pw = request.form.get("password", "")
            problems = []
            if not NAME_RE.match(name):
                problems.append("Enter your name using letters only (2 to 40 characters).")
            if not STUDENT_RE.match(sid):
                problems.append("Student ID must be 3 to 20 letters, numbers, - or _.")
            if len(pw) < 8 or not re.search(r"[A-Za-z]", pw) or not re.search(r"\d", pw):
                problems.append("Password needs 8 or more characters with a letter and a number.")
            db = get_db()
            if not problems and db.execute("SELECT 1 FROM users WHERE student_id=?", (sid,)).fetchone():
                problems.append("That student ID is already registered. Try logging in.")
            if problems:
                for p in problems:
                    flash(p, "bad")
                return render_template("register.html", student_id=sid, display_name=name), 400
            user = create_user(db, sid, name, pw, "participant")
            audit(db, sid, "register", "accepted", None, None, "none", "participant")
            start_session(user)
            flash("Welcome! Pick a session to join.", "ok")
            return redirect(url_for("sessions"))
        return render_template("register.html", student_id="", display_name="")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        nxt = request.values.get("next", "")
        if request.method == "POST":
            if not allow("login:" + (request.remote_addr or "-"), 12):
                abort(429)
            sid = request.form.get("student_id", "").strip()[:30]
            pw = request.form.get("password", "")
            db = get_db()
            user = db.execute("SELECT * FROM users WHERE student_id=?", (sid,)).fetchone()
            actor = re.sub(r"[^A-Za-z0-9_-]", "", sid) or "unknown"
            now = utcnow()
            if user and user["locked_until"] and parse(user["locked_until"]) > now:
                check_password_hash(DUMMY_HASH, pw)
                audit(db, actor, "login", "rejected: locked")
                flash("Too many wrong attempts. Try again in 5 minutes.", "bad")
            elif user and check_password_hash(user["pw_hash"], pw):
                db.execute("UPDATE users SET failed_attempts=0, locked_until=NULL WHERE id=?", (user["id"],))
                start_session(user)
                audit(db, user["student_id"], "login", "accepted", None, None, "logged_out", "logged_in")
                return redirect(safe_next(nxt))
            else:
                if user:
                    attempts = user["failed_attempts"] + 1
                    locked = fmt(now + timedelta(minutes=5)) if attempts >= 5 else None
                    db.execute("UPDATE users SET failed_attempts=?, locked_until=? WHERE id=?",
                               (0 if locked else attempts, locked, user["id"]))
                else:
                    check_password_hash(DUMMY_HASH, pw)
                audit(db, actor, "login", "rejected: bad credentials")
                flash("Student ID or password is wrong.", "bad")
            return render_template("login.html", next=nxt, student_id=sid), 401
        return render_template("login.html", next=nxt, student_id="")

    @app.route("/logout", methods=["POST"])
    def logout():
        session.clear()
        return redirect(url_for("home"))

    @app.route("/sessions")
    @require()
    def sessions():
        q = request.args.get("q", "").strip()[:40]
        flt = request.args.get("filter", "all")
        if flt not in ("all", "open", "full"):
            flt = "all"
        rows = list_sessions(get_db(), g.user["id"], q, flt)
        return render_template("sessions.html", rows=rows, q=q, flt=flt)

    @app.route("/sessions/<pid:spid>")
    @require()
    def session_detail(spid):
        rows = list_sessions(get_db(), g.user["id"], pid=spid)
        if not rows:
            abort(404)
        return render_template("session.html", s=rows[0])

    @app.route("/sessions/<pid:spid>/join", methods=["POST"])
    @require("participant")
    def join(spid):
        if not allow("join:%s" % g.user["id"], 20):
            abort(429)
        outcome, reg = join_session(get_db(), g.user, spid)
        if outcome == "no_session":
            abort(404)
        text = {"registered": ("You have a seat. Open your pass to check in.", "ok"),
                "waitlisted": ("The session is full. You are on the waiting list and will get a seat if one opens.", "warn"),
                "already": ("You have already joined this session.", "warn"),
                "revoked": ("Your pass for this session was revoked. Please speak to an organizer.", "bad")}[outcome]
        flash(text[0], text[1])
        return redirect(url_for("session_detail", spid=spid))

    @app.route("/registrations/<pid:rpid>/cancel", methods=["POST"])
    @require("participant")
    def cancel(rpid):
        outcome = cancel_registration(get_db(), g.user, rpid)
        if outcome == "not_found":
            abort(404)
        flash({"cancelled": "Your seat was released.", "already": "You had already left this session.",
               "checked_in": "You are already checked in, so this seat cannot be released."}[outcome],
              "ok" if outcome == "cancelled" else "warn")
        return redirect(url_for("sessions"))

    @app.route("/my-pass")
    @require()
    def pass_list():
        if g.user["role"] != "participant":
            flash("Passes are for participant accounts. Staff can use Check-in and Dashboard.", "warn")
        rows = get_db().execute(
            "SELECT r.pid AS rpid, r.status, r.code, s.title, s.starts_at, "
            "(SELECT created_at FROM checkins k WHERE k.registration_id=r.id) AS checked_at "
            "FROM registrations r JOIN sessions s ON s.id=r.session_id WHERE r.user_id=? AND r.status!='cancelled' "
            "ORDER BY s.starts_at", (g.user["id"],)).fetchall()
        return render_template("pass_list.html", rows=rows)

    def my_registration(rpid):
        row = get_db().execute(
            "SELECT r.*, s.title, s.starts_at, s.pid AS spid FROM registrations r JOIN sessions s ON s.id=r.session_id "
            "WHERE r.pid=? AND r.user_id=?", (rpid, g.user["id"])).fetchone()
        if not row:
            abort(404)
        return row

    @app.route("/my-pass/<pid:rpid>")
    @require("participant")
    def pass_page(rpid):
        return render_template("pass.html", r=my_registration(rpid))

    @app.route("/my-pass/<pid:rpid>/token", methods=["POST"])
    @require("participant")
    def pass_token(rpid):
        if not allow("tok:%s" % g.user["id"], 40):
            abort(429)
        reg = my_registration(rpid)
        db = get_db()
        done = db.execute("SELECT created_at FROM checkins WHERE registration_id=?", (reg["id"],)).fetchone()
        if reg["revoked"]:
            return jsonify(state="revoked", message="Your pass was revoked. Please speak to an organizer.")
        if reg["status"] == "cancelled":
            return jsonify(state="cancelled", message="You left this session.")
        if done:
            return jsonify(state="checked_in", message="You are checked in.", at=done["created_at"])
        if reg["status"] == "waitlisted":
            return jsonify(state="waitlisted", message="You are on the waiting list. This page updates if a seat opens.")
        ttl = app.config["TOKEN_TTL"]
        tok = issue_token(db, reg, ttl)
        qr = None
        if segno is not None:
            try:
                qr = segno.make(tok, error="m").svg_data_uri(scale=6, border=2)
            except Exception:
                app.logger.warning("QR generation failed")
        return jsonify(state="ready", token=tok[:4] + "-" + tok[4:], qr=qr, expires_in=ttl,
                       message="Show this code to the volunteer.")

    @app.route("/dashboard")
    @require("volunteer", "organizer")
    def dashboard():
        return render_template("dashboard.html", data=summary(get_db()))

    @app.route("/check-in")
    @require("volunteer", "organizer")
    def kiosk():
        return render_template("kiosk.html", rows=list_sessions(get_db()))

    @app.route("/api/checkin", methods=["POST"])
    @require("volunteer", "organizer")
    def api_checkin():
        if not allow("chk:%s" % g.user["id"], 120):
            abort(429)
        body = request.get_json(silent=True) or {}
        spid = str(body.get("session", ""))[:40]
        token = str(body.get("token", ""))[:40]
        idem = str(body.get("idem", ""))
        kiosk_name = re.sub(r"[^A-Za-z0-9 _-]", "", str(body.get("kiosk", "")))[:20] or None
        if not spid or not normalize_token(token) or not IDEM_RE.match(idem):
            return jsonify(ok=False, code="bad_request", message="Choose a session and enter a code."), 400
        return jsonify(do_checkin(get_db(), g.user, spid, token, idem, kiosk_name))

    @app.route("/api/summary")
    @require()
    def api_summary():
        return jsonify(summary(get_db()))

    @app.route("/stream")
    @require()
    def stream():
        path = app.config["DATABASE"]

        def gen():
            conn = connect(path)
            last, beat, start = None, 0, time.time()
            try:
                yield "retry: 2000\n\n"
                while time.time() - start < 300:
                    v = conn.execute("SELECT COALESCE(MAX(id),0) FROM audit").fetchone()[0]
                    if v != last:
                        last = v
                        yield "data: %s\n\n" % json.dumps(summary(conn))
                        beat = time.time()
                    elif time.time() - beat > 15:
                        yield ": ping\n\n"
                        beat = time.time()
                    time.sleep(1)
            finally:
                conn.close()

        resp = Response(stream_with_context(gen()), mimetype="text/event-stream")
        resp.headers["Cache-Control"] = "no-cache"
        resp.headers["X-Accel-Buffering"] = "no"
        return resp

    # ---------------------------------------------------------- organizer
    @app.route("/organizer")
    @require("organizer")
    def organizer():
        db = get_db()
        events = db.execute("SELECT * FROM events ORDER BY id").fetchall()
        return render_template("organizer.html", rows=list_sessions(db), events=events)

    @app.route("/organizer/events", methods=["POST"])
    @require("organizer")
    def organizer_event():
        name = " ".join(request.form.get("name", "").split())[:60]
        if len(name) < 3:
            flash("Event name needs at least 3 characters.", "bad")
        else:
            db = get_db()
            with Tx(db):
                db.execute("INSERT INTO events(name,created_at) VALUES(?,?)", (name, now_s()))
                audit(db, g.user["student_id"], "create_event", "accepted", None, name, "none", "created")
            flash("Event created.", "ok")
        return redirect(url_for("organizer"))

    def read_session_form():
        title = " ".join(request.form.get("title", "").split())[:80]
        try:
            capacity = int(request.form.get("capacity", ""))
        except ValueError:
            capacity = 0
        problems = []
        if len(title) < 3:
            problems.append("Session title needs at least 3 characters.")
        if not 1 <= capacity <= 300:
            problems.append("Seats must be a number from 1 to 300.")
        return title, capacity, problems

    @app.route("/organizer/sessions", methods=["POST"])
    @require("organizer")
    def organizer_create():
        title, capacity, problems = read_session_form()
        try:
            starts = datetime.strptime(request.form.get("starts_at", ""), "%Y-%m-%dT%H:%M").strftime("%Y-%m-%d %H:%M:00")
        except ValueError:
            problems.append("Choose a start date and time.")
            starts = None
        try:
            event_id = int(request.form.get("event_id", ""))
        except ValueError:
            event_id = 0
        if problems:
            for p in problems:
                flash(p, "bad")
        elif create_session(get_db(), g.user, event_id, title, starts, capacity) is None:
            flash("Choose an event.", "bad")
        else:
            flash("Session created.", "ok")
        return redirect(url_for("organizer"))

    @app.route("/organizer/sessions/<pid:spid>")
    @require("organizer")
    def organizer_session(spid):
        db = get_db()
        rows = list_sessions(db, pid=spid)
        if not rows:
            abort(404)
        regs = db.execute(
            "SELECT r.pid AS rpid, r.code, r.status, r.revoked, u.display_name, u.student_id, k.created_at AS checked_at "
            "FROM registrations r JOIN users u ON u.id=r.user_id JOIN sessions s ON s.id=r.session_id "
            "LEFT JOIN checkins k ON k.registration_id=r.id WHERE s.pid=? ORDER BY r.created_at, r.id", (spid,)).fetchall()
        return render_template("organizer_session.html", s=rows[0], regs=regs)

    @app.route("/organizer/sessions/<pid:spid>/update", methods=["POST"])
    @require("organizer")
    def organizer_update(spid):
        title, capacity, problems = read_session_form()
        if problems:
            for p in problems:
                flash(p, "bad")
        else:
            out = update_session(get_db(), g.user, spid, title, capacity)
            if out == "not_found":
                abort(404)
            if out == "too_small":
                flash("Seats cannot be fewer than the people already registered.", "bad")
            else:
                flash("Session updated.", "ok")
        return redirect(url_for("organizer_session", spid=spid))

    @app.route("/organizer/sessions/<pid:spid>/revoke-codes", methods=["POST"])
    @require("organizer")
    def organizer_revoke_all(spid):
        n = revoke_all_codes(get_db(), g.user, spid)
        if n is None:
            abort(404)
        flash("%d unused codes revoked. Passes will show a new code on their next refresh." % n, "ok")
        return redirect(url_for("organizer_session", spid=spid))

    @app.route("/organizer/registrations/<pid:rpid>/revoke", methods=["POST"])
    @require("organizer")
    def organizer_revoke(rpid):
        row = get_db().execute("SELECT s.pid FROM registrations r JOIN sessions s ON s.id=r.session_id WHERE r.pid=?",
                               (rpid,)).fetchone()
        if not row:
            abort(404)
        out = revoke_registration(get_db(), g.user, rpid)
        flash("Pass revoked and the seat was released." if out == "revoked" else "That pass was already revoked.",
              "ok" if out == "revoked" else "warn")
        return redirect(url_for("organizer_session", spid=row["pid"]))

    @app.route("/organizer/sessions/<pid:spid>/export.csv")
    @require("organizer")
    def export_csv(spid):
        try:  # the link is signed, bound to this organizer and valid for 5 minutes
            data = signer.loads(request.args.get("sig", ""), max_age=300)
        except BadSignature:
            abort(403)
        if data.get("u") != g.user["id"] or data.get("s") != spid:
            abort(403)
        db = get_db()
        s = db.execute("SELECT * FROM sessions WHERE pid=?", (spid,)).fetchone()
        if not s:
            abort(404)
        rows = db.execute("SELECT r.code, r.status, r.revoked, k.created_at FROM registrations r "
                          "LEFT JOIN checkins k ON k.registration_id=r.id WHERE r.session_id=? ORDER BY r.code",
                          (s["id"],)).fetchall()
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["participant_code", "status", "revoked", "checked_in_at_utc"])
        for r in rows:
            w.writerow([r["code"], r["status"], r["revoked"], r["created_at"] or ""])
        audit(db, g.user["student_id"], "export_csv", "accepted", spid, "%d rows" % len(rows))
        return Response(buf.getvalue(), mimetype="text/csv",
                        headers={"Content-Disposition": "attachment; filename=checkins-%s.csv" % spid})

    @app.route("/audit-log")
    @require("organizer")
    def audit_page():
        db = get_db()
        where, args = [], []
        actor = request.args.get("actor", "").strip()[:30]
        spid = request.args.get("session", "")[:40]
        res = request.args.get("result", "")
        act = request.args.get("action", "")[:30]
        if actor:
            where.append("a.actor=?")
            args.append(actor)
        if spid:
            where.append("a.session_pid=?")
            args.append(spid)
        if res in ("accepted", "rejected", "ignored"):
            where.append("a.result LIKE ?")
            args.append(res + "%")
        if act:
            where.append("a.action LIKE ?")
            args.append(act + "%")
        sql = ("SELECT a.*, s.title FROM audit a LEFT JOIN sessions s ON s.pid=a.session_pid" +
               (" WHERE " + " AND ".join(where) if where else "") + " ORDER BY a.id DESC LIMIT 200")
        rows = db.execute(sql, args).fetchall()
        actions = [r[0].split(" @")[0] for r in db.execute("SELECT DISTINCT action FROM audit ORDER BY action")]
        return render_template("audit.html", rows=rows, sessions=list_sessions(db),
                               actions=sorted(set(actions)), f={"actor": actor, "session": spid, "result": res, "action": act})

    # ------------------------------------------------------ extra features
    def demo_allowed():
        return app.config["DEMO_LOGIN"] and request.remote_addr == "127.0.0.1"

    app.jinja_env.globals["demo_allowed"] = demo_allowed
    app.jinja_env.globals["announcement"] = lambda: latest_announcement(get_db())

    @app.route("/demo-login", methods=["POST"])
    def demo_login():
        if not demo_allowed():
            abort(404)
        sid = request.form.get("student_id", "")
        if sid not in ("org01", "vol01", "stu01"):
            abort(404)
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE student_id=?", (sid,)).fetchone()
        if not user:
            flash("Demo account not found. Run seed.py first.", "bad")
            return redirect(url_for("login"))
        start_session(user)
        audit(db, sid, "login", "accepted: demo", None, None, "logged_out", "logged_in")
        return redirect(url_for("sessions" if user["role"] == "participant" else "dashboard"))

    @app.route("/api/sessions/<pid:spid>/seats")
    @require("volunteer", "organizer")
    def api_seats(spid):
        db = get_db()
        s = db.execute("SELECT * FROM sessions WHERE pid=?", (spid,)).fetchone()
        if not s:
            abort(404)
        inside = db.execute("SELECT COUNT(*) FROM checkins WHERE session_id=?", (s["id"],)).fetchone()[0]
        booked = db.execute("SELECT COUNT(*) FROM registrations WHERE session_id=? AND status='registered'",
                            (s["id"],)).fetchone()[0]
        return jsonify(title=s["title"], capacity=s["capacity"], booked=booked, checked_in=inside)

    # ---- no-code check-in: staff pick the person from the roster ----
    @app.route("/api/sessions/<pid:spid>/roster")
    @require("volunteer", "organizer")
    def api_roster(spid):
        rows = get_db().execute(
            "SELECT r.pid AS rpid, u.display_name AS name, u.student_id AS sid, "
            "(SELECT 1 FROM checkins k WHERE k.registration_id=r.id) AS done "
            "FROM registrations r JOIN sessions s ON s.id=r.session_id JOIN users u ON u.id=r.user_id "
            "WHERE s.pid=? AND r.status='registered' AND r.revoked=0 ORDER BY u.display_name", (spid,)).fetchall()
        return jsonify(people=[{"rpid": r["rpid"], "name": r["name"], "sid": r["sid"], "done": bool(r["done"])} for r in rows])

    @app.route("/api/checkin/manual", methods=["POST"])
    @require("volunteer", "organizer")
    def api_checkin_manual():
        if not allow("man:%s" % g.user["id"], 120):
            abort(429)
        rpid = str((request.get_json(silent=True) or {}).get("reg", ""))[:40]
        db = get_db()
        actor = g.user["student_id"]
        with Tx(db):
            row = db.execute(
                "SELECT r.id AS rid, r.status, r.revoked, r.code, s.id AS sid, s.pid AS spid, s.capacity, u.display_name "
                "FROM registrations r JOIN sessions s ON s.id=r.session_id JOIN users u ON u.id=r.user_id "
                "WHERE r.pid=?", (rpid,)).fetchone()
            if not row:
                return jsonify(ok=False, code="invalid_code", message="Person not found.")
            name = row["display_name"]

            def res(code, msg, ok=False):
                audit(db, actor, "checkin manual", "accepted" if code == "accepted" else "rejected: " + code,
                      row["spid"], row["code"], None, None)
                return jsonify(ok=ok, code=code, message=msg, name=name)
            if row["revoked"] or row["status"] != "registered":
                return res("not_registered", "This person is not registered or the pass was revoked.")
            if db.execute("SELECT 1 FROM checkins WHERE registration_id=?", (row["rid"],)).fetchone():
                return res("duplicate", "Already checked in.", True)
            if db.execute("SELECT COUNT(*) FROM checkins WHERE session_id=?", (row["sid"],)).fetchone()[0] >= row["capacity"]:
                return res("session_full", "This session is full.")
            db.execute("INSERT INTO checkins(registration_id,session_id,volunteer_id,kiosk,created_at) VALUES(?,?,?,?,?)",
                       (row["rid"], row["sid"], g.user["id"], "manual", now_s()))
            return res("accepted", "Checked in.", True)

    @app.route("/api/activity")
    @require("volunteer", "organizer")
    def api_activity():
        rows = get_db().execute(
            "SELECT a.ts, a.actor, a.action, a.result, s.title FROM audit a "
            "LEFT JOIN sessions s ON s.pid=a.session_pid WHERE a.action!='login' ORDER BY a.id DESC LIMIT 12").fetchall()
        return jsonify([{k: r[k] for k in r.keys()} for r in rows])

    @app.route("/organizer/announcements", methods=["POST"])
    @require("organizer")
    def organizer_announce():
        message = " ".join(request.form.get("message", "").split())[:140]
        db = get_db()
        with Tx(db):
            db.execute("INSERT INTO announcements(message,created_at) VALUES(?,?)", (message, now_s()))
            audit(db, g.user["student_id"], "announce", "accepted", None, message or "(cleared)", None, "published")
        flash("Announcement published." if message else "Announcement cleared.", "ok")
        return redirect(url_for("organizer"))

    def attended(rpid):
        r = my_registration(rpid)
        k = get_db().execute("SELECT created_at FROM checkins WHERE registration_id=?", (r["id"],)).fetchone()
        return r, (k["created_at"] if k else None)

    @app.route("/my-pass/<pid:rpid>/certificate")
    @require("participant")
    def certificate(rpid):
        r, at = attended(rpid)
        if not at:
            flash("The certificate opens after you are checked in.", "warn")
            return redirect(url_for("pass_page", rpid=rpid))
        return render_template("certificate.html", r=r, at=at)

    @app.route("/my-pass/<pid:rpid>/feedback", methods=["POST"])
    @require("participant")
    def feedback(rpid):
        r, at = attended(rpid)
        stars = request.form.get("stars", "")
        if not at or stars not in ("1", "2", "3", "4", "5"):
            flash("You can rate a session after check-in.", "warn")
        else:
            db = get_db()
            with Tx(db):
                db.execute("INSERT OR REPLACE INTO feedback(registration_id,stars,created_at) VALUES(?,?,?)",
                           (r["id"], int(stars), now_s()))
                audit(db, g.user["student_id"], "feedback", "accepted", r["spid"], r["code"], None, stars + " stars")
            flash("Thank you for your rating.", "ok")
        return redirect(url_for("pass_page", rpid=rpid))

    @app.route("/my-pass/<pid:rpid>/calendar.ics")
    @require("participant")
    def calendar_file(rpid):
        r = my_registration(rpid)
        start = parse(r["starts_at"])
        stamp = "%Y%m%dT%H%M%S"
        title = r["title"].replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;")
        body = "\r\n".join([
            "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//EventSync//EN", "BEGIN:VEVENT",
            "UID:%s@eventsync" % r["pid"], "DTSTAMP:%sZ" % utcnow().strftime(stamp),
            "DTSTART:%s" % start.strftime(stamp), "DTEND:%s" % (start + timedelta(hours=1)).strftime(stamp),
            "SUMMARY:%s" % title, "END:VEVENT", "END:VCALENDAR", ""])
        return Response(body, mimetype="text/calendar",
                        headers={"Content-Disposition": "attachment; filename=session.ics"})

    @app.route("/profile", methods=["GET", "POST"])
    @require()
    def profile():
        db = get_db()
        if request.method == "POST":
            if not allow("pw:%s" % g.user["id"], 5):
                abort(429)
            old = request.form.get("old_password", "")
            new = request.form.get("new_password", "")
            row = db.execute("SELECT pw_hash FROM users WHERE id=?", (g.user["id"],)).fetchone()
            if not check_password_hash(row["pw_hash"], old):
                flash("Current password is wrong.", "bad")
            elif len(new) < 8 or not re.search(r"[A-Za-z]", new) or not re.search(r"\d", new):
                flash("Password needs 8 or more characters with a letter and a number.", "bad")
            else:
                db.execute("UPDATE users SET pw_hash=? WHERE id=?", (hash_pw(new), g.user["id"]))
                audit(db, g.user["student_id"], "change_password", "accepted")
                flash("Password changed.", "ok")
            return redirect(url_for("profile"))
        stats = db.execute(
            "SELECT COUNT(*) AS joined, COUNT(k.id) AS attended FROM registrations r "
            "LEFT JOIN checkins k ON k.registration_id=r.id WHERE r.user_id=? AND r.status!='cancelled'",
            (g.user["id"],)).fetchone()
        return render_template("profile.html", stats=stats)

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "5000")),
                    threaded=True, debug=False)

from urllib.parse import urlparse

app.config.update(
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)

@app.after_request
def secure_headers(r):
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["X-Frame-Options"] = "DENY"
    r.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    r.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return r

def safe_next(u):
    return u if u and u.startswith("/") and not u.startswith("//") and "\\" not in u else "/"
