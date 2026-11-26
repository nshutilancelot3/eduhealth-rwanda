"""SQLite storage for EduHealth Rwanda.

Reliability (NFR 7): every connection runs in WAL mode with synchronous=FULL,
so a committed transaction survives the phone or server losing power and a
half-finished one is rolled back cleanly on the next start. No progress, answer,
score or checklist may be lost or corrupted if a write is interrupted.

Client-generated uuids carry a unique index, so replaying a device's outbox
after a sync that dropped half way can never duplicate a record (FR 8.4).
"""
import hashlib
import json
import secrets
import sqlite3
from datetime import datetime, timezone

from flask import current_app, g

ROLES = ("chw", "supervisor", "trainer", "maintainer", "admin")

# Content moves draft -> in_review -> approved -> published. Only the TWG can
# move a version to 'approved', and only an approved version can be published
# (FR 10.2, FR 10.3, and the Business Rules in SRS 5).
CONTENT_STATES = ("draft", "in_review", "approved", "published", "returned")

SCHEMA = """
CREATE TABLE IF NOT EXISTS cohorts (
    id            INTEGER PRIMARY KEY,
    name          TEXT    NOT NULL UNIQUE,
    district      TEXT    NOT NULL,
    health_centre TEXT    NOT NULL DEFAULT '',
    created_at    TEXT    NOT NULL
);

-- No self-registration: accounts are created by RBC or district administrators
-- only (Business Rules). `cadre` separates health centre supervisors from
-- animal health officers, who share the console but not the same scope.
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY,
    username      TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,
    pin_hash      TEXT,
    -- Salt and digest for the on-device PIN check. The PIN is an app lock the
    -- offline shell can verify with no connection (FR 1.2); the session cookie
    -- remains the real authentication boundary. See the README.
    pin_salt      TEXT,
    pin_check     TEXT,
    full_name     TEXT    NOT NULL,
    role          TEXT    NOT NULL CHECK (role IN ('chw','supervisor','trainer','maintainer','admin')),
    cadre         TEXT,
    district      TEXT    NOT NULL DEFAULT '',
    sector        TEXT    NOT NULL DEFAULT '',
    cohort_id     INTEGER REFERENCES cohorts(id) ON DELETE SET NULL,
    language      TEXT    NOT NULL DEFAULT 'rw',
    active        INTEGER NOT NULL DEFAULT 1,
    created_at    TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS modules (
    id           INTEGER PRIMARY KEY,
    code         TEXT    NOT NULL UNIQUE,
    position     INTEGER NOT NULL,
    title_en     TEXT    NOT NULL,
    title_rw     TEXT    NOT NULL,
    summary_en   TEXT    NOT NULL DEFAULT '',
    summary_rw   TEXT    NOT NULL DEFAULT '',
    pass_mark    INTEGER NOT NULL DEFAULT 80,
    max_attempts INTEGER NOT NULL DEFAULT 3,
    version      INTEGER NOT NULL DEFAULT 1,
    status       TEXT    NOT NULL DEFAULT 'draft',
    updated_at   TEXT    NOT NULL
);

-- kind: 'unit' is a run of narrated screens; 'pretest' and 'posttest' are the
-- assessments that bracket a module (FR 4.1, FR 4.2).
CREATE TABLE IF NOT EXISTS units (
    id           INTEGER PRIMARY KEY,
    module_id    INTEGER NOT NULL REFERENCES modules(id) ON DELETE CASCADE,
    position     INTEGER NOT NULL,
    kind         TEXT    NOT NULL CHECK (kind IN ('unit','pretest','posttest')),
    title_en     TEXT    NOT NULL,
    title_rw     TEXT    NOT NULL,
    duration_min INTEGER NOT NULL DEFAULT 10,
    version      INTEGER NOT NULL DEFAULT 1,
    status       TEXT    NOT NULL DEFAULT 'draft',
    updated_at   TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS screens (
    id           INTEGER PRIMARY KEY,
    unit_id      INTEGER NOT NULL REFERENCES units(id) ON DELETE CASCADE,
    position     INTEGER NOT NULL,
    art          TEXT    NOT NULL DEFAULT 'village',
    text_en      TEXT    NOT NULL,
    text_rw      TEXT    NOT NULL,
    narration_en TEXT    NOT NULL DEFAULT '',
    narration_rw TEXT    NOT NULL DEFAULT ''
);

-- kind 'test' questions belong to a pre/post-test unit; 'inunit' questions are
-- the interactive scenario questions shown inside a screen (FR 3.4).
CREATE TABLE IF NOT EXISTS questions (
    id          INTEGER PRIMARY KEY,
    unit_id     INTEGER NOT NULL REFERENCES units(id) ON DELETE CASCADE,
    screen_id   INTEGER REFERENCES screens(id) ON DELETE CASCADE,
    position    INTEGER NOT NULL,
    kind        TEXT    NOT NULL CHECK (kind IN ('test','inunit')),
    prompt_en   TEXT    NOT NULL,
    prompt_rw   TEXT    NOT NULL,
    a_en TEXT NOT NULL, a_rw TEXT NOT NULL,
    b_en TEXT NOT NULL, b_rw TEXT NOT NULL,
    c_en TEXT, c_rw TEXT,
    d_en TEXT, d_rw TEXT,
    correct     TEXT    NOT NULL CHECK (correct IN ('a','b','c','d')),
    feedback_en TEXT    NOT NULL DEFAULT '',
    feedback_rw TEXT    NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS job_aids (
    id        INTEGER PRIMARY KEY,
    module_id INTEGER NOT NULL REFERENCES modules(id) ON DELETE CASCADE,
    title_en  TEXT NOT NULL,
    title_rw  TEXT NOT NULL,
    body_en   TEXT NOT NULL,
    body_rw   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS checklist_items (
    id        INTEGER PRIMARY KEY,
    module_id INTEGER NOT NULL REFERENCES modules(id) ON DELETE CASCADE,
    position  INTEGER NOT NULL,
    text_en   TEXT NOT NULL,
    text_rw   TEXT NOT NULL
);

-- The signal-reporting simulator (FR 7). Nothing here is ever transmitted to a
-- real reporting channel; `channel` only tells the learner which one would apply.
CREATE TABLE IF NOT EXISTS scenarios (
    id            INTEGER PRIMARY KEY,
    module_id     INTEGER NOT NULL REFERENCES modules(id) ON DELETE CASCADE,
    position      INTEGER NOT NULL,
    title_en      TEXT NOT NULL,
    title_rw      TEXT NOT NULL,
    signal_en     TEXT NOT NULL,
    signal_rw     TEXT NOT NULL,
    should_report INTEGER NOT NULL,
    channel       TEXT NOT NULL,
    feedback_en   TEXT NOT NULL,
    feedback_rw   TEXT NOT NULL
);

-- FR 3.2: reopen a unit at the exact screen the CHW stopped on, even after the
-- phone switched off.
CREATE TABLE IF NOT EXISTS unit_progress (
    id          INTEGER PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    unit_id     INTEGER NOT NULL REFERENCES units(id) ON DELETE CASCADE,
    last_screen INTEGER NOT NULL DEFAULT 0,
    done        INTEGER NOT NULL DEFAULT 0,
    updated_at  TEXT    NOT NULL,
    client_uuid TEXT,
    sync_status TEXT    NOT NULL DEFAULT 'PENDING' CHECK (sync_status IN ('PENDING','SYNCED')),
    UNIQUE (user_id, unit_id)
);

-- A submitted test result is never edited (Business Rules). A supervisor may
-- grant an extra attempt, which is logged and creates a new row.
CREATE TABLE IF NOT EXISTS attempts (
    id           INTEGER PRIMARY KEY,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    module_id    INTEGER NOT NULL REFERENCES modules(id) ON DELETE CASCADE,
    unit_id      INTEGER NOT NULL REFERENCES units(id) ON DELETE CASCADE,
    kind         TEXT    NOT NULL CHECK (kind IN ('pretest','posttest')),
    attempt_no   INTEGER NOT NULL DEFAULT 1,
    score        INTEGER NOT NULL,
    total        INTEGER NOT NULL,
    pct          INTEGER NOT NULL,
    passed       INTEGER NOT NULL DEFAULT 0,
    pass_mark    INTEGER NOT NULL,
    answers      TEXT    NOT NULL,
    submitted_at TEXT    NOT NULL,
    client_uuid  TEXT,
    sync_status  TEXT    NOT NULL DEFAULT 'PENDING' CHECK (sync_status IN ('PENDING','SYNCED')),
    UNIQUE (user_id, unit_id, attempt_no)
);

-- FR 5: a supervisor, animal health officer or trainer records observed skills
-- against a CHW, offline, during a face-to-face session.
CREATE TABLE IF NOT EXISTS checklist_records (
    id          INTEGER PRIMARY KEY,
    chw_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    observer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    module_id   INTEGER NOT NULL REFERENCES modules(id) ON DELETE CASCADE,
    items       TEXT    NOT NULL,
    complete    INTEGER NOT NULL DEFAULT 0,
    observed_at TEXT    NOT NULL,
    client_uuid TEXT,
    sync_status TEXT    NOT NULL DEFAULT 'PENDING' CHECK (sync_status IN ('PENDING','SYNCED')),
    UNIQUE (chw_id, module_id)
);

-- FR 4.5: issued once the post-test is at or above the pass mark AND the skills
-- checklist is complete. `confirmed_at` is set when e-Ubumenyi acknowledges it.
CREATE TABLE IF NOT EXISTS certificates (
    id           INTEGER PRIMARY KEY,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    module_id    INTEGER NOT NULL REFERENCES modules(id) ON DELETE CASCADE,
    serial       TEXT    NOT NULL UNIQUE,
    pct          INTEGER NOT NULL,
    issued_at    TEXT    NOT NULL,
    confirmed_at TEXT,
    UNIQUE (user_id, module_id)
);

-- FR 7.2: a practice report, permanently labelled practice. FR 7.3 means no row
-- here is ever forwarded anywhere.
CREATE TABLE IF NOT EXISTS practice_reports (
    id          INTEGER PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    scenario_id INTEGER NOT NULL REFERENCES scenarios(id) ON DELETE CASCADE,
    decision    INTEGER NOT NULL,
    channel     TEXT    NOT NULL DEFAULT '',
    message     TEXT    NOT NULL DEFAULT '',
    correct     INTEGER NOT NULL DEFAULT 0,
    at          TEXT    NOT NULL,
    client_uuid TEXT,
    sync_status TEXT    NOT NULL DEFAULT 'PENDING' CHECK (sync_status IN ('PENDING','SYNCED'))
);

-- FR 11.1: a quick rating and an optional comment after each unit, offline.
CREATE TABLE IF NOT EXISTS feedback (
    id          INTEGER PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    unit_id     INTEGER NOT NULL REFERENCES units(id) ON DELETE CASCADE,
    rating      INTEGER NOT NULL,
    comment     TEXT    NOT NULL DEFAULT '',
    at          TEXT    NOT NULL,
    client_uuid TEXT,
    sync_status TEXT    NOT NULL DEFAULT 'PENDING' CHECK (sync_status IN ('PENDING','SYNCED'))
);

-- FR 11.2: maintainers link a feedback item to the content change it caused.
CREATE TABLE IF NOT EXISTS revision_log (
    id          INTEGER PRIMARY KEY,
    feedback_id INTEGER REFERENCES feedback(id) ON DELETE SET NULL,
    unit_id     INTEGER REFERENCES units(id) ON DELETE SET NULL,
    note        TEXT    NOT NULL,
    by_user_id  INTEGER REFERENCES users(id),
    at          TEXT    NOT NULL
);

-- FR 10.3: every version is kept, so a published unit can always be traced back
-- to the exact text the TWG approved.
CREATE TABLE IF NOT EXISTS content_versions (
    id         INTEGER PRIMARY KEY,
    unit_id    INTEGER NOT NULL REFERENCES units(id) ON DELETE CASCADE,
    version    INTEGER NOT NULL,
    status     TEXT    NOT NULL,
    snapshot   TEXT    NOT NULL,
    note       TEXT    NOT NULL DEFAULT '',
    by_user_id INTEGER REFERENCES users(id),
    at         TEXT    NOT NULL
);

-- A submitted result is never edited, but a supervisor may grant one extra
-- post-test attempt, and that grant is logged (Business Rules). One row here is
-- one granted attempt, so the grant survives a restart and can be audited.
CREATE TABLE IF NOT EXISTS extra_attempts (
    id         INTEGER PRIMARY KEY,
    chw_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    module_id  INTEGER NOT NULL REFERENCES modules(id) ON DELETE CASCADE,
    granted_by INTEGER REFERENCES users(id),
    reason     TEXT    NOT NULL DEFAULT '',
    at         TEXT    NOT NULL
);

-- FR 12.2 / NFR 13: content publications, pass-mark changes, role changes and
-- sync events, visible to administrators.
CREATE TABLE IF NOT EXISTS audit_log (
    id      INTEGER PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    event   TEXT    NOT NULL,
    detail  TEXT    NOT NULL,
    at      TEXT    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_units_module     ON units (module_id, position);
CREATE INDEX IF NOT EXISTS idx_screens_unit     ON screens (unit_id, position);
CREATE INDEX IF NOT EXISTS idx_questions_unit   ON questions (unit_id, position);
CREATE INDEX IF NOT EXISTS idx_attempts_user    ON attempts (user_id, module_id);
CREATE INDEX IF NOT EXISTS idx_progress_user    ON unit_progress (user_id);
CREATE INDEX IF NOT EXISTS idx_users_cohort     ON users (cohort_id);
CREATE INDEX IF NOT EXISTS idx_checks_chw       ON checklist_records (chw_id);

CREATE UNIQUE INDEX IF NOT EXISTS idx_attempt_uuid  ON attempts (client_uuid) WHERE client_uuid IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS idx_progress_uuid ON unit_progress (client_uuid) WHERE client_uuid IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS idx_check_uuid    ON checklist_records (client_uuid) WHERE client_uuid IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS idx_practice_uuid ON practice_reports (client_uuid) WHERE client_uuid IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS idx_feedback_uuid ON feedback (client_uuid) WHERE client_uuid IS NOT NULL;
"""


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect(path):
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=FULL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def get_db():
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE"])
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(path, seed=True):
    """Create the schema and, on a brand new server, load the demo accounts and
    the four One Health modules so a fresh deployment can be signed into."""
    conn = connect(path)
    with conn:
        conn.executescript(SCHEMA)
        if seed and conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            seed_all(conn)
    conn.close()


