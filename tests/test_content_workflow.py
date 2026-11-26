"""The Content Studio and the One Health TWG validation gate (FR 10).

The rule these tests exist to protect: nothing a maintainer types reaches a CHW
until the TWG has approved that exact version. The content teaches
life-protecting behaviour, so a wrong instruction is a hazard, not a typo
(SRS 5, Safety Requirements).
"""
from conftest import ids, login, post

from eduhealth import db as store


def a_unit(app):
    with app.app_context():
        return store.get_db().execute(
            "SELECT * FROM units WHERE kind = 'unit' ORDER BY id LIMIT 1"
        ).fetchone()


def screens_of(app, unit_id):
    with app.app_context():
        return store.get_db().execute(
            "SELECT * FROM screens WHERE unit_id = ? ORDER BY position", (unit_id,)
        ).fetchall()


def edit_payload(app, unit, title_rw="Umutwe mushya", title_en="A new title", note="Why"):
    data = {"title_rw": title_rw, "title_en": title_en, "note": note}
    for s in screens_of(app, unit["id"]):
        data[f"s{s['id']}_rw"] = s["text_rw"] + " (RW edit)"
        data[f"s{s['id']}_en"] = s["text_en"] + " (EN edit)"
    return data


# ---------------------------------------------------------------- staging

def test_an_edit_is_staged_and_does_not_touch_the_live_unit(client, app):
    """FR 10.2 — the live unit keeps serving the approved version."""
    unit = a_unit(app)
    login(client, "rbc", "rbc12345")
    post(client, f"/studio/units/{unit['id']}", **edit_payload(app, unit))

    with app.app_context():
        conn = store.get_db()
        live = conn.execute("SELECT * FROM units WHERE id = ?", (unit["id"],)).fetchone()
        staged = conn.execute(
            "SELECT * FROM content_versions WHERE unit_id = ? AND status = 'in_review'",
            (unit["id"],),
        ).fetchone()

    assert live["title_en"] == unit["title_en"]     # unchanged
    assert live["version"] == unit["version"]       # not bumped yet
    assert live["status"] == "in_review"            # but flagged as having a pending edit
    assert staged is not None and "A new title" in staged["snapshot"]


def test_a_staged_edit_is_invisible_to_a_chw(client, app):
    unit = a_unit(app)
    maintainer = app.test_client()
    login(maintainer, "rbc", "rbc12345")
    post(maintainer, f"/studio/units/{unit['id']}", **edit_payload(app, unit))

    login(client, "chw", "1234")
    res = client.get(f"/units/{unit['id']}")
    assert b"RW edit" not in res.data
    assert b"EN edit" not in res.data


def test_both_languages_are_required(client, app):
    """Business rule: a unit cannot be published without the Kinyarwanda
    version and the English script."""
    unit = a_unit(app)
    login(client, "rbc", "rbc12345")
    data = edit_payload(app, unit, title_rw="")
    res = post(client, f"/studio/units/{unit['id']}", **data)
    assert b"Kinyarwanda title is required" in res.data

    with app.app_context():
        assert store.get_db().execute(
            "SELECT COUNT(*) FROM content_versions WHERE status = 'in_review'"
        ).fetchone()[0] == 0


def test_a_screen_missing_one_language_is_refused(client, app):
    unit = a_unit(app)
    login(client, "rbc", "rbc12345")
    data = edit_payload(app, unit)
    first = screens_of(app, unit["id"])[0]
    data[f"s{first['id']}_rw"] = ""
    res = post(client, f"/studio/units/{unit['id']}", **data)
    assert b"needs both languages" in res.data


# -------------------------------------------------------------- the gate

def test_a_maintainer_cannot_approve_their_own_edit(client, app):
    """Content maintainers can edit but cannot publish without TWG approval."""
    unit = a_unit(app)
    login(client, "rbc", "rbc12345")
    post(client, f"/studio/units/{unit['id']}", **edit_payload(app, unit))
    with app.app_context():
        version = store.get_db().execute(
            "SELECT id FROM content_versions WHERE status = 'in_review'"
        ).fetchone()["id"]

    assert client.post(f"/studio/versions/{version}/approve",
                       data={"csrf": "x"}).status_code in (400, 403)
    with app.app_context():
        assert store.get_db().execute(
            "SELECT status FROM content_versions WHERE id = ?", (version,)
        ).fetchone()["status"] == "in_review"


def test_twg_approval_applies_the_edit_and_bumps_the_version(client, app):
    unit = a_unit(app)
    maintainer = app.test_client()
    login(maintainer, "rbc", "rbc12345")
    post(maintainer, f"/studio/units/{unit['id']}", **edit_payload(app, unit))
    with app.app_context():
        version = store.get_db().execute(
            "SELECT id FROM content_versions WHERE status = 'in_review'"
        ).fetchone()["id"]

    login(client, "admin", "admin123")
    post(client, f"/studio/versions/{version}/approve")

    with app.app_context():
        conn = store.get_db()
        live = conn.execute("SELECT * FROM units WHERE id = ?", (unit["id"],)).fetchone()
        screen = conn.execute(
            "SELECT * FROM screens WHERE unit_id = ? ORDER BY position LIMIT 1", (unit["id"],)
        ).fetchone()
        logged = conn.execute(
            "SELECT COUNT(*) FROM audit_log WHERE event = 'twg_approve'"
        ).fetchone()[0]

    assert live["title_en"] == "A new title"
    assert live["version"] == unit["version"] + 1
    assert live["status"] == "published"
    assert "(RW edit)" in screen["text_rw"]
    assert logged == 1


