"""The offline layer: the shell, the bootstrap, resumable packages and sync.

These are the tests that matter most, because offline is the normal mode rather
than a fallback (SRS 2.5). The behaviour they pin down:

  * the phone holds everything it needs to teach and mark a module;
  * a package download that drops resumes from the last confirmed unit;
  * replaying an outbox is idempotent, so a sync that fails half way is safe;
  * the server re-marks every attempt rather than trusting a score from a phone;
  * one bad record cannot block the rest of the batch.
"""
import json

from conftest import answers_for, ids, login, post, token, user_id

from eduhealth import db as store


def sync(client, items):
    return client.post(
        "/api/sync",
        data=json.dumps({"items": items}),
        content_type="application/json",
        headers={"X-EduHealth-Sync": "1"},
    )


def item(uuid, entity, payload, op="create"):
    return {"uuid": uuid, "entity": entity, "op": op, "payload": payload}


def correct_answers(app, unit_id):
    with app.app_context():
        rows = store.get_db().execute(
            "SELECT id, correct FROM questions WHERE unit_id = ? AND kind = 'test'", (unit_id,)
        ).fetchall()
    return {str(r["id"]): r["correct"] for r in rows}


# ----------------------------------------------------------- the shell

def test_service_worker_is_served_from_the_root_with_full_scope(client):
    """A worker under /static/ could only control /static/."""
    res = client.get("/sw.js")
    assert res.status_code == 200
    assert res.headers["Service-Worker-Allowed"] == "/"
    assert "javascript" in res.headers["Content-Type"]


def test_the_offline_shell_carries_no_user_data(client, app):
    """It is cached and served to whoever opens the app next, so a name or a
    score baked into it would leak between CHWs."""
    login(client, "chw", "1234")
    body = client.get("/offline-shell").data
    assert b"Uwase" not in body
    assert b"shell-main" in body
    assert b"no-cache" in client.get("/offline-shell").headers["Cache-Control"].encode()


def test_the_shell_ships_the_interface_strings(client):
    body = client.get("/offline-shell").data.decode()
    assert "practice_banner" in body     # so the practice label exists offline too
    assert "cert_pending_checklist" in body


def test_the_shell_does_not_reload_itself_in_a_loop(client):
    """Opening /offline-shell directly while online used to reload forever: the
    first probe succeeded, the shell reloaded to hand control back, and the new
    page probed again. It must only hand back from a path the server can serve."""
    body = client.get("/static/js/shell.js").data.decode()
    assert "location.pathname !== '/offline-shell'" in body


def test_the_api_is_never_cached_by_the_worker(client):
    """A cached /api/bootstrap would be a stale snapshot of another session."""
    worker = client.get("/sw.js").data.decode()
    assert "/api/" in worker and "network-only" in worker


# -------------------------------------------------------------- bootstrap

def test_bootstrap_requires_a_signed_in_user(client):
    assert client.get("/api/bootstrap").status_code == 401


def test_bootstrap_gives_a_chw_everything_needed_to_work_offline(client, app):
    login(client, "chw", "1234")
    data = client.get("/api/bootstrap").get_json()

    for key in ("modules", "units", "screens", "questions", "job_aids",
                "checklist_items", "scenarios"):
        assert data[key], f"{key} is empty"
    assert data["user"]["role"] == "chw"
    assert data["user"]["pin_salt"] and data["user"]["pin_check"]


def test_bootstrap_includes_the_answer_key_on_purpose(client, app):
    """FR 4.2 requires instant marking with no connection, which is only
    possible if the phone holds the correct answers. The server re-marks on
    sync rather than trusting the score it is sent — see the README."""
    login(client, "chw", "1234")
    questions = client.get("/api/bootstrap").get_json()["questions"]
    assert all("correct" in q for q in questions)


def test_bootstrap_sends_a_supervisor_their_cohort_only(client, app):
    login(client, "supervisor", "super123")
    cohort = client.get("/api/bootstrap").get_json()["cohort"]
    names = {c["full_name"] for c in cohort}
    assert "Uwase Marie Claire" in names
    assert "Mukandayisenga Alice" not in names       # a different cohort


def test_bootstrap_hides_unpublished_modules(client, app):
    with app.app_context():
        conn = store.get_db()
        with conn:
            conn.execute("UPDATE modules SET status = 'draft' WHERE code = 'M4'")
    login(client, "chw", "1234")
    codes = {m["code"] for m in client.get("/api/bootstrap").get_json()["modules"]}
    assert "M4" not in codes and "M1" in codes


# ------------------------------------------------- resumable package (FR 2.3)