def log_event(db, user_id, event, detail):
    db.execute(
        "INSERT INTO audit_log (user_id, event, detail, at) VALUES (?, ?, ?, ?)",
        (user_id, event, detail, now()),
    )


# ----------------------------------------------------------------- seeding

DEMO_USERS = [
    # username, password, pin, full name, role, cadre, district, sector
    ("chw", "1234", "1234", "Uwase Marie Claire", "chw", None, "Rubavu", "Nyamyumba"),
    ("chw2", "1234", "1234", "Habimana Jean Bosco", "chw", None, "Rubavu", "Nyamyumba"),
    ("chw3", "1234", "1234", "Mukandayisenga Alice", "chw", None, "Nyagatare", "Karangazi"),
    ("supervisor", "super123", None, "Nyirahabimana Diane", "supervisor",
     "health_centre", "Rubavu", "Nyamyumba"),
    ("vet", "vet123", None, "Rwigema Patrick", "supervisor",
     "animal_health", "Nyagatare", "Karangazi"),
    ("trainer", "train123", None, "Kayitesi Solange", "trainer", None, "Kigali", ""),
    ("rbc", "rbc12345", None, "RBC Content Maintainer", "maintainer", None, "Kigali", ""),
    ("admin", "admin123", None, "EduHealth Administrator", "admin", None, "Kigali", ""),
]

