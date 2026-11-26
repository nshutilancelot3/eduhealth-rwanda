"""Sign-in, roles, access control, learning, assessment and administration."""
from conftest import answers_for, ids, login, post, token, user_id

from eduhealth import db as store


# --------------------------------------------------------------- sign in

def test_signed_out_goes_to_login(client):
    assert client.get("/", follow_redirects=True).request.path == "/login"


def test_there_is_no_self_registration(client):
    """Business rule: only RBC or a district administrator creates accounts."""
    assert client.get("/register").status_code == 404
    assert client.get("/signup").status_code == 404
    # A POST is refused before routing by the CSRF guard, so 400 counts too.
    assert client.post("/register").status_code in (400, 404, 405)


def test_chw_signs_in_and_lands_on_learn(client):
    res = login(client, "chw", "1234")
    assert res.status_code == 200
    assert b"Muraho" in res.data or b"Hello" in res.data


def test_wrong_password_is_refused(client):
    res = login(client, "chw", "wrong")
    assert b"si byo" in res.data.lower() or b"wrong" in res.data.lower()
    assert client.get("/learn").status_code == 302


def test_switched_off_account_cannot_sign_in(client, app):
    with app.app_context():
        conn = store.get_db()
        with conn:
            conn.execute("UPDATE users SET active = 0 WHERE username = 'chw'")
    login(client, "chw", "1234")
    assert client.get("/learn").status_code == 302


def test_post_without_csrf_token_is_rejected(client):
    login(client, "chw", "1234")
    assert client.post("/logout", data={}).status_code == 400


def test_pin_sign_in_works_after_an_online_sign_in(client):
    """FR 1.2 — the PIN screen is offered only once this device knows the user."""
    login(client, "chw", "1234")
    post(client, "/logout")
    res = post(client, "/pin", pin="1234")
    assert client.get("/learn").status_code == 200
    assert res.status_code == 200


def test_wrong_pin_is_refused(client):
    login(client, "chw", "1234")
    post(client, "/logout")
    post(client, "/pin", pin="9999")
    assert client.get("/learn").status_code == 302


# ---------------------------------------------------------- access control

def test_chw_cannot_open_the_console(client):
    login(client, "chw", "1234")
    assert client.get("/console").status_code == 403


def test_chw_cannot_open_the_studio_or_admin(client):
    login(client, "chw", "1234")
    assert client.get("/studio").status_code == 403
    assert client.get("/admin/users").status_code == 403


def test_maintainer_cannot_open_admin_accounts(client):
    login(client, "rbc", "rbc12345")
    assert client.get("/admin/users").status_code == 403


def test_supervisor_cannot_open_the_studio(client):
    login(client, "supervisor", "super123")
    assert client.get("/studio").status_code == 403


def test_supervisor_sees_only_their_own_cohort(client, app):
    """Security requirement: supervisors see the cohort assigned to them."""
    login(client, "supervisor", "super123")
    other = user_id(app, "chw3")        # Nyagatare, a different cohort
    assert client.get(f"/console/chw/{other}").status_code == 403
    mine = user_id(app, "chw")
    assert client.get(f"/console/chw/{mine}").status_code == 200


def test_animal_health_officer_is_scoped_to_their_sector(client, app):
    login(client, "vet", "vet123")
    assert client.get(f"/console/chw/{user_id(app, 'chw3')}").status_code == 200
    assert client.get(f"/console/chw/{user_id(app, 'chw')}").status_code == 403


# ------------------------------------------------------- learning and tests

def test_unit_player_opens_and_shows_one_screen(client, app):
    login(client, "chw", "1234")
    res = client.get(f"/units/{ids(app)['unit']}")
    assert res.status_code == 200
    assert b"class=\"steps\"" in res.data


def test_progress_resumes_at_the_saved_screen(client, app):
    """FR 3.2 — reopening a unit lands on the screen the CHW stopped at."""
    unit = ids(app)["unit"]
    login(client, "chw", "1234")
    post(client, f"/units/{unit}/progress", last_screen=2, done=0)
    res = client.get(f"/units/{unit}")
    assert b"Screen 3" in res.data or b"Urupapuro 3" in res.data


