import bcrypt

from src.repositories.passwords import PasswordRepository
from src.services.database import Database

MIN_LENGTH = 8
MAX_BYTES = 72


def new_password_error(password: str) -> str | None:
    if len(password) < MIN_LENGTH or not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        return "Use at least eight characters with a letter and a digit."
    if len(password.encode("utf-8")) > MAX_BYTES:
        return "The password exceeds bcrypt's 72-byte limit."
    return None


def change_password(database: Database, account_id: int, old_password: str, new_password: str) -> dict[str, str] | None:
    with database.connection() as connection:
        current = PasswordRepository(connection).current_hash(account_id)
    if current is None:
        return None

    old_bytes = old_password.encode("utf-8")
    if len(old_bytes) > MAX_BYTES or not bcrypt.checkpw(old_bytes, current.encode("ascii")):
        return {"old_password": "Your old password is not correct."}
    error = new_password_error(new_password)
    if error:
        return {"new_password": error}
    if new_password == old_password:
        return {"new_password": "Choose a password that is different from your old one."}

    new_hash = bcrypt.hashpw(new_password.encode("utf-8"), bcrypt.gensalt()).decode("ascii")
    with database.transaction() as connection:
        if not PasswordRepository(connection).replace_hash(account_id, current, new_hash):
            return {"old_password": "Your password changed in the meantime. Log in again and retry."}
    return {}