def test_a_package_arrives_one_unit_at_a_time(client, app):
    key = ids(app)
    login(client, "chw", "1234")
    part = client.get(f"/api/package/{key['module']}").get_json()
    assert len(part["units"]) == 1
    assert part["from"] == 0
    assert part["next"] == 1
    assert part["total_units"] > 1
    assert part["screens"] or part["questions"]


def test_a_dropped_download_resumes_from_the_last_confirmed_unit(client, app):
    """The whole point: a lost connection costs one unit, not the module."""
    key = ids(app)
    login(client, "chw", "1234")
    first = client.get(f"/api/package/{key['module']}").get_json()
    resumed = client.get(f"/api/package/{key['module']}?from={first['next']}").get_json()
    assert resumed["from"] == first["next"]
    assert resumed["units"][0]["id"] != first["units"][0]["id"]


def test_the_last_chunk_reports_no_next(client, app):
    key = ids(app)
    login(client, "chw", "1234")
    total = client.get(f"/api/package/{key['module']}").get_json()["total_units"]
    last = client.get(f"/api/package/{key['module']}?from={total - 1}").get_json()
    assert last["next"] is None


def test_a_package_request_for_an_unpublished_module_is_refused(client, app):
    key = ids(app)
    with app.app_context():
        conn = store.get_db()
        with conn:
            conn.execute("UPDATE modules SET status = 'draft' WHERE id = ?", (key["module"],))
    login(client, "chw", "1234")
    assert client.get(f"/api/package/{key['module']}").status_code == 404


def test_a_package_needs_a_signed_in_user(client, app):
    assert client.get(f"/api/package/{ids(app)['module']}").status_code == 401


# ------------------------------------------------------------ sync basics

def test_sync_requires_the_custom_header(client):
    """SameSite=Lax plus a custom header means a hostile page would need a CORS
    preflight we never answer."""
    login(client, "chw", "1234")
    assert client.post("/api/sync", data=json.dumps({"items": []}),
                       content_type="application/json").status_code == 400


def test_sync_requires_a_signed_in_user(client):
    assert sync(client, []).status_code == 401


def test_an_offline_attempt_reaches_the_server(client, app):
    key = ids(app)
    login(client, "chw", "1234")
    res = sync(client, [item("u-1", "attempt", {
        "client_uuid": "u-1", "unit_id": key["pretest"],
        "answers": correct_answers(app, key["pretest"]),
        "submitted_at": "2026-11-26T08:00:00+00:00",
    })])
    assert res.get_json()["results"][0]["status"] == "applied"

    with app.app_context():
        row = store.get_db().execute("SELECT * FROM attempts WHERE client_uuid = 'u-1'").fetchone()
    assert row["pct"] == 100 and row["sync_status"] == "SYNCED"


def test_replaying_the_same_item_creates_nothing_new(client, app):
    """FR 8.4 — a sync that failed half way must be safe to retry."""
    key = ids(app)
    login(client, "chw", "1234")
    payload = item("u-2", "attempt", {
        "client_uuid": "u-2", "unit_id": key["pretest"],
        "answers": correct_answers(app, key["pretest"]),
    })
    first = sync(client, [payload]).get_json()["results"][0]["status"]
    second = sync(client, [payload]).get_json()["results"][0]["status"]

    assert first == "applied" and second == "duplicate"
    with app.app_context():
        assert store.get_db().execute(
            "SELECT COUNT(*) FROM attempts WHERE client_uuid = 'u-2'").fetchone()[0] == 1


def test_the_server_remarks_rather_than_trusting_the_phone(client, app):
    """A phone could send any score. The server marks from its own answer key."""
    key = ids(app)
    login(client, "chw", "1234")
    wrong = {k: ("a" if v != "a" else "b")
             for k, v in correct_answers(app, key["posttest"]).items()}
    sync(client, [item("u-3", "attempt", {
        "client_uuid": "u-3", "unit_id": key["posttest"],
        "answers": wrong, "score": 999, "pct": 100, "passed": 1,
    })])
    with app.app_context():
        row = store.get_db().execute("SELECT * FROM attempts WHERE client_uuid = 'u-3'").fetchone()
    assert row["pct"] == 0 and row["passed"] == 0