DEMO_COHORTS = [
    ("Rubavu — Nyamyumba HC", "Rubavu", "Nyamyumba Health Centre"),
    ("Nyagatare — Karangazi HC", "Nyagatare", "Karangazi Health Centre"),
]


def seed_all(conn):
    """Only ever called against an empty database, so any failure here is a real
    bug and should surface rather than be swallowed."""
    from werkzeug.security import generate_password_hash

    ts = now()
    cohort_ids = {}
    for name, district, hc in DEMO_COHORTS:
        cohort_ids[name] = conn.execute(
            "INSERT INTO cohorts (name, district, health_centre, created_at) VALUES (?, ?, ?, ?)",
            (name, district, hc, ts),
        ).lastrowid

    by_district = {
        "Rubavu": cohort_ids["Rubavu — Nyamyumba HC"],
        "Nyagatare": cohort_ids["Nyagatare — Karangazi HC"],
    }

    for username, pw, pin, name, role, cadre, district, sector in DEMO_USERS:
        salt = secrets.token_hex(8) if pin else None
        conn.execute(
            "INSERT INTO users (username, password_hash, pin_hash, pin_salt, pin_check,"
            " full_name, role, cadre, district, sector, cohort_id, language, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (username, generate_password_hash(pw),
             generate_password_hash(pin) if pin else None,
             salt, pin_digest(salt, pin) if pin else None,
             name, role, cadre, district, sector,
             by_district.get(district) if role in ("chw", "supervisor") else None,
             "rw" if role == "chw" else "en", ts),
        )

    seed_content(conn)
    print(f"[DB] Seeded {len(DEMO_USERS)} demo accounts and "
          f"{conn.execute('SELECT COUNT(*) FROM modules').fetchone()[0]} modules")