def test_progress_never_moves_backwards(client, app):
    """Flicking back to re-listen must not lose the furthest point reached."""
    unit = ids(app)["unit"]
    login(client, "chw", "1234")
    post(client, f"/units/{unit}/progress", last_screen=3, done=0)
    post(client, f"/units/{unit}/progress", last_screen=1, done=0)
    with app.app_context():
        row = store.get_db().execute(
            "SELECT last_screen FROM unit_progress WHERE unit_id = ?", (unit,)
        ).fetchone()
    assert row["last_screen"] == 3


def test_finishing_a_unit_marks_it_done(client, app):
    unit = ids(app)["unit"]
    login(client, "chw", "1234")
    post(client, f"/units/{unit}/progress", last_screen=3, done=1)
    with app.app_context():
        row = store.get_db().execute(
            "SELECT done FROM unit_progress WHERE unit_id = ?", (unit,)
        ).fetchone()
    assert row["done"] == 1


def test_pretest_is_marked_and_stored_as_a_baseline(client, app):
    key = ids(app)
    login(client, "chw", "1234")
    res = post(client, f"/tests/{key['pretest']}", **answers_for(app, key["pretest"]))
    assert b"100%" in res.data
    with app.app_context():
        row = store.get_db().execute(
            "SELECT * FROM attempts WHERE unit_id = ?", (key["pretest"],)
        ).fetchone()
    assert row["kind"] == "pretest" and row["pct"] == 100


def test_pretest_is_taken_only_once(client, app):
    """FR 4.1 — it is a baseline, so a second submission must not replace it."""
    key = ids(app)
    login(client, "chw", "1234")
    post(client, f"/tests/{key['pretest']}", **answers_for(app, key["pretest"], correct=False))
    post(client, f"/tests/{key['pretest']}", **answers_for(app, key["pretest"], correct=True))
    with app.app_context():
        rows = store.get_db().execute(
            "SELECT * FROM attempts WHERE unit_id = ?", (key["pretest"],)
        ).fetchall()
    assert len(rows) == 1


def test_posttest_is_locked_until_the_pretest_is_done(client, app):
    key = ids(app)
    login(client, "chw", "1234")
    res = client.get(f"/tests/{key['posttest']}", follow_redirects=True)
    assert b"mbere" in res.data or b"pre-test" in res.data.lower()
    with app.app_context():
        rows = store.get_db().execute(
            "SELECT * FROM attempts WHERE unit_id = ?", (key["posttest"],)
        ).fetchall()
    assert rows == []


def test_posttest_passes_at_or_above_the_pass_mark(client, app):
    key = ids(app)
    login(client, "chw", "1234")
    post(client, f"/tests/{key['pretest']}", **answers_for(app, key["pretest"]))
    post(client, f"/tests/{key['posttest']}", **answers_for(app, key["posttest"]))
    with app.app_context():
        row = store.get_db().execute(
            "SELECT * FROM attempts WHERE unit_id = ?", (key["posttest"],)
        ).fetchone()
    assert row["passed"] == 1 and row["pct"] >= key["pass_mark"]


def test_a_failed_posttest_is_recorded_and_not_passed(client, app):
    key = ids(app)
    login(client, "chw", "1234")
    post(client, f"/tests/{key['pretest']}", **answers_for(app, key["pretest"]))
    res = post(client, f"/tests/{key['posttest']}",
               **answers_for(app, key["posttest"], correct=False))
    assert b"0%" in res.data
    with app.app_context():
        row = store.get_db().execute(
            "SELECT * FROM attempts WHERE unit_id = ?", (key["posttest"],)
        ).fetchone()
    assert row["passed"] == 0


def test_an_incomplete_test_is_refused(client, app):
    key = ids(app)
    login(client, "chw", "1234")
    res = post(client, f"/tests/{key['pretest']}")
    assert b"byose" in res.data or b"every question" in res.data
    with app.app_context():
        assert store.get_db().execute("SELECT COUNT(*) FROM attempts").fetchone()[0] == 0


