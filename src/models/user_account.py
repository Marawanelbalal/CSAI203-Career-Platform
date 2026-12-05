import re

import bcrypt

from src.repositories.accounts import AccountRepository
from src.services.database import Database


class RegistrationError(ValueError):
    def __init__(self, field: str, message: str):
        super().__init__(message)
        self.field = field


def register(database: Database, *, email: str, full_name: str, password: str, role: str) -> int:
    email = email.strip().lower()
    full_name = full_name.strip()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise RegistrationError("email", "Enter a valid email address.")
    if not full_name:
        raise RegistrationError("full_name", "Enter your full name.")
    if role not in ("Student", "Recruiter"):
        raise RegistrationError("role", "Choose Student or Recruiter.")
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
    return account_id
