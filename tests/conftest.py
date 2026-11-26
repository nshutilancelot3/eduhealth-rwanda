"""Shared fixtures.

Each test gets its own temporary database seeded with the real four-module
package, so the tests exercise the content that actually ships rather than a
simplified stand-in.
"""
import os
import shutil
import tempfile

import pytest

from eduhealth import create_app
from eduhealth import db as store


@pytest.fixture(scope="session")
def seeded_template(tmp_path_factory):
    """Seed the real package once, then copy it per test.

    Seeding hashes eight passwords with scrypt and loads four modules. Doing
    that for every test turned the suite into minutes of waiting, and a slow
    suite is a suite people stop running.
    """
    path = str(tmp_path_factory.mktemp("template") / "seed.db")
    conn = store.connect(path)
    with conn:
        conn.executescript(store.SCHEMA)
        store.seed_all(conn)
    conn.close()
    return path


@pytest.fixture
def app(seeded_template):
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    shutil.copyfile(seeded_template, path)

    # TESTING stops create_app seeding again over the copy.
    application = create_app({
        "TESTING": True,
        "DATABASE": path,
        "SECRET_KEY": "test-key",
    })

    yield application
    for suffix in ("", "-wal", "-shm"):
        try:
            os.unlink(path + suffix)
        except OSError:
            pass


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def db(app):
    with app.app_context():
        yield store.get_db()


def token(client):
    """The CSRF token Flask handed this session; forms are rejected without it."""
    with client.session_transaction() as session:
        session.setdefault("csrf", "test-token")
        return session["csrf"]


def login(client, username, password):
    return client.post(
        "/login",
        data={"username": username, "password": password, "csrf": token(client)},
        follow_redirects=True,
    )


def post(client, url, **data):
    data["csrf"] = token(client)
    return client.post(url, data=data, follow_redirects=True)


def ids(app):
    """Handy ids from the seeded package: module 1 and its units."""
    with app.app_context():
        conn = store.get_db()
        module = conn.execute("SELECT * FROM modules WHERE code = 'M1'").fetchone()
        units = conn.execute(
            "SELECT * FROM units WHERE module_id = ? ORDER BY position", (module["id"],)
        ).fetchall()
        return {
            "module": module["id"],
            "pass_mark": module["pass_mark"],
            "pretest": next(u["id"] for u in units if u["kind"] == "pretest"),
            "posttest": next(u["id"] for u in units if u["kind"] == "posttest"),
            "unit": next(u["id"] for u in units if u["kind"] == "unit"),
        }


def answers_for(app, unit_id, correct=True):
    """Build a complete answer set for a test unit, right or deliberately wrong."""
    with app.app_context():
        rows = store.get_db().execute(
            "SELECT * FROM questions WHERE unit_id = ? AND kind = 'test' ORDER BY position",
            (unit_id,),
        ).fetchall()
    out = {}
    for q in rows:
        if correct:
            out[f"q{q['id']}"] = q["correct"]
        else:
            out[f"q{q['id']}"] = "a" if q["correct"] != "a" else "b"
    return out


def user_id(app, username):
    with app.app_context():
        return store.get_db().execute(
            "SELECT id FROM users WHERE username = ?", (username,)
        ).fetchone()["id"]
