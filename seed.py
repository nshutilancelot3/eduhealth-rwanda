"""Set up EduHealth's demo content and show what is on the server.

    python seed.py

Creating the app already seeds an empty database, so this script mostly exists
to run that from the command line and print what ended up there. The content
itself lives in eduhealth/content.py, so there is only one copy to keep correct.

Demo sign-ins (change these before any real pilot):
    chw        / 1234      PIN 1234   Community Health Worker, Rubavu
    supervisor / super123             Health centre supervisor, Rubavu
    vet        / vet123               Animal health officer, Nyagatare
    trainer    / train123             National trainer
    rbc        / rbc12345             RBC content maintainer
    admin      / admin123             Administrator, and the TWG approval role
"""
from eduhealth import create_app
from eduhealth import db as store


def main():
    app = create_app()
    with app.app_context():
        db = store.get_db()

        users = db.execute(
            "SELECT role, COUNT(*) n FROM users GROUP BY role ORDER BY role"
        ).fetchall()
        modules = db.execute(
            "SELECT m.code, m.title_en, m.pass_mark, m.status,"
            " (SELECT COUNT(*) FROM units u WHERE u.module_id = m.id AND u.kind = 'unit') AS units,"
            " (SELECT COUNT(*) FROM questions q JOIN units u ON u.id = q.unit_id"
            "   WHERE u.module_id = m.id) AS questions,"
            " (SELECT COUNT(*) FROM scenarios s WHERE s.module_id = m.id) AS scenarios"
            " FROM modules m ORDER BY m.position"
        ).fetchall()

        print("Accounts:")
        for row in users:
            print(f"  {row['n']} {row['role']}")

        print(f"\nModules ({len(modules)}):")
        for m in modules:
            print(f"  {m['code']}  {m['title_en'][:46]:<46} "
                  f"{m['units']} units · {m['questions']} questions · "
                  f"{m['scenarios']} scenarios · pass {m['pass_mark']}% · {m['status']}")

        print("\nSign in as: chw/1234 (PIN 1234), supervisor/super123, vet/vet123,")
        print("            trainer/train123, rbc/rbc12345, admin/admin123")


if __name__ == "__main__":
    main()