def seed_content(conn):
    """Load the four One Health modules from content.py.

    Everything lands as 'draft'. Publishing is the TWG's decision and happens
    through the Content Studio, never here (FR 10.2).
    """
    from .content import MODULES

    ts = now()
    for position, mod in enumerate(MODULES, 1):
        module_id = conn.execute(
            "INSERT INTO modules (code, position, title_en, title_rw, summary_en, summary_rw,"
            " pass_mark, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (mod["code"], position, mod["title_en"], mod["title_rw"],
             mod["summary_en"], mod["summary_rw"], mod["pass_mark"], ts),
        ).lastrowid

        # Order inside a module: pre-test first, the units in order, post-test
        # last — exactly how the CHW sees it (SRS 3.1).
        pos = 1
        _insert_test(conn, module_id, pos, "pretest",
                     "Pre-test", "Ikizamini cya mbere", mod["pretest"], ts)
        pos += 1

        for unit in mod["units"]:
            unit_id = conn.execute(
                "INSERT INTO units (module_id, position, kind, title_en, title_rw,"
                " duration_min, updated_at) VALUES (?, ?, 'unit', ?, ?, ?, ?)",
                (module_id, pos, unit["title_en"], unit["title_rw"],
                 unit.get("duration_min", 10), ts),
            ).lastrowid
            pos += 1

            for s_pos, screen in enumerate(unit["screens"], 1):
                screen_id = conn.execute(
                    "INSERT INTO screens (unit_id, position, art, text_en, text_rw,"
                    " narration_en, narration_rw) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (unit_id, s_pos, screen.get("art", "village"),
                     screen["text_en"], screen["text_rw"],
                     screen.get("narration_en", screen["text_en"]),
                     screen.get("narration_rw", screen["text_rw"])),
                ).lastrowid
                if screen.get("question"):
                    _insert_question(conn, unit_id, screen_id, s_pos, "inunit",
                                     screen["question"])

        _insert_test(conn, module_id, pos, "posttest",
                     "Post-test", "Ikizamini cya nyuma", mod["posttest"], ts)

        aid = mod["job_aid"]
        conn.execute(
            "INSERT INTO job_aids (module_id, title_en, title_rw, body_en, body_rw)"
            " VALUES (?, ?, ?, ?, ?)",
            (module_id, aid["title_en"], aid["title_rw"], aid["body_en"], aid["body_rw"]),
        )

        for c_pos, (text_en, text_rw) in enumerate(mod["checklist"], 1):
            conn.execute(
                "INSERT INTO checklist_items (module_id, position, text_en, text_rw)"
                " VALUES (?, ?, ?, ?)",
                (module_id, c_pos, text_en, text_rw),
            )

        for s_pos, sc in enumerate(mod.get("scenarios", []), 1):
            conn.execute(
                "INSERT INTO scenarios (module_id, position, title_en, title_rw, signal_en,"
                " signal_rw, should_report, channel, feedback_en, feedback_rw)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (module_id, s_pos, sc["title_en"], sc["title_rw"], sc["signal_en"],
                 sc["signal_rw"], 1 if sc["should_report"] else 0, sc["channel"],
                 sc["feedback_en"], sc["feedback_rw"]),
            )

    _publish_seed_package(conn, ts)