def test_retakes_run_out(client, app):
    """FR 4.4 — retakes are limited to what RBC configured."""
    key = ids(app)
    login(client, "chw", "1234")
    post(client, f"/tests/{key['pretest']}", **answers_for(app, key["pretest"]))
    wrong = answers_for(app, key["posttest"], correct=False)
    for _ in range(3):
        post(client, f"/tests/{key['posttest']}", **wrong)
    res = client.get(f"/tests/{key['posttest']}", follow_redirects=True)
    assert b"Nta mahirwe" in res.data or b"No attempts" in res.data


def test_a_supervisor_can_grant_one_more_attempt(client, app):
    """Results are never edited, but one extra attempt can be granted and logged."""
    key = ids(app)
    chw = user_id(app, "chw")
    login(client, "chw", "1234")
    post(client, f"/tests/{key['pretest']}", **answers_for(app, key["pretest"]))
    wrong = answers_for(app, key["posttest"], correct=False)
    for _ in range(3):
        post(client, f"/tests/{key['posttest']}", **wrong)

    sup = app.test_client()
    login(sup, "supervisor", "super123")
    post(sup, f"/console/chw/{chw}/extra/{key['module']}", reason="Phone died mid-test")

    assert client.get(f"/tests/{key['posttest']}").status_code == 200
    with app.app_context():
        logged = store.get_db().execute(
            "SELECT COUNT(*) FROM audit_log WHERE event = 'grant_extra_attempt'"
        ).fetchone()[0]
    assert logged == 1


def test_a_submitted_result_is_never_edited(client, app):
    """Each attempt is a new row; nothing overwrites an earlier score."""
    key = ids(app)
    login(client, "chw", "1234")
    post(client, f"/tests/{key['pretest']}", **answers_for(app, key["pretest"]))
    post(client, f"/tests/{key['posttest']}", **answers_for(app, key["posttest"], correct=False))
    post(client, f"/tests/{key['posttest']}", **answers_for(app, key["posttest"], correct=True))
    with app.app_context():
        rows = store.get_db().execute(
            "SELECT pct, attempt_no FROM attempts WHERE unit_id = ? ORDER BY attempt_no",
            (key["posttest"],),
        ).fetchall()
    assert [r["attempt_no"] for r in rows] == [1, 2]
    assert rows[0]["pct"] == 0          # the first attempt is still on the record


# ------------------------------------------------- checklist and certificate

def test_certificate_needs_both_a_pass_and_a_complete_checklist(client, app):
    """FR 4.5 — a passing post-test alone is not enough."""
    key = ids(app)
    chw = user_id(app, "chw")
    login(client, "chw", "1234")
    post(client, f"/tests/{key['pretest']}", **answers_for(app, key["pretest"]))
    post(client, f"/tests/{key['posttest']}", **answers_for(app, key["posttest"]))

    with app.app_context():
        assert store.get_db().execute("SELECT COUNT(*) FROM certificates").fetchone()[0] == 0

    sup = app.test_client()
    login(sup, "supervisor", "super123")
    with app.app_context():
        items = store.get_db().execute(
            "SELECT id FROM checklist_items WHERE module_id = ?", (key["module"],)
        ).fetchall()
    post(sup, f"/console/chw/{chw}/checklist/{key['module']}",
         **{f"i{i['id']}": "1" for i in items})

    with app.app_context():
        cert = store.get_db().execute("SELECT * FROM certificates").fetchone()
    assert cert is not None and cert["user_id"] == chw


def test_a_partial_checklist_issues_no_certificate(client, app):
    key = ids(app)
    chw = user_id(app, "chw")
    login(client, "chw", "1234")
    post(client, f"/tests/{key['pretest']}", **answers_for(app, key["pretest"]))
    post(client, f"/tests/{key['posttest']}", **answers_for(app, key["posttest"]))

    sup = app.test_client()
    login(sup, "supervisor", "super123")
    with app.app_context():
        items = store.get_db().execute(
            "SELECT id FROM checklist_items WHERE module_id = ? ORDER BY position",
            (key["module"],),
        ).fetchall()
    post(sup, f"/console/chw/{chw}/checklist/{key['module']}", **{f"i{items[0]['id']}": "1"})

    with app.app_context():
        assert store.get_db().execute("SELECT COUNT(*) FROM certificates").fetchone()[0] == 0


