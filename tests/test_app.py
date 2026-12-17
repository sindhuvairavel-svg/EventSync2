import os
import secrets
import shutil
import tempfile
import threading
import unittest

import app as es
import seed


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        path = os.path.join(self.dir, "t.db")
        seed.seed(path)
        self.app = es.create_app({"TESTING": True, "DATABASE": path, "RATE_LIMIT": False})
        self.db = es.connect(path)
        self.spid = self.db.execute("SELECT pid FROM sessions WHERE title='Git and GitHub'").fetchone()[0]

    def tearDown(self):
        self.db.close()
        shutil.rmtree(self.dir, ignore_errors=True)

    def user(self, sid):
        return self.db.execute("SELECT * FROM users WHERE student_id=?", (sid,)).fetchone()

    def client(self, sid=None):
        c = self.app.test_client()
        if sid:
            c.get("/login")
            self.post(c, "/demo-login", student_id=sid)
        return c

    def post(self, c, url, **data):
        with c.session_transaction() as s:
            data["csrf_token"] = s.get("csrf", "")
        return c.post(url, data=data)

    def token(self, sid="stu20", ttl=45):
        _s, reg = es.join_session(self.db, self.user(sid), self.spid)
        return es.issue_token(self.db, reg, ttl), reg

    def check(self, token, spid=None, key=None):
        return es.do_checkin(self.db, self.user("vol01"), spid or self.spid, token, key or secrets.token_hex(8), "K")


class Rules(Base):
    def test_double_scan_counts_once(self):
        t, _r = self.token()
        self.assertEqual(self.check(t)["code"], "accepted")
        self.assertEqual(self.check(t)["code"], "duplicate")

    def test_expired(self):
        t, _r = self.token(ttl=-20)
        self.assertEqual(self.check(t)["code"], "expired")

    def test_invalid_and_wrong_session(self):
        t, _r = self.token()
        self.assertEqual(self.check(t, spid="nothing-here1")["code"], "invalid_session")
        other = self.db.execute("SELECT pid FROM sessions WHERE pid!=?", (self.spid,)).fetchone()[0]
        self.assertEqual(self.check(t, spid=other)["code"], "wrong_session")

    def test_revoked(self):
        t, reg = self.token()
        es.revoke_registration(self.db, self.user("org01"), reg["pid"])
        self.assertEqual(self.check(t)["code"], "revoked")

    def test_full_session_waitlists(self):
        spid = es.create_session(self.db, self.user("org01"), 1, "Tiny", "2027-01-01 10:00:00", 1)
        self.assertEqual(es.join_session(self.db, self.user("stu01"), spid)[0], "registered")
        self.assertEqual(es.join_session(self.db, self.user("stu02"), spid)[0], "waitlisted")

    def test_same_key_replays(self):
        t, _r = self.token()
        self.check(t, key="abcdefgh1234")
        self.assertTrue(self.check(t, key="abcdefgh1234")["replayed"])

    def test_ten_kiosks_at_once(self):
        t, reg = self.token()
        out = []

        def run():
            db = es.connect(self.app.config["DATABASE"])
            user = db.execute("SELECT * FROM users WHERE student_id='vol01'").fetchone()
            out.append(es.do_checkin(db, user, self.spid, t, secrets.token_hex(8), "K")["code"])
            db.close()

        threads = [threading.Thread(target=run) for _ in range(10)]
        for x in threads:
            x.start()
        for x in threads:
            x.join()
        self.assertEqual(out.count("accepted"), 1)
        self.assertEqual(out.count("duplicate"), 9)


class Web(Base):
    def test_permissions(self):
        c = self.client("stu01")
        for url in ("/dashboard", "/check-in", "/organizer", "/audit-log", "/api/activity"):
            self.assertEqual(c.get(url).status_code, 403, url)
        self.assertEqual(self.client().get("/dashboard").status_code, 302)

    def test_csrf_required(self):
        self.assertEqual(self.client("org01").post("/organizer/announcements", data={}).status_code, 400)

    def test_demo_login_off_or_remote(self):
        c = self.client()
        c.get("/login")
        self.app.config["DEMO_LOGIN"] = False
        self.assertEqual(self.post(c, "/demo-login", student_id="org01").status_code, 404)

    def test_login_lock(self):
        c = self.client()
        c.get("/login")
        for _ in range(5):
            self.post(c, "/login", student_id="org01", password="wrong")
        self.assertIsNotNone(self.user("org01")["locked_until"])

    def test_every_page_opens(self):
        org = self.client("org01")
        urls = ["/", "/dashboard", "/check-in", "/organizer", "/audit-log", "/sessions", "/profile",
                "/sessions/" + self.spid, "/organizer/sessions/" + self.spid,
                "/api/sessions/%s/seats" % self.spid, "/api/activity", "/api/summary"]
        for url in urls:
            self.assertEqual(org.get(url).status_code, 200, url)
        stu = self.client("stu01")
        rpid = self.db.execute("SELECT r.pid FROM registrations r JOIN checkins k ON k.registration_id=r.id "
                               "WHERE r.user_id=?", (self.user("stu01")["id"],)).fetchone()[0]
        for tail in ("", "/certificate", "/calendar.ics"):
            self.assertEqual(stu.get("/my-pass/" + rpid + tail).status_code, 200, tail)
        self.assertEqual(stu.get("/my-pass").status_code, 200)
        self.assertEqual(self.post(stu, "/my-pass/%s/feedback" % rpid, stars="5").status_code, 302)
        self.assertEqual(self.client().get("/register").status_code, 200)