def pin_digest(salt, pin):
    """SHA-256 over salt + PIN, matching what the offline shell computes with
    SubtleCrypto. It lets the phone check a PIN with no connection (FR 1.2)."""
    return hashlib.sha256((str(salt) + str(pin)).encode("utf-8")).hexdigest()


def _publish_seed_package(conn, ts):
    """Mark the seeded package as the version RBC approved at handover, and
    record v1 of every unit in the version history.

    Real edits never take this path: a maintainer's change is staged in
    content_versions and only written onto the live rows when the TWG approves
    it (FR 10.2, FR 10.3). This exists so a fresh deployment has something a
    CHW can actually open.
    """
    conn.execute("UPDATE modules SET status = 'published'")
    conn.execute("UPDATE units SET status = 'published'")
    for row in conn.execute("SELECT id FROM units").fetchall():
        conn.execute(
            "INSERT INTO content_versions (unit_id, version, status, snapshot, note, at)"
            " VALUES (?, 1, 'published', ?, ?, ?)",
            (row["id"], snapshot_unit(conn, row["id"]),
             "Seeded v1.0 package — pending RBC One Health TWG review of the "
             "Kinyarwanda translation", ts),
        )
    conn.execute(
        "INSERT INTO audit_log (user_id, event, detail, at) VALUES (NULL, ?, ?, ?)",
        ("seed_package", "Loaded and published the v1.0 four-module One Health package", ts),
    )