def test_an_approved_edit_reaches_the_chw(client, app):
    unit = a_unit(app)
    maintainer = app.test_client()
    login(maintainer, "rbc", "rbc12345")
    post(maintainer, f"/studio/units/{unit['id']}", **edit_payload(app, unit))
    with app.app_context():
        version = store.get_db().execute(
            "SELECT id FROM content_versions WHERE status = 'in_review'"
        ).fetchone()["id"]

    admin = app.test_client()
    login(admin, "admin", "admin123")
    post(admin, f"/studio/versions/{version}/approve")

    login(client, "chw", "1234")
    assert b"RW edit" in client.get(f"/units/{unit['id']}").data


def test_twg_can_return_an_edit_with_comments(client, app):
    unit = a_unit(app)
    maintainer = app.test_client()
    login(maintainer, "rbc", "rbc12345")
    post(maintainer, f"/studio/units/{unit['id']}", **edit_payload(app, unit))
    with app.app_context():
        version = store.get_db().execute(
            "SELECT id FROM content_versions WHERE status = 'in_review'"
        ).fetchone()["id"]

    login(client, "admin", "admin123")
    post(client, f"/studio/versions/{version}/return",
         comment="The no-touch wording must match the SOP")

    with app.app_context():
        conn = store.get_db()
        row = conn.execute("SELECT * FROM content_versions WHERE id = ?", (version,)).fetchone()
        live = conn.execute("SELECT * FROM units WHERE id = ?", (unit["id"],)).fetchone()

    assert row["status"] == "returned"
    assert "no-touch wording" in row["note"]
    assert live["title_en"] == unit["title_en"]     # still the approved text
    assert live["status"] == "published"            # no longer blocked


def test_a_returned_version_cannot_be_approved_later(client, app):
    unit = a_unit(app)
    maintainer = app.test_client()
    login(maintainer, "rbc", "rbc12345")
    post(maintainer, f"/studio/units/{unit['id']}", **edit_payload(app, unit))
    with app.app_context():
        version = store.get_db().execute(
            "SELECT id FROM content_versions WHERE status = 'in_review'"
        ).fetchone()["id"]

    login(client, "admin", "admin123")
    post(client, f"/studio/versions/{version}/return", comment="no")
    assert client.post(f"/studio/versions/{version}/approve",
                       data={"csrf": "x"}).status_code in (400, 404)


def test_an_unknown_validation_action_is_rejected(client, app):
    login(client, "admin", "admin123")
    assert client.post("/studio/versions/1/delete", data={"csrf": "x"}).status_code in (400, 404)


# ------------------------------------------------------------- versioning

def test_every_version_is_kept(client, app):
    """FR 10.3 — a published unit can always be traced to the approved text."""
    unit = a_unit(app)
    maintainer = app.test_client()
    login(maintainer, "rbc", "rbc12345")
    admin = app.test_client()
    login(admin, "admin", "admin123")

    for n in (1, 2):
        post(maintainer, f"/studio/units/{unit['id']}",
             **edit_payload(app, unit, title_en=f"Title {n}"))
        with app.app_context():
            version = store.get_db().execute(
                "SELECT id FROM content_versions WHERE status = 'in_review'"
            ).fetchone()["id"]
        post(admin, f"/studio/versions/{version}/approve")

    with app.app_context():
        rows = store.get_db().execute(
            "SELECT version, status FROM content_versions WHERE unit_id = ? ORDER BY version",
            (unit["id"],),
        ).fetchall()
    assert [r["version"] for r in rows] == [1, 2, 3]
    assert all(r["status"] == "published" for r in rows)


def test_the_validation_queue_lists_pending_work(client, app):
    unit = a_unit(app)
    maintainer = app.test_client()
    login(maintainer, "rbc", "rbc12345")
    post(maintainer, f"/studio/units/{unit['id']}",
         **edit_payload(app, unit, note="Updated after the pilot"))

    login(client, "admin", "admin123")
    res = client.get("/studio")
    assert b"Updated after the pilot" in res.data
    assert b"Approve" in res.data


def test_the_seeded_package_records_version_one(client, app):
    with app.app_context():
        conn = store.get_db()
        units = conn.execute("SELECT COUNT(*) FROM units").fetchone()[0]
        versions = conn.execute(
            "SELECT COUNT(*) FROM content_versions WHERE version = 1"
        ).fetchone()[0]
    assert versions == units


# ------------------------------------------------------- feedback loop

def test_a_revision_log_entry_links_feedback_to_a_change(client, app):
    """FR 11.2 — this is what Deliverable 4 is written from."""
    unit = ids(app)["unit"]
    chw = app.test_client()
    login(chw, "chw", "1234")
    post(chw, f"/units/{unit}/feedback", rating=1, comment="Screen 2 was confusing")

    login(client, "rbc", "rbc12345")
    with app.app_context():
        feedback_id = store.get_db().execute("SELECT id FROM feedback").fetchone()["id"]
    post(client, "/studio/feedback", feedback_id=feedback_id, unit_id=unit,
         note="Rewrote screen 2 after pilot feedback")

    res = client.get("/studio/feedback")
    assert b"Screen 2 was confusing" in res.data
    assert b"Rewrote screen 2" in res.data


def test_an_empty_revision_note_is_ignored(client, app):
    login(client, "rbc", "rbc12345")
    post(client, "/studio/feedback", note="   ")
    with app.app_context():
        assert store.get_db().execute("SELECT COUNT(*) FROM revision_log").fetchone()[0] == 0
