import re

from src.models.validation import email_error, label_error, text_error
from src.repositories import recruiters
from src.services.database import Database

COMPANY_FIELDS = ("name", "industry", "size", "location", "website", "description", "contact_email")
COMPANY_SIZES = ("1-10", "11-50", "51-200", "201-1000", "1000+")
TEXT_LIMITS = {"name": 150, "industry": 100, "location": 120, "website": 200, "contact_email": 254, "description": 2000}


def get_company(database: Database, recruiter_id: int) -> dict | None:
    with database.connection() as connection:
        company = recruiters.company(connection, recruiter_id)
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
        updated = recruiters.update_company(connection, recruiter_id, values)
    if not updated:
        return None
    return {}
