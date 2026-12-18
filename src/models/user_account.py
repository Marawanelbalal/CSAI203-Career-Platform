import re
from datetime import UTC, datetime, timedelta

import bcrypt

from src.models.validation import FULL_NAME_MAX, FULL_NAME_MIN, label_error, name_error
from src.repositories.accounts import AccountRepository
from src.services.database import Database

DUMMY_PASSWORD_HASH = b"$2b$12$xCEqaBP1eXdPwH9WT8WR5ur7Uj/9UgemcQnvduavulp56Z4fSNm3y"


class RegistrationError(ValueError):
    def __init__(self, field: str, message: str):
        super().__init__(message)
        self.field = field


def register(
    database: Database, *, email: str, full_name: str, password: str, role: str, company_name: str = ""
) -> int:
    email = email.strip().lower()
    full_name = full_name.strip()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) or len(email) > 254:
        raise RegistrationError("email", "Enter a valid email address.")
    full_name_error = name_error(
        full_name, "your full name", min_length=FULL_NAME_MIN, max_length=FULL_NAME_MAX,
        empty_message="Enter your full name.",
    )
    if full_name_error:
        raise RegistrationError("full_name", full_name_error)
    if role not in ("Student", "Recruiter"):
        raise RegistrationError("role", "Choose Student or Recruiter.")
    company_name = company_name.strip()
    if role == "Recruiter":
        company_error = label_error(
            company_name, "a company or affiliation name", max_length=150,
            empty_message="Enter a company or affiliation name of up to 150 characters.",
        )
        if company_error:
            raise RegistrationError("company_name", company_error)
    if len(password) < 8 or not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        raise RegistrationError("password", "Use at least eight characters with a letter and a digit.")
    password_bytes = password.encode("utf-8")
    if len(password_bytes) > 72:
        raise RegistrationError("password", "The password exceeds bcrypt's 72-byte limit.")

    password_hash = bcrypt.hashpw(password_bytes, bcrypt.gensalt()).decode("ascii")
    with database.transaction() as connection:
        accounts = AccountRepository(connection)
        account_id = accounts.create(email, full_name, password_hash, role)
        if account_id is None:
            raise RegistrationError("email", "An account already uses this email address.")
        if role == "Student":
            accounts.create_student_profile(account_id)
        else:
            accounts.create_recruiter_profile(account_id)
            accounts.create_company(account_id, company_name)
    return account_id


def authenticate(database: Database, email: str, password: str) -> tuple[int, int] | None:
    email = email.strip().lower()
    with database.connection() as connection:
        account = AccountRepository(connection).find_for_login(email)

    password_bytes = password.encode("utf-8")
    valid_length = len(password_bytes) <= 72
    password_hash = account["password_hash"].encode("ascii") if account else DUMMY_PASSWORD_HASH
    matches = bcrypt.checkpw(password_bytes if valid_length else b"", password_hash) and valid_length
    if account is None:
        return None

    with database.transaction() as connection:
        accounts = AccountRepository(connection)
        current = accounts.find_for_login(email)
        if current is None or current["id"] != account["id"] or current["password_hash"] != account["password_hash"]:
            return None
        if current["state"] != "Active":
            return None
        now = datetime.now(UTC)
        locked_until = current["locked_until"]
        if locked_until and now < datetime.fromisoformat(locked_until):
            return None
        if matches:
            accounts.record_login_attempt(current["id"], 0, None)
            return current["id"], current["session_version"]

        failures = 1 if locked_until else current["failed_count"] + 1
        lock_expiry = None
        if failures >= 5:
            lock_expiry = (now + timedelta(minutes=15)).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        accounts.record_login_attempt(current["id"], failures, lock_expiry)
    return None


def session_user(database: Database, account_id: int):
    with database.connection() as connection:
        return AccountRepository(connection).find_session_user(account_id)


def logout(database: Database, account_id: int, version: int) -> None:
    with database.transaction() as connection:
        AccountRepository(connection).revoke_sessions(account_id, version)