def test_one_bad_record_does_not_block_the_rest(client, app):
    """Each item commits on its own and is reported on separately."""
    key = ids(app)
    login(client, "chw", "1234")
    results = sync(client, [
        item("bad-1", "attempt", {"client_uuid": "bad-1"}),                     # no unit_id
        item("bad-2", "nonsense", {"client_uuid": "bad-2"}),                    # unknown entity
        item("good-1", "attempt", {
            "client_uuid": "good-1", "unit_id": key["pretest"],
            "answers": correct_answers(app, key["pretest"]),
        }),
    ]).get_json()["results"]

    by_uuid = {r["uuid"]: r for r in results}
    assert by_uuid["bad-1"]["status"] == "failed"
    assert by_uuid["bad-2"]["status"] == "failed"
    assert by_uuid["good-1"]["status"] == "applied"
    with app.app_context():
        assert store.get_db().execute(
            "SELECT COUNT(*) FROM attempts WHERE client_uuid = 'good-1'").fetchone()[0] == 1


def test_a_failed_item_explains_itself(client, app):
    login(client, "chw", "1234")
    result = sync(client, [item("x", "attempt", {"client_uuid": "x"})]).get_json()["results"][0]
    assert result["error"] and "unit_id" in result["error"]


def test_an_attempt_against_a_deleted_unit_fails_cleanly(client, app):
    login(client, "chw", "1234")
    result = sync(client, [item("gone", "attempt", {
        "client_uuid": "gone", "unit_id": 99999, "answers": {},
    })]).get_json()["results"][0]
    assert result["status"] == "failed"
    assert "no longer exists" in result["error"]


# -------------------------------------------------------- role gating

def test_a_chw_cannot_sync_a_checklist(client, app):
    """Only a console role records observed skills."""
    key = ids(app)
    login(client, "chw", "1234")
    result = sync(client, [item("c-1", "checklist", {
        "client_uuid": "c-1", "chw_id": user_id(app, "chw"),
        "module_id": key["module"], "items": {},
    })]).get_json()["results"][0]
    assert result["status"] == "failed"
    assert "role" in result["error"]


def test_a_supervisor_cannot_sync_an_attempt_for_someone(client, app):
    key = ids(app)
    login(client, "supervisor", "super123")
    result = sync(client, [item("a-1", "attempt", {
        "client_uuid": "a-1", "unit_id": key["pretest"], "answers": {},
    })]).get_json()["results"][0]
    assert result["status"] == "failed"


def test_a_supervisor_cannot_sync_a_checklist_outside_their_cohort(client, app):
    key = ids(app)
    login(client, "supervisor", "super123")
    result = sync(client, [item("c-2", "checklist", {
        "client_uuid": "c-2", "chw_id": user_id(app, "chw3"),   # another cohort
        "module_id": key["module"], "items": {},
    })]).get_json()["results"][0]
    assert result["status"] == "failed"
    assert "cohort" in result["error"]


# --------------------------------------------- checklists and certificates

def test_a_checklist_recorded_offline_syncs_and_can_issue_a_certificate(client, app):
    """FR 5 happens in a village with no signal; the certificate rule still
    has to hold once it reaches the server (FR 4.5)."""
    key = ids(app)
    chw_id = user_id(app, "chw")

    learner = app.test_client()
    login(learner, "chw", "1234")
    post(learner, f"/tests/{key['pretest']}", **answers_for(app, key["pretest"]))
    post(learner, f"/tests/{key['posttest']}", **answers_for(app, key["posttest"]))

    with app.app_context():
        items = store.get_db().execute(
            "SELECT id FROM checklist_items WHERE module_id = ?", (key["module"],)
        ).fetchall()

    login(client, "supervisor", "super123")
    result = sync(client, [item("c-3", "checklist", {
        "client_uuid": "c-3", "chw_id": chw_id, "module_id": key["module"],
        "items": {str(i["id"]): True for i in items},
        "observed_at": "2026-11-26T10:00:00+00:00",
    })]).get_json()["results"][0]

    assert result["status"] == "applied"
    with app.app_context():
        conn = store.get_db()
        record = conn.execute("SELECT * FROM checklist_records WHERE client_uuid = 'c-3'").fetchone()
        cert = conn.execute(
            "SELECT * FROM certificates WHERE user_id = ? AND module_id = ?",
            (chw_id, key["module"]),
        ).fetchone()
    assert record["complete"] == 1
    assert cert is not None


