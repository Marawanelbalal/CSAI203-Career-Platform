import re

EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
PHONE_PATTERN = re.compile(r"\+?[0-9]{7,15}")
NAME_CHARACTERS = " '-."

FULL_NAME_MIN = 2
FULL_NAME_MAX = 100
UNIVERSITY_MAX = 100
MAJOR_MAX = 100
PHONE_MAX = 16
SKILLS_MAX = 500
BIO_MAX = 1000


def _capitalized(label: str) -> str:
    return label[:1].upper() + label[1:]


def has_letter(value: str) -> bool:
    return any(character.isalpha() for character in value)


def email_error(value: str, *, required: bool = True) -> str | None:
    if not value:
        return None if not required else "Enter a valid email address."
    if len(value) > 254 or not EMAIL_PATTERN.fullmatch(value):
        return "Enter a valid email address."
    return None


def name_error(
    value: str,
    label: str,
    *,
    min_length: int = 2,
    max_length: int = 100,
    required: bool = True,
    empty_message: str | None = None,
) -> str | None:
    value = (value or "").strip()
    label = _capitalized(label)
    if not value:
        if not required:
            return None
        return empty_message or f"Enter {label.lower()}."
    if any(character.isdigit() for character in value):
        return f"{label} cannot contain numbers."
    if not has_letter(value):
        return f"{label} must include at least one letter."
    if any(not character.isalpha() and character not in NAME_CHARACTERS for character in value):
        return f"{label} can contain only letters, spaces, apostrophes, hyphens, and periods."
    if len(value) < min_length:
        return f"{label} must be at least {min_length} characters."
    if len(value) > max_length:
        return f"{label} must be {max_length} characters or fewer."
    return None


def label_error(
    value: str,
    label: str,
    *,
    min_length: int = 1,
    max_length: int = 100,
    required: bool = True,
    empty_message: str | None = None,
) -> str | None:
    value = (value or "").strip()
    label = _capitalized(label)
    if not value:
        if not required:
            return None
        return empty_message or f"Enter {label.lower()}."
    if len(value) < min_length:
        return f"{label} must be at least {min_length} characters."
    if len(value) > max_length:
        return f"{label} must be {max_length} characters or fewer."
    if not has_letter(value):
        return f"{label} must include at least one letter."
    return None


def text_error(
    value: str,
    label: str,
    *,
    max_length: int,
    required: bool = False,
    empty_message: str | None = None,
    require_letter: bool = False,
) -> str | None:
    value = (value or "").strip()
    label = _capitalized(label)
    if not value:
        if not required:
            return None
        return empty_message or f"Enter {label.lower()}."
    if len(value) > max_length:
        return f"{label} must be {max_length} characters or fewer."
    if require_letter and not has_letter(value):
        return f"{label} must include at least one letter."
    return None


def phone_error(value: str) -> str | None:
    if value and not PHONE_PATTERN.fullmatch(value):
        return "Enter a phone number with 7 to 15 digits and an optional leading +."
    return None
