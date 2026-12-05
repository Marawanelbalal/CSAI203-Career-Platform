"""Create deterministic demo records without committing passwords to source.

Set SEED_ADMIN_PASSWORD, SEED_STUDENT_1_PASSWORD, SEED_STUDENT_2_PASSWORD,
SEED_RECRUITER_1_PASSWORD, and SEED_RECRUITER_2_PASSWORD before running
``uv run --locked python -m deployment.seed``.
"""

from __future__ import annotations

import os
import re
from datetime import datetime, timezone

import bcrypt

from src import create_app

ACCOUNTS = (
    ("admin@example.test", "Demo Administrator", "Administrator", "SEED_ADMIN_PASSWORD"),
    ("student1@example.test", "Demo Student One", "Student", "SEED_STUDENT_1_PASSWORD"),
    ("student2@example.test", "Demo Student Two", "Student", "SEED_STUDENT_2_PASSWORD"),
    ("recruiter1@example.test", "Demo Recruiter One", "Recruiter", "SEED_RECRUITER_1_PASSWORD"),
    ("recruiter2@example.test", "Demo Recruiter Two", "Recruiter", "SEED_RECRUITER_2_PASSWORD"),
)
PASSWORD_RULE = re.compile(r"^(?=.*[A-Za-z])(?=.*\d).{8,}$")


def _seed_passwords() -> dict[str, str]:
    passwords = {env_name: os.environ.get(env_name, "") for *_, env_name in ACCOUNTS}
    invalid = [name for name, password in passwords.items() if not PASSWORD_RULE.fullmatch(password)]
    if invalid:
        raise RuntimeError(
            "Set each seed password to at least eight characters with a letter and a digit: "
            + ", ".join(invalid)
        )
    return passwords


def seed() -> None:
    passwords = _seed_passwords()
    app = create_app()
    timestamp = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    with app.app_context():
        database = app.extensions["database"]
        with database.transaction() as connection:
            account_ids: dict[str, int] = {}
            for email, full_name, role, env_name in ACCOUNTS:
                password_hash = bcrypt.hashpw(passwords[env_name].encode(), bcrypt.gensalt()).decode()
                connection.execute(
                    "INSERT INTO users(email, full_name, password_hash, role, created_at) "
                    "VALUES (?, ?, ?, ?, ?) ON CONFLICT(email) DO NOTHING",
                    (email, full_name, password_hash, role, timestamp),
                )
                account_ids[email] = connection.execute(
                    "SELECT id FROM users WHERE email = ?", (email,)
                ).fetchone()["id"]

            for index in (1, 2):
                student_email = f"student{index}@example.test"
                connection.execute(
                    "INSERT OR IGNORE INTO students(user_id, university, major, graduation_year) "
                    "VALUES (?, 'Example University', 'Computer Science', 2028)",
                    (account_ids[student_email],),
                )

                recruiter_email = f"recruiter{index}@example.test"
                recruiter_id = account_ids[recruiter_email]
                connection.execute(
                    "INSERT OR IGNORE INTO recruiters(user_id, approval) VALUES (?, 'Pending')",
                    (recruiter_id,),
                )
                connection.execute(
                    "INSERT INTO companies(recruiter_id, name, contact_email) VALUES (?, ?, ?) "
                    "ON CONFLICT(recruiter_id) DO NOTHING",
                    (recruiter_id, f"Example Company {index}", recruiter_email),
                )
    print("Seed data is ready: one administrator, two students, and two recruiters.")


if __name__ == "__main__":
    seed()
