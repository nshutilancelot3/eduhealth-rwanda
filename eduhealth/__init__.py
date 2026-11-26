"""EduHealth Rwanda — offline-first One Health micro-learning for CHWs (v1.0).

Four parts, as set out in SRS 2.1, all served from this one application:

  Learner app        the CHW's screens, built mobile-first for a low-end Android
                     phone and designed to work with no connection at all.
  Supervisor and     cohort progress and the practical skills checklist, for
  trainer console    health centre supervisors, animal health officers and trainers.
  Content Studio     the RBC maintainer's bilingual unit editor, with the One
                     Health TWG validation gate in front of publishing.
  Sync service       /api/bootstrap, /api/sync and /api/package — the resumable
                     exchange between phone and server.

Offline is the normal mode, not a fallback (SRS 2.5). Every learner screen is
either served by Flask when the server is reachable or rebuilt by shell.js from
IndexedDB when it is not, from the same markup and the same stylesheet.
"""
import csv
import io
import json
import os
import secrets
from datetime import timedelta
from functools import wraps

from flask import (
    Flask, Response, abort, flash, g, jsonify, redirect, render_template,
    request, send_from_directory, session, url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from . import db as store
from .i18n import DEFAULT_LANG, STRINGS, SUPPORTED, translate

OPTION_KEYS = ("a", "b", "c", "d")
CONSOLE_ROLES = ("supervisor", "trainer", "admin")
CADRES = {"health_centre": "Health centre supervisor", "animal_health": "Animal health officer"}
DISTRICTS = ["Rubavu", "Nyagatare", "Rusizi", "Nyabihu", "Kirehe", "Burera", "Kigali"]

# Rough per-unit download budget used by the storage check (FR 2.2). The real
# figure is fixed with RBC at the prototype stage (NFR 3), so it lives here as
# one named constant rather than scattered through the templates.
UNIT_PACKAGE_KB = 320


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    os.makedirs(app.instance_path, exist_ok=True)
    app.config.update(
        DATABASE=os.path.join(app.instance_path, "eduhealth.db"),
        MAX_CONTENT_LENGTH=16 * 1024 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        # A CHW signs in online once and then works offline for weeks (FR 1.2).
        # A session cookie would sign them out the first time the phone died.
        PERMANENT_SESSION_LIFETIME=timedelta(days=180),
    )
    if test_config:
        app.config.update(test_config)
    if not app.config.get("SECRET_KEY"):
        app.config["SECRET_KEY"] = (
            os.environ.get("EDUHEALTH_SECRET_KEY") or _load_secret(app.instance_path)
        )
    store.init_db(app.config["DATABASE"], seed=not app.config.get("TESTING"))
    app.teardown_appcontext(store.close_db)

    _register_helpers(app)
    _register_routes(app)
    return app


def _load_secret(instance_path):
    path = os.path.join(instance_path, "secret_key")
    if not os.path.exists(path):
        with open(path, "w") as fh:
            fh.write(secrets.token_hex(32))
    with open(path) as fh:
        return fh.read().strip()


# ---------------------------------------------------------------- helpers

def loc(row, field, lang=None):
    """Pick the Kinyarwanda or English column of a bilingual pair.

    Content is authored as `title_rw` / `title_en`. Kinyarwanda is the default
    and English is the fallback, because a half-translated unit must still
    render rather than show an empty screen (NFR 5)."""
    if row is None:
        return ""
    language = lang or g.get("lang", DEFAULT_LANG)
    try:
        value = row[f"{field}_{language}"]
    except (KeyError, IndexError):
        value = None
    if not value:
        try:
            value = row[f"{field}_en"]
        except (KeyError, IndexError):
            value = ""
    return value or ""


def _register_helpers(app):
    @app.before_request
    def load_user():
        g.user = None
        uid = session.get("user_id")
        if uid:
            user = store.get_db().execute(
                "SELECT * FROM users WHERE id = ? AND active = 1", (uid,)
            ).fetchone()
            if user is None:
                session.clear()
            g.user = user
        g.lang = session.get("lang") or (g.user["language"] if g.user else DEFAULT_LANG)
        if g.lang not in SUPPORTED:
            g.lang = DEFAULT_LANG

        if request.method == "POST":
            if request.path.startswith("/api/"):
                # The sync endpoints post JSON and carry no form token.
                # SameSite=Lax already blocks another site sending our cookie on
                # a cross-site POST; requiring a custom header on top means a
                # hostile page would need a CORS preflight we never answer.
                if request.headers.get("X-EduHealth-Sync") != "1":
                    abort(400)
            else:
                token = session.get("csrf")
                if not token or token != request.form.get("csrf"):
                    abort(400)

    @app.context_processor
    def inject():
        if "csrf" not in session:
            session["csrf"] = secrets.token_hex(16)
        return {
            "t": lambda key: translate(key, g.lang),
            "loc": loc,
            "lang": g.lang,
            "csrf": session["csrf"],
            "CADRES": CADRES,
            "DISTRICTS": DISTRICTS,
            "OPTION_KEYS": OPTION_KEYS,
        }


def login_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if g.user is None:
                return redirect(url_for("login"))
            if roles and g.user["role"] not in roles:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


def published_modules(db):
    return db.execute(
        "SELECT * FROM modules WHERE status = 'published' ORDER BY position"
    ).fetchall()


def module_units(db, module_id):
    return db.execute(
        "SELECT * FROM units WHERE module_id = ? ORDER BY position", (module_id,)
    ).fetchall()


def module_state(db, user_id, module):
    """Everything the CHW home screen and the console need about one module.

    Collected in one place because the same answer drives the progress ring, the
    certificate rule (FR 4.5), the retake rule (FR 4.4) and the supervisor's
    follow-up flag (FR 9.2) — three copies of it would drift apart.
    """
    module_id = module["id"]
    units = module_units(db, module_id)
    teaching = [u for u in units if u["kind"] == "unit"]

    progress = {
        r["unit_id"]: r for r in db.execute(
            "SELECT * FROM unit_progress WHERE user_id = ?", (user_id,)
        ).fetchall()
    }
    done_units = sum(1 for u in teaching if progress.get(u["id"]) and progress[u["id"]]["done"])

    pretest = next((u for u in units if u["kind"] == "pretest"), None)
    posttest = next((u for u in units if u["kind"] == "posttest"), None)

    def best(unit):
        if unit is None:
            return None
        return db.execute(
            "SELECT * FROM attempts WHERE user_id = ? AND unit_id = ?"
            " ORDER BY pct DESC, id DESC LIMIT 1", (user_id, unit["id"])
        ).fetchone()

    pre = best(pretest)
    post = best(posttest)
    attempts_used = db.execute(
        "SELECT COUNT(*) FROM attempts WHERE user_id = ? AND unit_id = ?",
        (user_id, posttest["id"] if posttest else 0),
    ).fetchone()[0]
    granted = db.execute(
        "SELECT COUNT(*) FROM extra_attempts WHERE chw_id = ? AND module_id = ?",
        (user_id, module_id),
    ).fetchone()[0]

    checklist = db.execute(
        "SELECT * FROM checklist_records WHERE chw_id = ? AND module_id = ?",
        (user_id, module_id),
    ).fetchone()
    certificate = db.execute(
        "SELECT * FROM certificates WHERE user_id = ? AND module_id = ?",
        (user_id, module_id),
    ).fetchone()

    total_steps = len(teaching) + (1 if pretest else 0) + (1 if posttest else 0)
    done_steps = done_units + (1 if pre else 0) + (1 if post and post["passed"] else 0)

    if done_steps == 0:
        state = "not_started"
    elif certificate or (post and post["passed"] and checklist and checklist["complete"]):
        state = "done"
    else:
        state = "in_progress"

    return {
        "module": module,
        "units": units,
        "teaching": teaching,
        "progress": progress,
        "done_units": done_units,
        "pretest": pretest,
        "posttest": posttest,
        "pre": pre,
        "post": post,
        "attempts_used": attempts_used,
        "extra_granted": granted,
        "attempts_left": max(0, module["max_attempts"] + granted - attempts_used),
        "checklist": checklist,
        "checklist_complete": bool(checklist and checklist["complete"]),
        "certificate": certificate,
        "passed": bool(post and post["passed"]),
        "state": state,
        "percent": round(100 * done_steps / total_steps) if total_steps else 0,
        "size_kb": UNIT_PACKAGE_KB * max(1, len(teaching)),
    }


def maybe_issue_certificate(db, user_id, module_id):
    """FR 4.5 — a certificate needs BOTH a passing post-test and a complete
    skills checklist. Called after either half lands, since they can arrive in
    any order and from different devices."""
    existing = db.execute(
        "SELECT * FROM certificates WHERE user_id = ? AND module_id = ?", (user_id, module_id)
    ).fetchone()
    if existing:
        return existing

    module = db.execute("SELECT * FROM modules WHERE id = ?", (module_id,)).fetchone()
    if module is None:
        return None
    posttest = db.execute(
        "SELECT * FROM units WHERE module_id = ? AND kind = 'posttest'", (module_id,)
    ).fetchone()
    if posttest is None:
        return None

    best = db.execute(
        "SELECT * FROM attempts WHERE user_id = ? AND unit_id = ? AND passed = 1"
        " ORDER BY pct DESC LIMIT 1", (user_id, posttest["id"])
    ).fetchone()
    if best is None:
        return None

    checklist = db.execute(
        "SELECT * FROM checklist_records WHERE chw_id = ? AND module_id = ? AND complete = 1",
        (user_id, module_id),
    ).fetchone()
    if checklist is None:
        return None

    serial = f"EH-{module['code']}-{user_id:05d}-{secrets.token_hex(3).upper()}"
    db.execute(
        "INSERT INTO certificates (user_id, module_id, serial, pct, issued_at)"
        " VALUES (?, ?, ?, ?, ?)",
        (user_id, module_id, serial, best["pct"], store.now()),
    )
    store.log_event(db, user_id, "issue_certificate", f"{module['code']} {serial}")
    return db.execute(
        "SELECT * FROM certificates WHERE user_id = ? AND module_id = ?", (user_id, module_id)
    ).fetchone()


def cohort_scope(db, user):
    """Which CHWs a console user may see (Security Requirements).

    Supervisors see their own cohort. Animal health officers see their sector.
    Trainers and administrators see everyone.
    """
    if user["role"] in ("trainer", "admin"):
        return db.execute(
            "SELECT * FROM users WHERE role = 'chw' ORDER BY full_name"
        ).fetchall()
    if user["cadre"] == "animal_health":
        return db.execute(
            "SELECT * FROM users WHERE role = 'chw' AND sector = ? ORDER BY full_name",
            (user["sector"],),
        ).fetchall()
    return db.execute(
        "SELECT * FROM users WHERE role = 'chw' AND cohort_id IS NOT NULL AND cohort_id = ?"
        " ORDER BY full_name", (user["cohort_id"],),
    ).fetchall()


def _mark(db, unit, answers, user_id, module, kind):
    """Mark a test on the server. Shared by the form POST and the sync replay so
    a score can never depend on which path it arrived through."""
    questions = db.execute(
        "SELECT * FROM questions WHERE unit_id = ? AND kind = 'test' ORDER BY position",
        (unit["id"],),
    ).fetchall()
    score = sum(1 for q in questions if answers.get(str(q["id"])) == q["correct"])
    total = len(questions)
    pct = round(100 * score / total) if total else 0
    passed = 1 if (kind == "posttest" and pct >= module["pass_mark"]) else 0
    attempt_no = db.execute(
        "SELECT COALESCE(MAX(attempt_no), 0) + 1 FROM attempts WHERE user_id = ? AND unit_id = ?",
        (user_id, unit["id"]),
    ).fetchone()[0]
    return questions, score, total, pct, passed, attempt_no


# ----------------------------------------------------------------- routes

def _register_routes(app):

    HOME_FOR = {
        "chw": "learn", "supervisor": "console", "trainer": "console",
        "maintainer": "studio", "admin": "admin_users",
    }

    @app.route("/")
    def home():
        if g.user is None:
            return redirect(url_for("login"))
        return redirect(url_for(HOME_FOR[g.user["role"]]))

    @app.route("/lang/<code>")
    def set_lang(code):
        if code in SUPPORTED:
            session["lang"] = code
        return redirect(request.referrer or url_for("home"))

    # ------------------------------------------------------------- sign in
    # FR 1.1 — one online sign-in with the e-Ubumenyi identity.
    @app.route("/login", methods=["GET", "POST"])
    def login():
        error = None
        if request.method == "POST":
            username = request.form.get("username", "").strip().lower()
            user = store.get_db().execute(
                "SELECT * FROM users WHERE username = ?", (username,)
            ).fetchone()
            if user is None or not check_password_hash(
                user["password_hash"], request.form.get("password", "")
            ):
                error = translate("login_failed", g.lang)
            elif not user["active"]:
                error = translate("account_off", g.lang)
            else:
                session.clear()
                session.permanent = True
                session["user_id"] = user["id"]
                # Each user's own default, not whoever held the phone last. On a
                # shared health centre device a supervisor signing in after a CHW
                # must not inherit their language (FR 1.4). The toggle still
                # overrides it for the rest of the session.
                session["lang"] = user["language"]
                return redirect(url_for("home"))
        return render_template("login.html", error=error)

    # FR 1.2 — the PIN screen. On a phone with no connection this is handled
    # entirely by the offline shell against the verifier in IndexedDB; this
    # route is the same check when the server happens to be reachable.
    @app.route("/pin", methods=["GET", "POST"])
    def pin_login():
        error = None
        uid = session.get("pin_user") or session.get("user_id")
        user = None
        if uid:
            user = store.get_db().execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
        if user is None or not user["pin_hash"]:
            return redirect(url_for("login"))
        if request.method == "POST":
            if check_password_hash(user["pin_hash"], request.form.get("pin", "")):
                session.clear()
                session.permanent = True
                session["user_id"] = user["id"]
                session["lang"] = user["language"]
                return redirect(url_for("home"))
            error = translate("pin_failed", g.lang)
        return render_template("pin.html", user=user, error=error)

    @app.route("/logout", methods=["POST"])
    def logout():
        lang = session.get("lang")
        uid = session.get("user_id")
        session.clear()
        if lang:
            session["lang"] = lang
        # Remember who this phone belongs to so the PIN screen is offered next
        # time instead of making a CHW type a password with no connection.
        if uid:
            session["pin_user"] = uid
        return redirect(url_for("login"))

    # ------------------------------------------------------------ CHW: learn
    # FR 2.1, FR 3.1 — the four modules as large cards with a progress ring.
    @app.route("/learn")
    @login_required("chw")
    def learn():
        db = store.get_db()
        states = [module_state(db, g.user["id"], m) for m in published_modules(db)]
        pending = db.execute(
            "SELECT (SELECT COUNT(*) FROM attempts WHERE user_id = ? AND sync_status = 'PENDING')"
            " + (SELECT COUNT(*) FROM unit_progress WHERE user_id = ? AND sync_status = 'PENDING')",
            (g.user["id"], g.user["id"]),
        ).fetchone()[0]
        return render_template("chw/learn.html", states=states, pending=pending)

    @app.route("/modules/<int:module_id>")
    @login_required("chw")
    def module_view(module_id):
        db = store.get_db()
        module = db.execute(
            "SELECT * FROM modules WHERE id = ? AND status = 'published'", (module_id,)
        ).fetchone()
        if module is None:
            abort(404)
        state = module_state(db, g.user["id"], module)
        return render_template("chw/module.html", state=state, module=module)

    # FR 3.1, FR 3.2 — the unit player. One screen at a time, resumable.
    @app.route("/units/<int:unit_id>")
    @login_required("chw")
    def unit_player(unit_id):
        db = store.get_db()
        unit = db.execute("SELECT * FROM units WHERE id = ?", (unit_id,)).fetchone()
        if unit is None or unit["kind"] != "unit":
            abort(404)
        module = db.execute("SELECT * FROM modules WHERE id = ?", (unit["module_id"],)).fetchone()
        if module["status"] != "published":
            abort(404)

        screens = db.execute(
            "SELECT * FROM screens WHERE unit_id = ? ORDER BY position", (unit_id,)
        ).fetchall()
        if not screens:
            abort(404)

        saved = db.execute(
            "SELECT * FROM unit_progress WHERE user_id = ? AND unit_id = ?",
            (g.user["id"], unit_id),
        ).fetchone()
        default = saved["last_screen"] if saved and not saved["done"] else 0
        try:
            index = int(request.args.get("s", default))
        except ValueError:
            index = 0
        index = max(0, min(index, len(screens) - 1))

        screen = screens[index]
        question = db.execute(
            "SELECT * FROM questions WHERE screen_id = ? AND kind = 'inunit'", (screen["id"],)
        ).fetchone()

        return render_template(
            "chw/unit.html", unit=unit, module=module, screens=screens, screen=screen,
            index=index, question=question, last=(index == len(screens) - 1),
        )

    @app.route("/units/<int:unit_id>/progress", methods=["POST"])
    @login_required("chw")
    def unit_progress(unit_id):
        db = store.get_db()
        unit = db.execute("SELECT * FROM units WHERE id = ?", (unit_id,)).fetchone()
        if unit is None:
            abort(404)
        try:
            last = max(0, int(request.form.get("last_screen", 0)))
        except ValueError:
            last = 0
        done = 1 if request.form.get("done") == "1" else 0
        _save_progress(db, g.user["id"], unit_id, last, done)
        if done:
            return redirect(url_for("unit_done", unit_id=unit_id))
        return redirect(url_for("unit_player", unit_id=unit_id, s=last))

    @app.route("/units/<int:unit_id>/done")
    @login_required("chw")
    def unit_done(unit_id):
        db = store.get_db()
        unit = db.execute("SELECT * FROM units WHERE id = ?", (unit_id,)).fetchone()
        if unit is None:
            abort(404)
        module = db.execute("SELECT * FROM modules WHERE id = ?", (unit["module_id"],)).fetchone()
        given = db.execute(
            "SELECT * FROM feedback WHERE user_id = ? AND unit_id = ?", (g.user["id"], unit_id)
        ).fetchone()
        return render_template("chw/unit_done.html", unit=unit, module=module, given=given)

    # FR 11.1 — a quick rating and an optional comment, offline.
    @app.route("/units/<int:unit_id>/feedback", methods=["POST"])
    @login_required("chw")
    def unit_feedback(unit_id):
        db = store.get_db()
        try:
            rating = int(request.form.get("rating", 0))
        except ValueError:
            rating = 0
        if rating in (1, 2, 3):
            with db:
                db.execute(
                    "INSERT INTO feedback (user_id, unit_id, rating, comment, at) VALUES (?, ?, ?, ?, ?)",
                    (g.user["id"], unit_id, rating,
                     request.form.get("comment", "").strip()[:500], store.now()),
                )
            flash(translate("feedback_thanks", g.lang), "ok")
        unit = db.execute("SELECT module_id FROM units WHERE id = ?", (unit_id,)).fetchone()
        return redirect(url_for("module_view", module_id=unit["module_id"]) if unit
                        else url_for("learn"))

    # FR 4.1, FR 4.2 — pre-test and post-test, marked immediately.
    @app.route("/tests/<int:unit_id>", methods=["GET", "POST"])
    @login_required("chw")
    def test_take(unit_id):
        db = store.get_db()
        unit = db.execute("SELECT * FROM units WHERE id = ?", (unit_id,)).fetchone()
        if unit is None or unit["kind"] not in ("pretest", "posttest"):
            abort(404)
        module = db.execute("SELECT * FROM modules WHERE id = ?", (unit["module_id"],)).fetchone()
        state = module_state(db, g.user["id"], module)

        questions = db.execute(
            "SELECT * FROM questions WHERE unit_id = ? AND kind = 'test' ORDER BY position",
            (unit_id,),
        ).fetchall()

        # A pre-test is a baseline: it is taken once and never retaken (FR 4.1).
        if unit["kind"] == "pretest" and state["pre"]:
            return render_template("chw/test_result.html", unit=unit, module=module,
                                   questions=questions, attempt=state["pre"],
                                   answers=json.loads(state["pre"]["answers"]), state=state)

        if unit["kind"] == "posttest":
            if not state["pre"]:
                flash(translate("locked_pretest", g.lang), "error")
                return redirect(url_for("module_view", module_id=module["id"]))
            if state["post"] and state["post"]["passed"]:
                return render_template("chw/test_result.html", unit=unit, module=module,
                                       questions=questions, attempt=state["post"],
                                       answers=json.loads(state["post"]["answers"]), state=state)
            if state["attempts_left"] <= 0:
                flash(translate("no_attempts_left", g.lang), "error")
                return redirect(url_for("module_view", module_id=module["id"]))

        if request.method == "POST":
            answers = {str(q["id"]): request.form.get(f"q{q['id']}") for q in questions}
            if any(a not in OPTION_KEYS for a in answers.values()):
                flash(translate("answer_all", g.lang), "error")
                return render_template("chw/test.html", unit=unit, module=module,
                                       questions=questions, chosen=answers, state=state)

            _, score, total, pct, passed, attempt_no = _mark(
                db, unit, answers, g.user["id"], module, unit["kind"]
            )
            with db:
                db.execute(
                    "INSERT INTO attempts (user_id, module_id, unit_id, kind, attempt_no, score,"
                    " total, pct, passed, pass_mark, answers, submitted_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (g.user["id"], module["id"], unit_id, unit["kind"], attempt_no, score,
                     total, pct, passed, module["pass_mark"], json.dumps(answers), store.now()),
                )
                if passed:
                    maybe_issue_certificate(db, g.user["id"], module["id"])

            state = module_state(db, g.user["id"], module)
            attempt = db.execute(
                "SELECT * FROM attempts WHERE user_id = ? AND unit_id = ? ORDER BY id DESC LIMIT 1",
                (g.user["id"], unit_id),
            ).fetchone()
            return render_template("chw/test_result.html", unit=unit, module=module,
                                   questions=questions, attempt=attempt,
                                   answers=answers, state=state)

        return render_template("chw/test.html", unit=unit, module=module,
                               questions=questions, chosen={}, state=state)

    # FR 6.1 — job aids, viewable offline.
    @app.route("/job-aids")
    @login_required("chw", "supervisor", "trainer", "maintainer", "admin")
    def job_aids():
        db = store.get_db()
        aids = db.execute(
            "SELECT j.*, m.code, m.position FROM job_aids j JOIN modules m ON m.id = j.module_id"
            " WHERE m.status = 'published' ORDER BY m.position"
        ).fetchall()
        return render_template("chw/job_aids.html", aids=aids)

    @app.route("/job-aids/<int:aid_id>")
    @login_required("chw", "supervisor", "trainer", "maintainer", "admin")
    def job_aid_view(aid_id):
        db = store.get_db()
        aid = db.execute(
            "SELECT j.*, m.code FROM job_aids j JOIN modules m ON m.id = j.module_id WHERE j.id = ?",
            (aid_id,),
        ).fetchone()
        if aid is None:
            abort(404)
        return render_template("chw/job_aid.html", aid=aid)

    # FR 6.2 — print-ready A4, sized to be laminated. Rendered as a print
    # stylesheet rather than a generated PDF so it needs no extra dependency
    # and prints identically from the phone or a laptop.
    @app.route("/job-aids/<int:aid_id>/print")
    @login_required("chw", "supervisor", "trainer", "maintainer", "admin")
    def job_aid_print(aid_id):
        db = store.get_db()
        aid = db.execute(
            "SELECT j.*, m.code FROM job_aids j JOIN modules m ON m.id = j.module_id WHERE j.id = ?",
            (aid_id,),
        ).fetchone()
        if aid is None:
            abort(404)
        return render_template("chw/job_aid_print.html", aid=aid)

    # FR 7 — the signal-reporting simulator. Nothing here ever leaves the app.
    @app.route("/practice")
    @login_required("chw")
    def practice():
        db = store.get_db()
        rows = db.execute(
            "SELECT s.*, m.code FROM scenarios s JOIN modules m ON m.id = s.module_id"
            " WHERE m.status = 'published' ORDER BY m.position, s.position"
        ).fetchall()
        done = {
            r["scenario_id"]: r for r in db.execute(
                "SELECT * FROM practice_reports WHERE user_id = ?", (g.user["id"],)
            ).fetchall()
        }
        return render_template("chw/practice.html", scenarios=rows, done=done)

    @app.route("/practice/<int:scenario_id>", methods=["GET", "POST"])
    @login_required("chw")
    def practice_scenario(scenario_id):
        db = store.get_db()
        scenario = db.execute("SELECT * FROM scenarios WHERE id = ?", (scenario_id,)).fetchone()
        if scenario is None:
            abort(404)

        if request.method == "POST":
            decision = 1 if request.form.get("decision") == "yes" else 0
            correct = 1 if decision == scenario["should_report"] else 0
            # FR 7.3: this row is the end of the line. No code path forwards a
            # practice report to SMS, eIDSR or any other channel.
            with db:
                db.execute(
                    "INSERT INTO practice_reports (user_id, scenario_id, decision, channel,"
                    " message, correct, at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (g.user["id"], scenario_id, decision,
                     request.form.get("channel", "")[:40],
                     request.form.get("message", "").strip()[:600], correct, store.now()),
                )
            return render_template("chw/practice_result.html", scenario=scenario,
                                   decision=decision, correct=correct,
                                   message=request.form.get("message", "").strip())

        return render_template("chw/practice_scenario.html", scenario=scenario)

    # FR 4.2 own progress + FR 8.5 sync status.
    @app.route("/me")
    @login_required("chw")
    def me():
        db = store.get_db()
        states = [module_state(db, g.user["id"], m) for m in published_modules(db)]
        certificates = db.execute(
            "SELECT c.*, m.code, m.title_en, m.title_rw FROM certificates c"
            " JOIN modules m ON m.id = c.module_id WHERE c.user_id = ? ORDER BY c.issued_at DESC",
            (g.user["id"],),
        ).fetchall()
        attempts = db.execute(
            "SELECT a.*, m.code FROM attempts a JOIN modules m ON m.id = a.module_id"
            " WHERE a.user_id = ? ORDER BY a.submitted_at DESC", (g.user["id"],)
        ).fetchall()
        posts = [a for a in attempts if a["kind"] == "posttest"]
        avg = round(sum(a["pct"] for a in posts) / len(posts)) if posts else None
        pending = db.execute(
            "SELECT (SELECT COUNT(*) FROM attempts WHERE user_id = ? AND sync_status = 'PENDING')"
            " + (SELECT COUNT(*) FROM unit_progress WHERE user_id = ? AND sync_status = 'PENDING')"
            " + (SELECT COUNT(*) FROM feedback WHERE user_id = ? AND sync_status = 'PENDING')",
            (g.user["id"], g.user["id"], g.user["id"]),
        ).fetchone()[0]
        return render_template("chw/me.html", states=states, certificates=certificates,
                               attempts=attempts, avg=avg, pending=pending)

    @app.route("/certificates/<int:cert_id>")
    @login_required()
    def certificate_view(cert_id):
        db = store.get_db()
        cert = db.execute(
            "SELECT c.*, m.code, m.title_en, m.title_rw, u.full_name, u.district"
            " FROM certificates c JOIN modules m ON m.id = c.module_id"
            " JOIN users u ON u.id = c.user_id WHERE c.id = ?", (cert_id,)
        ).fetchone()
        if cert is None:
            abort(404)
        # A CHW sees only their own. A console role sees their own cohort's.
        # Maintainers have no business reading an individual's certificate.
        if g.user["role"] == "chw":
            if cert["user_id"] != g.user["id"]:
                abort(403)
        elif g.user["role"] in CONSOLE_ROLES:
            if cert["user_id"] not in {u["id"] for u in cohort_scope(db, g.user)}:
                abort(403)
        else:
            abort(403)
        return render_template("chw/certificate.html", cert=cert)

    # -------------------------------------------------------------- console
    # FR 9.1 — cohort dashboard for supervisors, animal health officers, trainers.
    @app.route("/console")
    @login_required(*CONSOLE_ROLES)
    def console():
        db = store.get_db()
        modules = published_modules(db)
        rows = []
        for chw in cohort_scope(db, g.user):
            states = [module_state(db, chw["id"], m) for m in modules]
            posts = [s["post"]["pct"] for s in states if s["post"]]
            rows.append({
                "chw": chw,
                "states": states,
                "done": sum(1 for s in states if s["state"] == "done"),
                "avg": round(sum(posts) / len(posts)) if posts else None,
                # FR 9.2 — flag anyone below the pass mark, or who has started
                # nothing at all. A supervisor's first question is "who needs me".
                "flag": any(s["post"] and not s["post"]["passed"] for s in states)
                        or all(s["state"] == "not_started" for s in states),
            })
        return render_template("console/home.html", rows=rows, modules=modules)

    @app.route("/console/chw/<int:chw_id>")
    @login_required(*CONSOLE_ROLES)
    def console_chw(chw_id):
        db = store.get_db()
        chw = _scoped_chw(db, chw_id)
        states = [module_state(db, chw_id, m) for m in published_modules(db)]
        attempts = db.execute(
            "SELECT a.*, m.code FROM attempts a JOIN modules m ON m.id = a.module_id"
            " WHERE a.user_id = ? ORDER BY a.submitted_at DESC", (chw_id,)
        ).fetchall()
        return render_template("console/chw.html", chw=chw, states=states, attempts=attempts)

    # FR 5.1, FR 5.2 — record observed skills, one item at a time, offline.
    @app.route("/console/chw/<int:chw_id>/checklist/<int:module_id>", methods=["GET", "POST"])
    @login_required(*CONSOLE_ROLES)
    def console_checklist(chw_id, module_id):
        db = store.get_db()
        chw = _scoped_chw(db, chw_id)
        module = db.execute("SELECT * FROM modules WHERE id = ?", (module_id,)).fetchone()
        if module is None:
            abort(404)
        items = db.execute(
            "SELECT * FROM checklist_items WHERE module_id = ? ORDER BY position", (module_id,)
        ).fetchall()
        record = db.execute(
            "SELECT * FROM checklist_records WHERE chw_id = ? AND module_id = ?",
            (chw_id, module_id),
        ).fetchone()

        if request.method == "POST":
            marked = {str(i["id"]): (request.form.get(f"i{i['id']}") == "1") for i in items}
            complete = 1 if items and all(marked.values()) else 0
            with db:
                db.execute(
                    "INSERT INTO checklist_records (chw_id, observer_id, module_id, items,"
                    " complete, observed_at) VALUES (?, ?, ?, ?, ?, ?)"
                    " ON CONFLICT (chw_id, module_id) DO UPDATE SET"
                    " observer_id = excluded.observer_id, items = excluded.items,"
                    " complete = excluded.complete, observed_at = excluded.observed_at,"
                    " sync_status = 'PENDING'",
                    (chw_id, g.user["id"], module_id, json.dumps(marked), complete, store.now()),
                )
                store.log_event(db, g.user["id"], "record_checklist",
                                f"{chw['full_name']} / {module['code']}")
                if complete:
                    maybe_issue_certificate(db, chw_id, module_id)
            flash("Checklist saved.", "ok")
            return redirect(url_for("console_chw", chw_id=chw_id))

        marked = json.loads(record["items"]) if record else {}
        return render_template("console/checklist.html", chw=chw, module=module,
                               items=items, marked=marked, record=record)

    # Business rule: a submitted result is never edited, but a supervisor may
    # grant one extra attempt — and that grant is logged.
    @app.route("/console/chw/<int:chw_id>/extra/<int:module_id>", methods=["POST"])
    @login_required(*CONSOLE_ROLES)
    def console_extra_attempt(chw_id, module_id):
        db = store.get_db()
        chw = _scoped_chw(db, chw_id)
        module = db.execute("SELECT * FROM modules WHERE id = ?", (module_id,)).fetchone()
        if module is None:
            abort(404)
        with db:
            db.execute(
                "INSERT INTO extra_attempts (chw_id, module_id, granted_by, reason, at)"
                " VALUES (?, ?, ?, ?, ?)",
                (chw_id, module_id, g.user["id"],
                 request.form.get("reason", "").strip()[:200], store.now()),
            )
            store.log_event(db, g.user["id"], "grant_extra_attempt",
                            f"{chw['full_name']} / {module['code']}")
        flash(f"{chw['full_name']} has one more attempt on {module['code']}.", "ok")
        return redirect(url_for("console_chw", chw_id=chw_id))

    # FR 9.3 — district and pilot reports comparing pre-test and post-test.
    @app.route("/console/reports")
    @login_required(*CONSOLE_ROLES)
    def console_reports():
        db = store.get_db()
        return render_template("console/reports.html", **_report_data(db))

    # FR 9.4 — anonymised CSV export for Pact and RBC.
    @app.route("/console/reports.csv")
    @login_required(*CONSOLE_ROLES)
    def console_reports_csv():
        db = store.get_db()
        rows = db.execute(
            "SELECT u.id AS chw_id, u.district, u.sector, m.code,"
            " MAX(CASE WHEN a.kind = 'pretest' THEN a.pct END) AS pre_pct,"
            " MAX(CASE WHEN a.kind = 'posttest' THEN a.pct END) AS post_pct,"
            " MAX(CASE WHEN a.kind = 'posttest' THEN a.passed END) AS passed"
            " FROM users u JOIN modules m ON m.status = 'published'"
            " LEFT JOIN attempts a ON a.user_id = u.id AND a.module_id = m.id"
            " WHERE u.role = 'chw' GROUP BY u.id, m.id ORDER BY u.id, m.position"
        ).fetchall()

        buffer = io.StringIO()
        writer = csv.writer(buffer)
        # Anonymised: a pseudonymous id and the district, never a name
        # (Security Requirements, Law No. 058/2021).
        writer.writerow(["chw_ref", "district", "sector", "module", "pre_pct", "post_pct",
                         "gain", "passed"])
        for r in rows:
            pre, post = r["pre_pct"], r["post_pct"]
            gain = (post - pre) if (pre is not None and post is not None) else ""
            writer.writerow([f"CHW-{r['chw_id']:05d}", r["district"], r["sector"], r["code"],
                             pre if pre is not None else "", post if post is not None else "",
                             gain, "yes" if r["passed"] else "no"])

        return Response(
            buffer.getvalue(), mimetype="text/csv",
            headers={"Content-Disposition": "attachment; filename=eduhealth-pilot-export.csv"},
        )

    @app.route("/console/reports/print")
    @login_required(*CONSOLE_ROLES)
    def console_reports_print():
        db = store.get_db()
        return render_template("console/reports_print.html", **_report_data(db))

    def _report_data(db):
        modules = published_modules(db)
        per_module = []
        for module in modules:
            row = db.execute(
                "SELECT"
                " COUNT(DISTINCT CASE WHEN kind = 'pretest' THEN user_id END) AS pre_n,"
                " COUNT(DISTINCT CASE WHEN kind = 'posttest' THEN user_id END) AS post_n,"
                " AVG(CASE WHEN kind = 'pretest' THEN pct END) AS pre_avg,"
                " AVG(CASE WHEN kind = 'posttest' THEN pct END) AS post_avg,"
                " SUM(CASE WHEN kind = 'posttest' AND passed = 1 THEN 1 ELSE 0 END) AS passes"
                " FROM attempts WHERE module_id = ?", (module["id"],)
            ).fetchone()
            certificates = db.execute(
                "SELECT COUNT(*) FROM certificates WHERE module_id = ?", (module["id"],)
            ).fetchone()[0]
            pre_avg = round(row["pre_avg"]) if row["pre_avg"] is not None else None
            post_avg = round(row["post_avg"]) if row["post_avg"] is not None else None
            per_module.append({
                "module": module, "pre_n": row["pre_n"], "post_n": row["post_n"],
                "pre_avg": pre_avg, "post_avg": post_avg,
                "gain": (post_avg - pre_avg) if (pre_avg is not None and post_avg is not None) else None,
                "passes": row["passes"] or 0, "certificates": certificates,
            })

        by_district = db.execute(
            "SELECT u.district,"
            " COUNT(DISTINCT u.id) AS chws,"
            " AVG(CASE WHEN a.kind = 'pretest' THEN a.pct END) AS pre_avg,"
            " AVG(CASE WHEN a.kind = 'posttest' THEN a.pct END) AS post_avg"
            " FROM users u LEFT JOIN attempts a ON a.user_id = u.id"
            " WHERE u.role = 'chw' GROUP BY u.district ORDER BY u.district"
        ).fetchall()

        totals = {
            "chws": db.execute("SELECT COUNT(*) FROM users WHERE role = 'chw'").fetchone()[0],
            "attempts": db.execute("SELECT COUNT(*) FROM attempts").fetchone()[0],
            "certificates": db.execute("SELECT COUNT(*) FROM certificates").fetchone()[0],
            "checklists": db.execute(
                "SELECT COUNT(*) FROM checklist_records WHERE complete = 1").fetchone()[0],
            "pending": db.execute(
                "SELECT (SELECT COUNT(*) FROM attempts WHERE sync_status = 'PENDING')"
                " + (SELECT COUNT(*) FROM checklist_records WHERE sync_status = 'PENDING')"
            ).fetchone()[0],
        }
        return {"per_module": per_module, "by_district": by_district, "totals": totals}

    def _scoped_chw(db, chw_id):
        allowed = {u["id"] for u in cohort_scope(db, g.user)}
        if chw_id not in allowed:
            abort(403)
        return db.execute("SELECT * FROM users WHERE id = ?", (chw_id,)).fetchone()

    # --------------------------------------------------------- content studio
    # FR 10 — RBC maintainers edit; the TWG approves; only then does it publish.
    @app.route("/studio")
    @login_required("maintainer", "admin")
    def studio():
        db = store.get_db()
        modules = db.execute("SELECT * FROM modules ORDER BY position").fetchall()
        rows = []
        for module in modules:
            units = module_units(db, module["id"])
            rows.append({
                "module": module,
                "units": units,
                "in_review": sum(1 for u in units if u["status"] == "in_review"),
            })
        queue = db.execute(
            "SELECT v.*, u.title_en, u.title_rw, u.module_id, m.code FROM content_versions v"
            " JOIN units u ON u.id = v.unit_id JOIN modules m ON m.id = u.module_id"
            " WHERE v.status = 'in_review' ORDER BY v.at"
        ).fetchall()
        return render_template("studio/home.html", rows=rows, queue=queue)

    # FR 10.1 — the bilingual unit editor, Kinyarwanda and English side by side.
    @app.route("/studio/units/<int:unit_id>", methods=["GET", "POST"])
    @login_required("maintainer", "admin")
    def studio_unit(unit_id):
        db = store.get_db()
        unit = db.execute("SELECT * FROM units WHERE id = ?", (unit_id,)).fetchone()
        if unit is None:
            abort(404)
        module = db.execute("SELECT * FROM modules WHERE id = ?", (unit["module_id"],)).fetchone()
        screens = db.execute(
            "SELECT * FROM screens WHERE unit_id = ? ORDER BY position", (unit_id,)
        ).fetchall()

        if request.method == "POST":
            title_rw = request.form.get("title_rw", "").strip()
            title_en = request.form.get("title_en", "").strip()
            errors = []
            if not title_en:
                errors.append("The English source title is required.")
            # Business rule: a unit cannot be published unless both the
            # Kinyarwanda version and the English script exist.
            if not title_rw:
                errors.append("The Kinyarwanda title is required before this can be published.")

            edited = []
            for screen in screens:
                text_rw = request.form.get(f"s{screen['id']}_rw", "").strip()
                text_en = request.form.get(f"s{screen['id']}_en", "").strip()
                if not text_en or not text_rw:
                    errors.append(f"Screen {screen['position']} needs both languages.")
                edited.append({"id": screen["id"], "text_rw": text_rw, "text_en": text_en})

            if errors:
                for e in errors:
                    flash(e, "error")
                return render_template("studio/unit.html", unit=unit, module=module,
                                       screens=screens, form=request.form)

            # The edit is staged, not applied. Live rows keep serving the version
            # the TWG approved until they approve this one (FR 10.2, FR 10.3).
            proposal = json.dumps({
                "title_rw": title_rw, "title_en": title_en, "screens": edited,
            }, ensure_ascii=False)
            with db:
                db.execute(
                    "INSERT INTO content_versions (unit_id, version, status, snapshot, note,"
                    " by_user_id, at) VALUES (?, ?, 'in_review', ?, ?, ?, ?)",
                    (unit_id, unit["version"] + 1, proposal,
                     request.form.get("note", "").strip()[:300], g.user["id"], store.now()),
                )
                db.execute("UPDATE units SET status = 'in_review', updated_at = ? WHERE id = ?",
                           (store.now(), unit_id))
                store.log_event(db, g.user["id"], "submit_for_validation",
                                f"{module['code']} / {unit['title_en']}")
            flash("Sent to the One Health TWG for validation.", "ok")
            return redirect(url_for("studio"))

        return render_template("studio/unit.html", unit=unit, module=module,
                               screens=screens, form=None)

    # FR 10.2 — the TWG approves a version, or returns it with comments.
    @app.route("/studio/versions/<int:version_id>/<action>", methods=["POST"])
    @login_required("admin")
    def studio_validate(version_id, action):
        if action not in ("approve", "return"):
            abort(404)
        db = store.get_db()
        version = db.execute(
            "SELECT * FROM content_versions WHERE id = ? AND status = 'in_review'", (version_id,)
        ).fetchone()
        if version is None:
            abort(404)
        unit = db.execute("SELECT * FROM units WHERE id = ?", (version["unit_id"],)).fetchone()
        comment = request.form.get("comment", "").strip()[:500]

        with db:
            if action == "return":
                db.execute(
                    "UPDATE content_versions SET status = 'returned', note = ? WHERE id = ?",
                    (comment or version["note"], version_id),
                )
                db.execute("UPDATE units SET status = 'published' WHERE id = ?", (unit["id"],))
                store.log_event(db, g.user["id"], "twg_return", f"unit {unit['id']}: {comment}")
                flash("Returned to the maintainer with your comments.", "ok")
            else:
                proposal = json.loads(version["snapshot"])
                db.execute(
                    "UPDATE units SET title_rw = ?, title_en = ?, version = ?,"
                    " status = 'published', updated_at = ? WHERE id = ?",
                    (proposal["title_rw"], proposal["title_en"], version["version"],
                     store.now(), unit["id"]),
                )
                for screen in proposal["screens"]:
                    db.execute(
                        "UPDATE screens SET text_rw = ?, text_en = ? WHERE id = ? AND unit_id = ?",
                        (screen["text_rw"], screen["text_en"], screen["id"], unit["id"]),
                    )
                db.execute(
                    "UPDATE content_versions SET status = 'published', snapshot = ? WHERE id = ?",
                    (store.snapshot_unit(db, unit["id"]), version_id),
                )
                store.log_event(db, g.user["id"], "twg_approve",
                                f"unit {unit['id']} v{version['version']}")
                flash("Approved and published to CHWs.", "ok")
        return redirect(url_for("studio"))

    @app.route("/studio/units/<int:unit_id>/versions")
    @login_required("maintainer", "admin")
    def studio_versions(unit_id):
        db = store.get_db()
        unit = db.execute("SELECT * FROM units WHERE id = ?", (unit_id,)).fetchone()
        if unit is None:
            abort(404)
        versions = db.execute(
            "SELECT v.*, u.full_name FROM content_versions v"
            " LEFT JOIN users u ON u.id = v.by_user_id"
            " WHERE v.unit_id = ? ORDER BY v.id DESC", (unit_id,)
        ).fetchall()
        return render_template("studio/versions.html", unit=unit, versions=versions)

    # FR 11.2 — pilot feedback and the revision log that feeds the next sprint.
    @app.route("/studio/feedback", methods=["GET", "POST"])
    @login_required("maintainer", "admin")
    def studio_feedback():
        db = store.get_db()
        if request.method == "POST":
            note = request.form.get("note", "").strip()
            if note:
                with db:
                    db.execute(
                        "INSERT INTO revision_log (feedback_id, unit_id, note, by_user_id, at)"
                        " VALUES (?, ?, ?, ?, ?)",
                        (request.form.get("feedback_id") or None,
                         request.form.get("unit_id") or None,
                         note[:500], g.user["id"], store.now()),
                    )
                flash("Added to the revision log.", "ok")
            return redirect(url_for("studio_feedback"))

        items = db.execute(
            "SELECT f.*, un.title_en, un.title_rw, m.code FROM feedback f"
            " JOIN units un ON un.id = f.unit_id JOIN modules m ON m.id = un.module_id"
            " ORDER BY f.at DESC LIMIT 100"
        ).fetchall()
        revisions = db.execute(
            "SELECT r.*, u.full_name FROM revision_log r LEFT JOIN users u ON u.id = r.by_user_id"
            " ORDER BY r.id DESC LIMIT 50"
        ).fetchall()
        return render_template("studio/feedback.html", items=items, revisions=revisions)

    # ---------------------------------------------------------------- admin
    # FR 12.1 — roles and cohorts. No self-registration (Business Rules).
    @app.route("/admin/users", methods=["GET", "POST"])
    @login_required("admin")
    def admin_users():
        db = store.get_db()
        if request.method == "POST":
            f = request.form
            username = f.get("username", "").strip().lower()
            password = f.get("password", "")
            pin = f.get("pin", "").strip()
            role = f.get("role")
            errors = []
            if not username or not username.replace("_", "").replace(".", "").isalnum():
                errors.append("Username can only use letters, numbers, dots and underscores.")
            if len(password) < 6:
                errors.append("Password must be at least 6 characters.")
            if role not in store.ROLES:
                errors.append("Choose a role.")
            if not f.get("full_name", "").strip():
                errors.append("Full name is required.")
            if pin and not (pin.isdigit() and 4 <= len(pin) <= 6):
                errors.append("A PIN must be 4 to 6 digits.")
            if role == "chw" and not pin:
                errors.append("A CHW needs a PIN so they can sign in offline.")
            if not errors and db.execute(
                "SELECT 1 FROM users WHERE username = ?", (username,)
            ).fetchone():
                errors.append("That username is already taken.")

            if errors:
                for e in errors:
                    flash(e, "error")
            else:
                salt = secrets.token_hex(8) if pin else None
                with db:
                    db.execute(
                        "INSERT INTO users (username, password_hash, pin_hash, pin_salt, pin_check,"
                        " full_name, role, cadre, district, sector, cohort_id, language, created_at)"
                        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (username, generate_password_hash(password),
                         generate_password_hash(pin) if pin else None, salt,
                         store.pin_digest(salt, pin) if pin else None,
                         f["full_name"].strip(), role,
                         f.get("cadre") if role == "supervisor" else None,
                         f.get("district", "").strip(), f.get("sector", "").strip(),
                         f.get("cohort_id") or None,
                         f.get("language") if f.get("language") in SUPPORTED
                         else ("rw" if role == "chw" else "en"),
                         store.now()),
                    )
                    store.log_event(db, g.user["id"], "create_account", f"{role} {username}")
                flash(f"Account created for {username}.", "ok")
                return redirect(url_for("admin_users"))

        users = db.execute("SELECT u.*, c.name AS cohort FROM users u"
                           " LEFT JOIN cohorts c ON c.id = u.cohort_id"
                           " ORDER BY u.role, u.full_name").fetchall()
        cohorts = db.execute("SELECT * FROM cohorts ORDER BY name").fetchall()
        return render_template("admin/users.html", users=users, cohorts=cohorts,
                               roles=store.ROLES)

    @app.route("/admin/users/<int:user_id>/toggle", methods=["POST"])
    @login_required("admin")
    def admin_toggle(user_id):
        if user_id == g.user["id"]:
            flash("You can't switch off your own account.", "error")
            return redirect(url_for("admin_users"))
        db = store.get_db()
        with db:
            db.execute("UPDATE users SET active = 1 - active WHERE id = ?", (user_id,))
            store.log_event(db, g.user["id"], "toggle_account", str(user_id))
        return redirect(url_for("admin_users"))

    @app.route("/admin/cohorts", methods=["GET", "POST"])
    @login_required("admin")
    def admin_cohorts():
        db = store.get_db()
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            district = request.form.get("district", "").strip()
            if not name or not district:
                flash("A cohort needs a name and a district.", "error")
            elif db.execute("SELECT 1 FROM cohorts WHERE name = ?", (name,)).fetchone():
                flash("That cohort already exists.", "error")
            else:
                with db:
                    db.execute(
                        "INSERT INTO cohorts (name, district, health_centre, created_at)"
                        " VALUES (?, ?, ?, ?)",
                        (name, district, request.form.get("health_centre", "").strip(),
                         store.now()),
                    )
                    store.log_event(db, g.user["id"], "create_cohort", name)
                flash("Cohort created.", "ok")
            return redirect(url_for("admin_cohorts"))

        cohorts = db.execute(
            "SELECT c.*, (SELECT COUNT(*) FROM users u WHERE u.cohort_id = c.id) AS members"
            " FROM cohorts c ORDER BY c.name"
        ).fetchall()
        return render_template("admin/cohorts.html", cohorts=cohorts)

    # FR 4.3 — only an RBC administrator sets a module's pass mark.
    @app.route("/admin/passmarks", methods=["GET", "POST"])
    @login_required("admin")
    def admin_passmarks():
        db = store.get_db()
        if request.method == "POST":
            module_id = request.form.get("module_id")
            try:
                mark = int(request.form.get("pass_mark", ""))
                attempts = int(request.form.get("max_attempts", ""))
            except ValueError:
                flash("Pass mark and attempts must be numbers.", "error")
                return redirect(url_for("admin_passmarks"))
            if not 0 < mark <= 100 or not 1 <= attempts <= 10:
                flash("Pass mark must be 1-100 and attempts 1-10.", "error")
                return redirect(url_for("admin_passmarks"))
            module = db.execute("SELECT * FROM modules WHERE id = ?", (module_id,)).fetchone()
            if module is None:
                abort(404)
            with db:
                db.execute("UPDATE modules SET pass_mark = ?, max_attempts = ? WHERE id = ?",
                           (mark, attempts, module_id))
                store.log_event(db, g.user["id"], "change_pass_mark",
                                f"{module['code']}: {module['pass_mark']}% -> {mark}%, "
                                f"attempts {module['max_attempts']} -> {attempts}")
            flash(f"{module['code']} pass mark set to {mark}%.", "ok")
            return redirect(url_for("admin_passmarks"))

        modules = db.execute("SELECT * FROM modules ORDER BY position").fetchall()
        return render_template("admin/passmarks.html", modules=modules)

    # FR 12.2 / NFR 13
    @app.route("/admin/log")
    @login_required("admin")
    def admin_log():
        rows = store.get_db().execute(
            "SELECT a.*, u.username FROM audit_log a LEFT JOIN users u ON u.id = a.user_id"
            " ORDER BY a.id DESC LIMIT 300"
        ).fetchall()
        return render_template("admin/log.html", rows=rows)

    # ------------------------------------------------------- offline support
    @app.route("/sw.js")
    def service_worker():
        """Served from the root so the worker's scope covers the whole site.
        A worker under /static/ could only control /static/."""
        response = send_from_directory(
            os.path.join(app.static_folder, "js"), "sw.js", mimetype="text/javascript"
        )
        response.headers["Cache-Control"] = "no-cache"
        response.headers["Service-Worker-Allowed"] = "/"
        return response

    @app.route("/offline-shell")
    def offline_shell():
        """The page the worker serves for any navigation it cannot reach the
        server for. It renders no user data — shell.js rebuilds the screen from
        IndexedDB, so a copy cached while one CHW was signed in can never leak
        into another's session."""
        config = json.dumps({"strings": STRINGS, "unit_kb": UNIT_PACKAGE_KB})
        response = app.make_response(render_template("offline_shell.html", config_json=config))
        response.headers["Cache-Control"] = "no-cache"
        return response

    @app.route("/api/ping")
    def api_ping():
        """Cheap reachability check. navigator.onLine only proves a link exists,
        not that this server answers — a phone on a captive Wi-Fi reports online."""
        return jsonify({"ok": True, "time": store.now()})

    @app.route("/api/bootstrap")
    def api_bootstrap():
        """Everything the signed-in user needs to work with no connection."""
        if g.user is None:
            return jsonify({"error": "signed out"}), 401
        db = store.get_db()
        uid, role = g.user["id"], g.user["role"]

        modules = [dict(r) for r in published_modules(db)]
        module_ids = [m["id"] for m in modules]
        if not module_ids:
            placeholders = "(0)"
        else:
            placeholders = "(" + ",".join("?" * len(module_ids)) + ")"

        units = db.execute(
            f"SELECT * FROM units WHERE module_id IN {placeholders} ORDER BY module_id, position",
            module_ids,
        ).fetchall()
        unit_ids = [u["id"] for u in units]
        u_place = "(" + ",".join("?" * len(unit_ids)) + ")" if unit_ids else "(0)"

        screens = db.execute(
            f"SELECT * FROM screens WHERE unit_id IN {u_place} ORDER BY unit_id, position",
            unit_ids,
        ).fetchall()
        # The answer key travels to the phone on purpose: FR 4.2 requires a
        # post-test to be marked instantly with no connection, which is only
        # possible if the device holds the correct answers. The server re-marks
        # every attempt on sync rather than trusting the score it is sent.
        questions = db.execute(
            f"SELECT * FROM questions WHERE unit_id IN {u_place} ORDER BY unit_id, position",
            unit_ids,
        ).fetchall()
        aids = db.execute(
            f"SELECT * FROM job_aids WHERE module_id IN {placeholders}", module_ids
        ).fetchall()
        checklist_items = db.execute(
            f"SELECT * FROM checklist_items WHERE module_id IN {placeholders} ORDER BY position",
            module_ids,
        ).fetchall()
        scenarios = db.execute(
            f"SELECT * FROM scenarios WHERE module_id IN {placeholders} ORDER BY position",
            module_ids,
        ).fetchall()

        if role == "chw":
            attempts = db.execute("SELECT * FROM attempts WHERE user_id = ?", (uid,)).fetchall()
            progress = db.execute(
                "SELECT * FROM unit_progress WHERE user_id = ?", (uid,)
            ).fetchall()
            certificates = db.execute(
                "SELECT * FROM certificates WHERE user_id = ?", (uid,)
            ).fetchall()
            checklists = db.execute(
                "SELECT * FROM checklist_records WHERE chw_id = ?", (uid,)
            ).fetchall()
            cohort = []
        else:
            cohort_rows = cohort_scope(db, g.user) if role in CONSOLE_ROLES else []
            cohort = [
                {"id": c["id"], "full_name": c["full_name"], "district": c["district"],
                 "sector": c["sector"]}
                for c in cohort_rows
            ]
            ids = [c["id"] for c in cohort_rows]
            c_place = "(" + ",".join("?" * len(ids)) + ")" if ids else "(0)"
            attempts = db.execute(
                f"SELECT * FROM attempts WHERE user_id IN {c_place}", ids
            ).fetchall()
            progress = []
            certificates = []
            checklists = db.execute(
                f"SELECT * FROM checklist_records WHERE chw_id IN {c_place}", ids
            ).fetchall()

        return jsonify({
            "user": {
                "id": uid, "username": g.user["username"], "full_name": g.user["full_name"],
                "role": role, "cadre": g.user["cadre"], "district": g.user["district"],
                "language": g.user["language"],
                # Lets the offline shell check the app-lock PIN with no
                # connection (FR 1.2). It is an app lock, not the authentication
                # boundary — the session cookie is. See the README.
                "pin_salt": g.user["pin_salt"],
                "pin_check": g.user["pin_check"],
            },
            "modules": modules,
            "units": [dict(r) for r in units],
            "screens": [dict(r) for r in screens],
            "questions": [dict(r) for r in questions],
            "job_aids": [dict(r) for r in aids],
            "checklist_items": [dict(r) for r in checklist_items],
            "scenarios": [dict(r) for r in scenarios],
            "attempts": [dict(r) for r in attempts],
            "progress": [dict(r) for r in progress],
            "certificates": [dict(r) for r in certificates],
            "checklists": [dict(r) for r in checklists],
            "cohort": cohort,
            "unit_kb": UNIT_PACKAGE_KB,
            "server_time": store.now(),
        })

    # FR 2.1, FR 2.3 — a module package, downloadable one unit at a time so a
    # dropped connection costs little, and resumable from the last unit the
    # phone confirmed rather than restarting from zero.
    @app.route("/api/package/<int:module_id>")
    def api_package(module_id):
        if g.user is None:
            return jsonify({"error": "signed out"}), 401
        db = store.get_db()
        module = db.execute(
            "SELECT * FROM modules WHERE id = ? AND status = 'published'", (module_id,)
        ).fetchone()
        if module is None:
            return jsonify({"error": "no such published module"}), 404

        units = module_units(db, module_id)
        try:
            offset = max(0, int(request.args.get("from", 0)))
        except ValueError:
            offset = 0
        chunk = units[offset:offset + 1]

        payload = {
            "module": dict(module),
            "total_units": len(units),
            "from": offset,
            "next": offset + 1 if offset + 1 < len(units) else None,
            "units": [dict(u) for u in chunk],
            "screens": [], "questions": [],
        }
        for unit in chunk:
            payload["screens"] += [dict(r) for r in db.execute(
                "SELECT * FROM screens WHERE unit_id = ? ORDER BY position", (unit["id"],))]
            payload["questions"] += [dict(r) for r in db.execute(
                "SELECT * FROM questions WHERE unit_id = ? ORDER BY position", (unit["id"],))]
        return jsonify(payload)

    # ------------------------------------------------------------ sync replay

    def _sync_attempt(db, user, payload):
        """Replay one test submitted offline.

        Idempotent on client_uuid, and the score is recomputed here rather than
        trusted from the phone. A submitted result is never overwritten
        (Business Rules), so a late duplicate loses — but the phone keeps its
        own copy, and nothing is silently destroyed.
        """
        uuid = payload.get("client_uuid")
        unit_id = payload.get("unit_id")
        if not uuid or not unit_id:
            return "failed", "missing client_uuid or unit_id"
        if db.execute("SELECT 1 FROM attempts WHERE client_uuid = ?", (uuid,)).fetchone():
            return "duplicate", None

        unit = db.execute("SELECT * FROM units WHERE id = ?", (unit_id,)).fetchone()
        if unit is None or unit["kind"] not in ("pretest", "posttest"):
            return "failed", "that test no longer exists"
        module = db.execute("SELECT * FROM modules WHERE id = ?", (unit["module_id"],)).fetchone()

        if unit["kind"] == "pretest" and db.execute(
            "SELECT 1 FROM attempts WHERE user_id = ? AND unit_id = ?", (user["id"], unit_id)
        ).fetchone():
            return "duplicate", None

        answers = payload.get("answers") or {}
        _, score, total, pct, passed, attempt_no = _mark(
            db, unit, answers, user["id"], module, unit["kind"]
        )
        db.execute(
            "INSERT INTO attempts (user_id, module_id, unit_id, kind, attempt_no, score, total,"
            " pct, passed, pass_mark, answers, submitted_at, client_uuid, sync_status)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'SYNCED')",
            (user["id"], module["id"], unit_id, unit["kind"], attempt_no, score, total, pct,
             passed, module["pass_mark"], json.dumps(answers),
             payload.get("submitted_at") or store.now(), uuid),
        )
        if passed:
            maybe_issue_certificate(db, user["id"], module["id"])
        return "applied", None

    def _sync_progress(db, user, payload):
        unit_id = payload.get("unit_id")
        if not unit_id:
            return "failed", "missing unit_id"
        if db.execute("SELECT 1 FROM units WHERE id = ?", (unit_id,)).fetchone() is None:
            return "failed", "that unit no longer exists"
        last = int(payload.get("last_screen") or 0)
        done = 1 if payload.get("done") else 0
        _save_progress(db, user["id"], unit_id, last, done, synced=True)
        return "applied", None

    def _sync_checklist(db, user, payload):
        """FR 5 replay. Only a console role may record a checklist, and only
        against a CHW inside their own scope."""
        uuid = payload.get("client_uuid")
        chw_id = payload.get("chw_id")
        module_id = payload.get("module_id")
        if not uuid or not chw_id or not module_id:
            return "failed", "missing client_uuid, chw_id or module_id"
        if db.execute("SELECT 1 FROM checklist_records WHERE client_uuid = ?", (uuid,)).fetchone():
            return "duplicate", None
        if chw_id not in {u["id"] for u in cohort_scope(db, user)}:
            return "failed", "that CHW is not in your cohort"

        items = payload.get("items") or {}
        valid = {str(r["id"]) for r in db.execute(
            "SELECT id FROM checklist_items WHERE module_id = ?", (module_id,))}
        if not valid:
            return "failed", "that module has no checklist"
        complete = 1 if valid and all(items.get(i) for i in valid) else 0

        db.execute(
            "INSERT INTO checklist_records (chw_id, observer_id, module_id, items, complete,"
            " observed_at, client_uuid, sync_status) VALUES (?, ?, ?, ?, ?, ?, ?, 'SYNCED')"
            " ON CONFLICT (chw_id, module_id) DO UPDATE SET observer_id = excluded.observer_id,"
            " items = excluded.items, complete = excluded.complete,"
            " observed_at = excluded.observed_at, client_uuid = excluded.client_uuid,"
            " sync_status = 'SYNCED'",
            (chw_id, user["id"], module_id, json.dumps(items), complete,
             payload.get("observed_at") or store.now(), uuid),
        )
        if complete:
            maybe_issue_certificate(db, chw_id, module_id)
        return "applied", None

    def _sync_feedback(db, user, payload):
        uuid = payload.get("client_uuid")
        if not uuid:
            return "failed", "missing client_uuid"
        if db.execute("SELECT 1 FROM feedback WHERE client_uuid = ?", (uuid,)).fetchone():
            return "duplicate", None
        try:
            rating = int(payload.get("rating") or 0)
        except (TypeError, ValueError):
            return "failed", "rating must be a number"
        if rating not in (1, 2, 3):
            return "failed", "rating must be 1, 2 or 3"
        db.execute(
            "INSERT INTO feedback (user_id, unit_id, rating, comment, at, client_uuid, sync_status)"
            " VALUES (?, ?, ?, ?, ?, ?, 'SYNCED')",
            (user["id"], payload.get("unit_id"), rating,
             str(payload.get("comment") or "")[:500],
             payload.get("at") or store.now(), uuid),
        )
        return "applied", None

    def _sync_practice(db, user, payload):
        """A practice report syncs so RBC can see how CHWs are doing in the
        simulator. FR 7.3 still holds: nothing here reaches a real channel."""
        uuid = payload.get("client_uuid")
        scenario_id = payload.get("scenario_id")
        if not uuid or not scenario_id:
            return "failed", "missing client_uuid or scenario_id"
        if db.execute("SELECT 1 FROM practice_reports WHERE client_uuid = ?", (uuid,)).fetchone():
            return "duplicate", None
        scenario = db.execute("SELECT * FROM scenarios WHERE id = ?", (scenario_id,)).fetchone()
        if scenario is None:
            return "failed", "that scenario no longer exists"
        decision = 1 if payload.get("decision") else 0
        db.execute(
            "INSERT INTO practice_reports (user_id, scenario_id, decision, channel, message,"
            " correct, at, client_uuid, sync_status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'SYNCED')",
            (user["id"], scenario_id, decision, str(payload.get("channel") or "")[:40],
             str(payload.get("message") or "")[:600],
             1 if decision == scenario["should_report"] else 0,
             payload.get("at") or store.now(), uuid),
        )
        return "applied", None

    # FR 8.2, FR 8.4 — replay the phone's outbox in batches, each item reported
    # on separately so one bad record cannot block the rest, and the phone only
    # clears an item this server has confirmed.
    @app.route("/api/sync", methods=["POST"])
    def api_sync():
        if g.user is None:
            return jsonify({"error": "signed out"}), 401

        body = request.get_json(silent=True) or {}
        items = body.get("items") or []
        if not isinstance(items, list):
            return jsonify({"error": "items must be a list"}), 400

        db = store.get_db()
        user = g.user
        handlers = {
            "attempt": _sync_attempt,
            "progress": _sync_progress,
            "checklist": _sync_checklist,
            "feedback": _sync_feedback,
            "practice": _sync_practice,
        }
        role_gate = {
            "checklist": CONSOLE_ROLES,
            "attempt": ("chw",),
            "progress": ("chw",),
            "feedback": ("chw",),
            "practice": ("chw",),
        }

        out = []
        applied = 0
        for item in items[:200]:
            uuid = item.get("uuid")
            entity = item.get("entity")
            payload = item.get("payload") or {}
            try:
                with db:  # each item commits on its own (FR 8.4)
                    handler = handlers.get(entity)
                    if handler is None:
                        status, error = "failed", f"unknown entity {entity!r}"
                    elif user["role"] not in role_gate.get(entity, ()):
                        status, error = "failed", f"your role cannot sync {entity}"
                    else:
                        status, error = handler(db, user, payload)
            except Exception as exc:                      # noqa: BLE001 — per item
                status, error = "failed", str(exc)
            if status == "applied":
                applied += 1
            out.append({"uuid": uuid, "status": status, "error": error})

        if applied:
            with db:
                store.log_event(db, user["id"], "sync", f"{applied} record(s) accepted")

        return jsonify({"results": out, "server_time": store.now()})

    @app.errorhandler(403)
    def forbidden(_e):
        return render_template("error.html", code=403,
                               message="You don't have access to that page."), 403

    @app.errorhandler(404)
    def not_found(_e):
        return render_template("error.html", code=404, message="That page doesn't exist."), 404


def _save_progress(db, user_id, unit_id, last_screen, done, synced=False):
    """FR 3.2 — remember the exact screen, so reopening resumes there.

    `last_screen` only ever moves forward: a CHW flicking back to re-listen to
    screen 1 must not lose their place at screen 6.
    """
    status = "SYNCED" if synced else "PENDING"
    with db:
        db.execute(
            "INSERT INTO unit_progress (user_id, unit_id, last_screen, done, updated_at, sync_status)"
            " VALUES (?, ?, ?, ?, ?, ?)"
            " ON CONFLICT (user_id, unit_id) DO UPDATE SET"
            " last_screen = MAX(unit_progress.last_screen, excluded.last_screen),"
            " done = MAX(unit_progress.done, excluded.done),"
            " updated_at = excluded.updated_at, sync_status = excluded.sync_status",
            (user_id, unit_id, last_screen, done, store.now(), status),
        )