def test_a_chw_cannot_read_another_chws_certificate(client, app):
    key = ids(app)
    chw = user_id(app, "chw")
    login(client, "chw", "1234")
    post(client, f"/tests/{key['pretest']}", **answers_for(app, key["pretest"]))
    post(client, f"/tests/{key['posttest']}", **answers_for(app, key["posttest"]))

    sup = app.test_client()
    login(sup, "supervisor", "super123")
    with app.app_context():
        items = store.get_db().execute(
            "SELECT id FROM checklist_items WHERE module_id = ?", (key["module"],)
        ).fetchall()
    post(sup, f"/console/chw/{chw}/checklist/{key['module']}",
         **{f"i{i['id']}": "1" for i in items})
    with app.app_context():
        cert = store.get_db().execute("SELECT id FROM certificates").fetchone()["id"]

    other = app.test_client()
    login(other, "chw2", "1234")
    assert other.get(f"/certificates/{cert}").status_code == 403


# ----------------------------------------------------- practice simulator

def test_practice_records_the_decision_and_never_transmits(client, app):
    """FR 7.3 — a practice report reaches the practice table and nowhere else."""
    login(client, "chw", "1234")
    with app.app_context():
        scenario = store.get_db().execute(
            "SELECT * FROM scenarios ORDER BY id LIMIT 1"
        ).fetchone()
    res = post(client, f"/practice/{scenario['id']}",
               decision="yes", channel="animal", message="Six goats, Nyamyumba, two days")
    assert b"KWITOZA" in res.data or b"PRACTICE" in res.data.upper()
    with app.app_context():
        row = store.get_db().execute("SELECT * FROM practice_reports").fetchone()
    assert row["correct"] == (1 if scenario["should_report"] else 0)


def test_practice_marks_a_routine_case_as_not_reportable(client, app):
    login(client, "chw", "1234")
    with app.app_context():
        scenario = store.get_db().execute(
            "SELECT * FROM scenarios WHERE should_report = 0 LIMIT 1"
        ).fetchone()
    post(client, f"/practice/{scenario['id']}", decision="yes", message="x")
    with app.app_context():
        row = store.get_db().execute("SELECT * FROM practice_reports").fetchone()
    assert row["correct"] == 0


def test_every_practice_screen_carries_the_practice_label(client, app):
    login(client, "chw", "1234")
    with app.app_context():
        scenario = store.get_db().execute("SELECT id FROM scenarios LIMIT 1").fetchone()
    for url in ["/practice", f"/practice/{scenario['id']}"]:
        assert b"practice-flag" in client.get(url).data


# ------------------------------------------------------------- job aids

def test_job_aid_shows_both_languages_on_the_printable_sheet(client, app):
    """FR 6.2 — one laminated sheet has to serve either reader."""
    from markupsafe import escape

    login(client, "chw", "1234")
    with app.app_context():
        aid = store.get_db().execute("SELECT * FROM job_aids LIMIT 1").fetchone()
    res = client.get(f"/job-aids/{aid['id']}/print")
    assert str(escape(aid["title_rw"])).encode() in res.data
    assert str(escape(aid["title_en"])).encode() in res.data


def test_job_aid_carries_the_no_touch_warning(client, app):
    """Safety requirement: the no-touch rule appears on the VHF job aid."""
    login(client, "chw", "1234")
    with app.app_context():
        aid = store.get_db().execute(
            "SELECT j.* FROM job_aids j JOIN modules m ON m.id = j.module_id WHERE m.code = 'M2'"
        ).fetchone()
    res = client.get(f"/job-aids/{aid['id']}")
    assert b"NO-TOUCH" in res.data or b"KUTAGIRA" in res.data


# -------------------------------------------------------------- feedback