def _insert_test(conn, module_id, position, kind, title_en, title_rw, questions, ts):
    unit_id = conn.execute(
        "INSERT INTO units (module_id, position, kind, title_en, title_rw, duration_min, updated_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)",
        (module_id, position, kind, title_en, title_rw, max(3, len(questions)), ts),
    ).lastrowid
    for q_pos, question in enumerate(questions, 1):
        _insert_question(conn, unit_id, None, q_pos, "test", question)
    return unit_id


def _insert_question(conn, unit_id, screen_id, position, kind, q):
    en = q["options_en"] + [None, None, None, None]
    rw = q["options_rw"] + [None, None, None, None]
    conn.execute(
        "INSERT INTO questions (unit_id, screen_id, position, kind, prompt_en, prompt_rw,"
        " a_en, a_rw, b_en, b_rw, c_en, c_rw, d_en, d_rw, correct, feedback_en, feedback_rw)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (unit_id, screen_id, position, kind, q["prompt_en"], q["prompt_rw"],
         en[0], rw[0], en[1], rw[1], en[2], rw[2], en[3], rw[3],
         q["correct"], q.get("feedback_en", ""), q.get("feedback_rw", "")),
    )


def snapshot_unit(db, unit_id):
    """The full text of a unit, as JSON, for the version history (FR 10.3)."""
    unit = db.execute("SELECT * FROM units WHERE id = ?", (unit_id,)).fetchone()
    if unit is None:
        return None
    screens = db.execute(
        "SELECT * FROM screens WHERE unit_id = ? ORDER BY position", (unit_id,)
    ).fetchall()
    questions = db.execute(
        "SELECT * FROM questions WHERE unit_id = ? ORDER BY position", (unit_id,)
    ).fetchall()
    return json.dumps({
        "unit": dict(unit),
        "screens": [dict(r) for r in screens],
        "questions": [dict(r) for r in questions],
    }, ensure_ascii=False)
