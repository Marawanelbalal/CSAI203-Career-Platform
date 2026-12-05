from datetime import date
from decimal import Decimal, InvalidOperation

from src.services.database import Database

PROFILE_FIELDS = ("full_name", "university", "major", "graduation_year", "phone", "skills", "bio", "gpa")


def get_profile(database: Database, account_id: int) -> dict | None:
    with database.connection() as connection:
        profile = connection.execute(
            """
            SELECT users.full_name, university, major, graduation_year, phone, skills, bio, gpa
            FROM students JOIN users ON users.id = students.user_id
            WHERE students.user_id = ? AND users.role = 'Student'
            """,
            (account_id,),
        ).fetchone()
    return dict(profile) if profile else None


def update_profile(database: Database, account_id: int, fields: dict[str, str]) -> dict[str, str] | None:
    values = {field: fields.get(field, "").strip() for field in PROFILE_FIELDS}
    errors = {}
    if not values["full_name"]:
        errors["full_name"] = "Enter your full name."

    year = None
    if values["graduation_year"]:
        current_year = date.today().year
        try:
            year = int(values["graduation_year"])
            if not current_year - 15 <= year <= current_year + 10:
                raise ValueError
        except ValueError:
            errors["graduation_year"] = f"Enter a year from {current_year - 15} to {current_year + 10}."

    gpa = None
    if values["gpa"]:
        try:
            gpa = Decimal(values["gpa"])
            if not gpa.is_finite() or not 0 <= gpa <= 4 or round(gpa, 2) != gpa:
                raise ValueError
        except (InvalidOperation, ValueError):
            errors["gpa"] = "Enter a GPA from 0.00 to 4.00 with up to two decimal places."

    if errors:
        return errors

    with database.transaction() as connection:
        updated = connection.execute(
            """
            UPDATE students SET university = ?, major = ?, graduation_year = ?, phone = ?, skills = ?, bio = ?, gpa = ?
            WHERE user_id = ? AND EXISTS (
                SELECT 1 FROM users WHERE id = students.user_id AND role = 'Student' AND state = 'Active'
            )
            """,
            (
                values["university"] or None, values["major"] or None, year, values["phone"] or None,
                values["skills"] or None, values["bio"] or None, float(gpa) if gpa is not None else None, account_id,
            ),
        )
        if not updated.rowcount:
            return None
        connection.execute("UPDATE users SET full_name = ? WHERE id = ?", (values["full_name"], account_id))
    return {}
