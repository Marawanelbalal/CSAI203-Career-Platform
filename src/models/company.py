import re

from src.models.validation import email_error, label_error, text_error
from src.services.database import Database

COMPANY_FIELDS = ("name", "industry", "size", "location", "website", "description", "contact_email")
COMPANY_SIZES = ("1-10", "11-50", "51-200", "201-1000", "1000+")
TEXT_LIMITS = {"name": 150, "industry": 100, "location": 120, "website": 200, "contact_email": 254, "description": 2000}


def get_company(database: Database, recruiter_id: int) -> dict | None:
    with database.connection() as connection:
        company = connection.execute(
            """
            SELECT companies.name, industry, size, location, website, description, contact_email
            FROM companies
            JOIN recruiters ON recruiters.user_id = companies.recruiter_id
            WHERE companies.recruiter_id = ? AND recruiters.approval <> 'Rejected'
            """,
            (recruiter_id,),
        ).fetchone()
    return dict(company) if company else None


def validate_company(fields: dict[str, str]) -> tuple[dict[str, str], dict[str, str]]:
    values = {field: (fields.get(field) or "").strip() for field in COMPANY_FIELDS}
    errors = {}

    name_message = label_error(
        values["name"], "the company name", max_length=TEXT_LIMITS["name"],
        empty_message="Enter the company name.",
    )
    if name_message:
        errors["name"] = name_message
    for field in ("industry", "location"):
        if values[field]:
            message = label_error(values[field], f"the {field}", max_length=TEXT_LIMITS[field], required=False)
            if message:
                errors[field] = message
    description_message = text_error(values["description"], "the company description", max_length=TEXT_LIMITS["description"])
    if description_message:
        errors["description"] = description_message
    size_message = text_error(values["size"], "the company size", max_length=20)
    if size_message:
        errors["size"] = size_message

    if values["size"] and "size" not in errors and values["size"] not in COMPANY_SIZES:
        errors["size"] = "Choose one of the listed company sizes."
    if len(values["website"]) > TEXT_LIMITS["website"]:
        errors["website"] = f"Use {TEXT_LIMITS['website']} characters or fewer."
    elif values["website"] and not re.fullmatch(r"https?://[^\s/$.?#][^\s]*", values["website"]):
        errors["website"] = "Enter a full web address that starts with http:// or https://."
    email_message = email_error(values["contact_email"], required=False)
    if email_message:
        errors["contact_email"] = email_message
    return values, errors


def update_company(database: Database, recruiter_id: int, fields: dict[str, str]) -> dict[str, str] | None:
    values, errors = validate_company(fields)
    if errors:
        return errors

    with database.transaction() as connection:
        updated = connection.execute(
            """
            UPDATE companies
            SET name = ?, industry = ?, size = ?, location = ?, website = ?, description = ?, contact_email = ?
            WHERE recruiter_id = ? AND EXISTS (
                SELECT 1 FROM recruiters JOIN users ON users.id = recruiters.user_id
                WHERE recruiters.user_id = companies.recruiter_id
                  AND recruiters.approval <> 'Rejected' AND users.state = 'Active'
            )
            """,
            (
                values["name"],
                values["industry"] or None,
                values["size"] or None,
                values["location"] or None,
                values["website"] or None,
                values["description"] or None,
                values["contact_email"] or None,
                recruiter_id,
            ),
        )
    if not updated.rowcount:
        return None
    return {}