def test_unit_feedback_is_stored(client, app):
    unit = ids(app)["unit"]
    login(client, "chw", "1234")
    post(client, f"/units/{unit}/feedback", rating=1, comment="The audio was too fast")
    with app.app_context():
        row = store.get_db().execute("SELECT * FROM feedback").fetchone()
    assert row["rating"] == 1 and "too fast" in row["comment"]


def test_an_out_of_range_rating_is_ignored(client, app):
    unit = ids(app)["unit"]
    login(client, "chw", "1234")
    post(client, f"/units/{unit}/feedback", rating=99, comment="x")
    with app.app_context():
        assert store.get_db().execute("SELECT COUNT(*) FROM feedback").fetchone()[0] == 0


# -------------------------------------------------------- administration

def test_admin_creates_an_account_and_it_is_logged(client, app):
    login(client, "admin", "admin123")
    post(client, "/admin/users", full_name="Nkurunziza Eric", username="chw9",
         password="secret123", pin="4321", role="chw", district="Rubavu", sector="Nyamyumba")
    with app.app_context():
        conn = store.get_db()
        user = conn.execute("SELECT * FROM users WHERE username = 'chw9'").fetchone()
        logged = conn.execute(
            "SELECT COUNT(*) FROM audit_log WHERE event = 'create_account'"
        ).fetchone()[0]
    assert user is not None and user["role"] == "chw"
    assert user["pin_hash"] and user["pin_salt"] and user["pin_check"]
    assert logged >= 1


def test_a_chw_account_must_have_a_pin(client, app):
    """Without a PIN a CHW could never sign in again with no connection."""
    login(client, "admin", "admin123")
    res = post(client, "/admin/users", full_name="No Pin", username="nopin",
               password="secret123", role="chw")
    assert b"PIN" in res.data
    with app.app_context():
        assert store.get_db().execute(
            "SELECT COUNT(*) FROM users WHERE username = 'nopin'").fetchone()[0] == 0


def test_a_duplicate_username_is_refused(client, app):
    login(client, "admin", "admin123")
    res = post(client, "/admin/users", full_name="Copy", username="chw",
               password="secret123", pin="1111", role="chw")
    assert b"already taken" in res.data


def test_admin_cannot_switch_off_their_own_account(client, app):
    login(client, "admin", "admin123")
    me = user_id(app, "admin")
    post(client, f"/admin/users/{me}/toggle")
    with app.app_context():
        assert store.get_db().execute(
            "SELECT active FROM users WHERE id = ?", (me,)).fetchone()["active"] == 1


def test_only_an_administrator_changes_a_pass_mark(client, app):
    """FR 4.3 and the business rule that goes with it."""
    key = ids(app)
    login(client, "supervisor", "super123")
    assert client.get("/admin/passmarks").status_code == 403

    admin = app.test_client()
    login(admin, "admin", "admin123")
    post(admin, "/admin/passmarks", module_id=key["module"], pass_mark=60, max_attempts=2)
    with app.app_context():
        conn = store.get_db()
        module = conn.execute("SELECT * FROM modules WHERE id = ?", (key["module"],)).fetchone()
        logged = conn.execute(
            "SELECT COUNT(*) FROM audit_log WHERE event = 'change_pass_mark'"
        ).fetchone()[0]
    assert module["pass_mark"] == 60 and module["max_attempts"] == 2 and logged == 1


def test_an_absurd_pass_mark_is_refused(client, app):
    key = ids(app)
    login(client, "admin", "admin123")
    post(client, "/admin/passmarks", module_id=key["module"], pass_mark=0, max_attempts=3)
    post(client, "/admin/passmarks", module_id=key["module"], pass_mark=250, max_attempts=3)
    with app.app_context():
        assert store.get_db().execute(
            "SELECT pass_mark FROM modules WHERE id = ?", (key["module"],)
        ).fetchone()["pass_mark"] == 80


