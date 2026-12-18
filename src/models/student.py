from datetime import date
from decimal import Decimal, InvalidOperation
import re

from src.models.validation import (
    BIO_MAX,
    FULL_NAME_MAX,
    FULL_NAME_MIN,
    MAJOR_MAX,
    PHONE_MAX,
    SKILLS_MAX,
    UNIVERSITY_MAX,
    label_error,
    name_error,
    phone_error,
    text_error,
)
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
    values = {field: (fields.get(field) or "").strip() for field in PROFILE_FIELDS}
    errors = {}

    full_name_error = name_error(
        values["full_name"], "your full name", min_length=FULL_NAME_MIN,
        max_length=FULL_NAME_MAX, empty_message="Enter your full name.",
    )
    if full_name_error:
        errors["full_name"] = full_name_error

    for field, label, limit in (
        ("university", "your university", UNIVERSITY_MAX),
        ("major", "your major", MAJOR_MAX),
    ):
        error = name_error(values[field], label, max_length=limit, required=False)
        if error:
            errors[field] = error

    phone_error_message = phone_error(values["phone"])
    if len(values["phone"]) > PHONE_MAX:
        phone_error_message = f"Use {PHONE_MAX} characters or fewer."
    if phone_error_message:
        errors["phone"] = phone_error_message

    skills_error = label_error(values["skills"], "skills", max_length=SKILLS_MAX, required=False)
    if skills_error:
        errors["skills"] = skills_error

    bio_error = text_error(values["bio"], "your bio", max_length=BIO_MAX)
    if bio_error:
        errors["bio"] = bio_error

    year = None
    if values["graduation_year"]:
        current_year = date.today().year
        minimum_year, maximum_year = current_year - 1, current_year + 8
        if not re.fullmatch(r"[0-9]{4}", values["graduation_year"]):
            errors["graduation_year"] = f"Enter a four-digit year from {minimum_year} to {maximum_year}."
        else:
            year = int(values["graduation_year"])
            if not minimum_year <= year <= maximum_year:
                errors["graduation_year"] = f"Enter a year from {minimum_year} to {maximum_year}."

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
