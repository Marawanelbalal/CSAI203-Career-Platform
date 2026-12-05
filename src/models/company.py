import re

from src.services.database import Database

COMPANY_FIELDS = ("name", "industry", "size", "location", "website", "description", "contact_email")
COMPANY_SIZES = ("1-10", "11-50", "51-200", "201-1000", "1000+")
TEXT_LIMITS = {"name": 120, "industry": 120, "location": 120, "website": 200, "contact_email": 254, "description": 2000}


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

    if not values["name"]:
        errors["name"] = "Enter the company name."
    for field, limit in TEXT_LIMITS.items():
        if field not in errors and len(values[field]) > limit:
            errors[field] = f"Use {limit} characters or fewer."

    if values["size"] and values["size"] not in COMPANY_SIZES:
        errors["size"] = "Choose one of the listed company sizes."
    if "website" not in errors and values["website"] and not re.fullmatch(r"https?://[^\s/$.?#][^\s]*", values["website"]):
        errors["website"] = "Enter a full web address that starts with http:// or https://."
    if "contact_email" not in errors and values["contact_email"] and not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+", values["contact_email"]
    ):
        errors["contact_email"] = "Enter a valid email address."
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