def test_a_partial_checklist_syncs_without_issuing_a_certificate(client, app):
    key = ids(app)
    chw_id = user_id(app, "chw")

    learner = app.test_client()
    login(learner, "chw", "1234")
    post(learner, f"/tests/{key['pretest']}", **answers_for(app, key["pretest"]))
    post(learner, f"/tests/{key['posttest']}", **answers_for(app, key["posttest"]))

    with app.app_context():
        items = store.get_db().execute(
            "SELECT id FROM checklist_items WHERE module_id = ? ORDER BY position",
            (key["module"],),
        ).fetchall()

    login(client, "supervisor", "super123")
    sync(client, [item("c-4", "checklist", {
        "client_uuid": "c-4", "chw_id": chw_id, "module_id": key["module"],
        "items": {str(items[0]["id"]): True},
    })])

    with app.app_context():
        conn = store.get_db()
        assert conn.execute(
            "SELECT complete FROM checklist_records WHERE client_uuid = 'c-4'"
        ).fetchone()["complete"] == 0
        assert conn.execute("SELECT COUNT(*) FROM certificates").fetchone()[0] == 0


# ------------------------------------------------ progress, feedback, practice

def test_progress_synced_from_a_phone_only_moves_forward(client, app):
    key = ids(app)
    login(client, "chw", "1234")
    sync(client, [item("p-1", "progress", {"unit_id": key["unit"], "last_screen": 3}, op="update")])
    sync(client, [item("p-2", "progress", {"unit_id": key["unit"], "last_screen": 1}, op="update")])
    with app.app_context():
        row = store.get_db().execute(
            "SELECT * FROM unit_progress WHERE unit_id = ?", (key["unit"],)
        ).fetchone()
    assert row["last_screen"] == 3 and row["sync_status"] == "SYNCED"


def test_feedback_written_offline_syncs_once(client, app):
    key = ids(app)
    login(client, "chw", "1234")
    payload = item("f-1", "feedback", {
        "client_uuid": "f-1", "unit_id": key["unit"], "rating": 2, "comment": "Good",
    })
    assert sync(client, [payload]).get_json()["results"][0]["status"] == "applied"
    assert sync(client, [payload]).get_json()["results"][0]["status"] == "duplicate"
    with app.app_context():
        assert store.get_db().execute("SELECT COUNT(*) FROM feedback").fetchone()[0] == 1


def test_an_invalid_feedback_rating_is_refused(client, app):
    key = ids(app)
    login(client, "chw", "1234")
    result = sync(client, [item("f-2", "feedback", {
        "client_uuid": "f-2", "unit_id": key["unit"], "rating": 7,
    })]).get_json()["results"][0]
    assert result["status"] == "failed"


def test_a_practice_report_syncs_and_is_still_marked_practice(client, app):
    """FR 7.3 — it lands in practice_reports and nowhere near a real channel."""
    login(client, "chw", "1234")
    with app.app_context():
        scenario = store.get_db().execute("SELECT * FROM scenarios LIMIT 1").fetchone()
    result = sync(client, [item("pr-1", "practice", {
        "client_uuid": "pr-1", "scenario_id": scenario["id"], "decision": True,
        "message": "Six goats, Nyamyumba",
    })]).get_json()["results"][0]

    assert result["status"] == "applied"
    with app.app_context():
        row = store.get_db().execute(
            "SELECT * FROM practice_reports WHERE client_uuid = 'pr-1'").fetchone()
    assert row["correct"] == (1 if scenario["should_report"] else 0)


# ------------------------------------------------------------- bookkeeping

def test_a_successful_sync_is_written_to_the_audit_log(client, app):
    """NFR 13 — administrators can see sync events."""
    key = ids(app)
    login(client, "chw", "1234")
    sync(client, [item("s-1", "attempt", {
        "client_uuid": "s-1", "unit_id": key["pretest"],
        "answers": correct_answers(app, key["pretest"]),
    })])
    with app.app_context():
        row = store.get_db().execute(
            "SELECT * FROM audit_log WHERE event = 'sync' ORDER BY id DESC LIMIT 1"
        ).fetchone()
    assert row is not None and "1 record" in row["detail"]


def test_a_sync_of_nothing_is_harmless(client):
    login(client, "chw", "1234")
    assert sync(client, []).get_json()["results"] == []


def test_a_malformed_body_is_refused(client):
    login(client, "chw", "1234")
    res = client.post("/api/sync", data=json.dumps({"items": "not-a-list"}),
                      content_type="application/json",
                      headers={"X-EduHealth-Sync": "1"})
    assert res.status_code == 400


def test_an_oversized_batch_is_capped(client, app):
    """A phone offline for months must not be able to flood one request."""
    key = ids(app)
    login(client, "chw", "1234")
    batch = [item(f"big-{n}", "feedback",
                  {"client_uuid": f"big-{n}", "unit_id": key["unit"], "rating": 2})
             for n in range(250)]
    results = sync(client, batch).get_json()["results"]
    assert len(results) == 200