def test_a_new_pass_mark_decides_later_attempts(client, app):
    key = ids(app)
    admin = app.test_client()
    login(admin, "admin", "admin123")
    post(admin, "/admin/passmarks", module_id=key["module"], pass_mark=25, max_attempts=3)

    login(client, "chw", "1234")
    post(client, f"/tests/{key['pretest']}", **answers_for(app, key["pretest"]))
    answers = answers_for(app, key["posttest"], correct=True)
    # Get one question wrong: 4/5 = 80%, under the old 80 boundary it still
    # passes, but the point is that the stored pass_mark is the new one.
    first = sorted(answers)[0]
    answers[first] = "a" if answers[first] != "a" else "b"
    post(client, f"/tests/{key['posttest']}", **answers)

    with app.app_context():
        row = store.get_db().execute(
            "SELECT * FROM attempts WHERE unit_id = ?", (key["posttest"],)
        ).fetchone()
    assert row["pass_mark"] == 25 and row["passed"] == 1


def test_admin_creates_a_cohort(client, app):
    login(client, "admin", "admin123")
    post(client, "/admin/cohorts", name="Rusizi — Mururu HC", district="Rusizi",
         health_centre="Mururu Health Centre")
    with app.app_context():
        assert store.get_db().execute(
            "SELECT COUNT(*) FROM cohorts WHERE name = 'Rusizi — Mururu HC'"
        ).fetchone()[0] == 1


def test_audit_log_is_visible_to_the_administrator(client, app):
    login(client, "admin", "admin123")
    assert b"seed_package" in client.get("/admin/log").data


# --------------------------------------------------------------- reports

def test_csv_export_is_anonymised(client, app):
    """Security requirement: exports for Pact carry no names."""
    login(client, "supervisor", "super123")
    body = client.get("/console/reports.csv").data.decode()
    assert "chw_ref" in body and "CHW-" in body
    assert "Uwase" not in body and "Habimana" not in body


def test_reports_show_the_pre_to_post_gain(client, app):
    key = ids(app)
    login(client, "chw", "1234")
    post(client, f"/tests/{key['pretest']}", **answers_for(app, key["pretest"], correct=False))
    post(client, f"/tests/{key['posttest']}", **answers_for(app, key["posttest"], correct=True))

    sup = app.test_client()
    login(sup, "supervisor", "super123")
    res = sup.get("/console/reports")
    assert b"+100" in res.data


def test_the_console_flags_a_chw_below_the_pass_mark(client, app):
    key = ids(app)
    login(client, "chw", "1234")
    post(client, f"/tests/{key['pretest']}", **answers_for(app, key["pretest"]))
    post(client, f"/tests/{key['posttest']}", **answers_for(app, key["posttest"], correct=False))

    sup = app.test_client()
    login(sup, "supervisor", "super123")
    assert b"flagged" in sup.get("/console").data


# -------------------------------------------------------------- language

def test_kinyarwanda_is_the_default_for_a_chw(client):
    login(client, "chw", "1234")
    assert b'lang="rw"' in client.get("/learn").data


def test_language_can_be_switched_to_english(client):
    login(client, "chw", "1234")
    client.get("/lang/en")
    assert b'lang="en"' in client.get("/learn").data


def test_each_user_gets_their_own_language_on_a_shared_phone(client, app):
    """FR 1.4 — a supervisor signing in after a CHW on a health centre device
    must not inherit the CHW's Kinyarwanda interface."""
    login(client, "chw", "1234")
    assert b'lang="rw"' in client.get("/learn").data
    post(client, "/logout")
    login(client, "supervisor", "super123")
    assert b'lang="en"' in client.get("/console").data


def test_an_explicit_language_choice_still_wins_for_the_session(client):
    login(client, "supervisor", "super123")
    client.get("/lang/rw")
    assert b'lang="rw"' in client.get("/console").data


def test_english_falls_back_when_a_translation_is_missing(client, app):
    """NFR 5 — a half-translated unit still renders rather than showing nothing."""
    unit = ids(app)["unit"]
    with app.app_context():
        conn = store.get_db()
        with conn:
            conn.execute("UPDATE units SET title_rw = '' WHERE id = ?", (unit,))
    login(client, "chw", "1234")
    res = client.get(f"/units/{unit}")
    assert res.status_code == 200
    assert b"What One Health means" in res.data
