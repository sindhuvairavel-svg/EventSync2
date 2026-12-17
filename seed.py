"""Demo data. python seed.py [--reset] | python seed.py --add volunteer vol03 "Volunteer Three" """
import os
import secrets
import sys
from datetime import timedelta

import app as es

INST = os.path.join(es.BASE_DIR, "instance")
CREDS = os.path.join(INST, "demo_credentials.txt")


def password():
    return "Ev" + secrets.token_hex(4) + "7a"


def seed(path):
    es.init_db(path)
    db = es.connect(path)
    if db.execute("SELECT 1 FROM users").fetchone():
        db.close()
        return []
    lines, ids = [], {}
    people = [("org01", "Organizer One", "organizer"), ("vol01", "Volunteer One", "volunteer"),
              ("vol02", "Volunteer Two", "volunteer")]
    names = ["Anu", "Bala", "Charu", "Dinesh", "Esha", "Farook", "Gowri", "Hari", "Indu", "Jeeva",
             "Kavi", "Latha", "Mani", "Nila", "Oviya", "Prem", "Ravi", "Sara", "Tamil", "Uma"]
    people += [("stu%02d" % (i + 1), n + " Demo", "participant") for i, n in enumerate(names)]
    for sid, name, role in people:
        pw = password()
        ids[sid] = es.create_user(db, sid, name, pw, role)
        lines.append("%s  %s  (%s)" % (sid, pw, role))
    db.execute("INSERT INTO events(name,created_at) VALUES(?,?)", ("Tech Workshop Day", es.now_s()))
    org, vol = ids["org01"], ids["vol01"]
    plan = [("Flask Basics", 30, 18, 12), ("3D Web Design", 24, 16, 9), ("Cyber Safety", 20, 14, 11),
            ("Git and GitHub", 40, 10, 4), ("Database Design", 12, 8, 3)]
    start = es.utcnow().replace(hour=10, minute=0, second=0) + timedelta(days=1)
    for i, (title, cap, joined, present) in enumerate(plan):
        spid = es.create_session(db, org, 1, title, es.fmt(start + timedelta(hours=i)), cap)
        for n in range(joined):
            user = ids["stu%02d" % ((n + i * 3) % 20 + 1)]
            _status, reg = es.join_session(db, user, spid)
            if n < present:
                token = es.issue_token(db, reg, 600)
                es.do_checkin(db, vol, spid, token, secrets.token_hex(8), "Seed")
    db.close()
    return lines


def main(argv):
    os.makedirs(INST, exist_ok=True)
    path = os.environ.get("DATABASE", os.path.join(INST, "eventsync.db"))
    if "--add" in argv:
        role, sid, name = argv[argv.index("--add") + 1:][:3]
        es.init_db(path)
        db, pw = es.connect(path), password()
        es.create_user(db, sid, name, pw, role)
        db.close()
        print("Created %s with password %s" % (sid, pw))
        return
    if "--reset" in argv:
        for ext in ("", "-wal", "-shm"):
            if os.path.exists(path + ext):
                os.remove(path + ext)
    lines = seed(path)
    if lines:
        with open(CREDS, "w") as fh:
            fh.write("\n".join(lines) + "\n")
        print("Demo data created. Logins are in instance" + os.sep + "demo_credentials.txt")


if __name__ == "__main__":
    es.load_env()
    main(sys.argv[1:])
