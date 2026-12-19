from datetime import UTC, datetime

from src.models import audit_entry
from src.models.time_utils import format_cairo
from src.services.database import Database
from src.services.notification_service import NotificationService

ROLES = ("Student", "Recruiter", "Administrator")
ACCOUNT_STATES = ("Active", "Suspended")
REASON_LIMIT = 500
SEARCH_LIMIT = 100


def event_key(prefix: str) -> str:
    return f"{prefix}:{datetime.now(UTC).isoformat(timespec='microseconds')}"


def clean_reason(reason: str) -> tuple[str, str | None]:
    reason = (reason or "").strip()
    if len(reason) > REASON_LIMIT:
        return reason, f"Keep the reason to {REASON_LIMIT} characters or fewer."
    return reason, None


def search_accounts(database: Database, query: str = "", role: str = "", state: str = "") -> list[dict]:
    clauses, parameters = [], []
    if query.strip():
        clauses.append("(email LIKE ? COLLATE NOCASE OR full_name LIKE ? COLLATE NOCASE)")
        parameters += [f"%{query.strip()}%"] * 2
    if role in ROLES:
        clauses.append("role = ?")
        parameters.append(role)
    if state in ACCOUNT_STATES:
        clauses.append("state = ?")
        parameters.append(state)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    with database.connection() as connection:
        rows = connection.execute(
            f"SELECT id, full_name, email, role, state, created_at FROM users {where} ORDER BY created_at DESC, id DESC LIMIT ?",
            (*parameters, SEARCH_LIMIT),
        ).fetchall()
    accounts = []
    for row in rows:
        account = dict(row)
        account["created_display"] = format_cairo(account["created_at"])
        accounts.append(account)
    return accounts


def set_account_state(database: Database, admin_id: int, user_id: int, state: str, reason: str) -> dict[str, str] | None:
    if state not in ACCOUNT_STATES:
        return {"account": "Choose suspend or reactivate."}
    if state == "Suspended" and user_id == admin_id:
        return {"account": "You cannot suspend your own account."}
    reason, reason_error = clean_reason(reason)
    if reason_error:
        return {"account": reason_error}

    with database.transaction() as connection:
        account = connection.execute("SELECT id, state FROM users WHERE id = ?", (user_id,)).fetchone()
        if account is None:
            return None
        if account["state"] == state:
            return {"account": f"This account is already {state.lower()}."}
        connection.execute(
            "UPDATE users SET state = ?, session_version = session_version + 1 WHERE id = ?", (state, user_id)
        )
        action = "Suspended account" if state == "Suspended" else "Reactivated account"
        audit_entry.record(connection, admin_id, action, reason=reason, target_user_id=user_id)
        message = (
            "Your account was suspended by an administrator."
            if state == "Suspended"
            else "Your account was reactivated. You can log in again."
        )
        if reason:
            message += f" Reason: {reason}"
        NotificationService.notify(connection, user_id, event_key(f"account:{user_id}:{state}"), message)
    return {}


def search_listings(database: Database, query: str = "", visibility: str = "") -> list[dict]:
    clauses, parameters = [], []
    if query.strip():
        clauses.append("(listings.title LIKE ? COLLATE NOCASE OR companies.name LIKE ? COLLATE NOCASE)")
        parameters += [f"%{query.strip()}%"] * 2
    if visibility == "visible":
        clauses.append("listings.removed = 0")
    elif visibility == "removed":
        clauses.append("listings.removed = 1")
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    with database.connection() as connection:
        rows = connection.execute(
            f"""
            SELECT listings.id, listings.title, listings.state, listings.removed, listings.deadline,
                   companies.name AS company_name,
                   (SELECT COUNT(*) FROM applications WHERE applications.listing_id = listings.id) AS applicant_count
            FROM listings JOIN companies ON companies.id = listings.company_id
            {where}
            ORDER BY listings.created_at DESC, listings.id DESC
            LIMIT ?
            """,
            (*parameters, SEARCH_LIMIT),
        ).fetchall()
    listings = []
    for row in rows:
        item = dict(row)
        item["deadline_display"] = format_cairo(item["deadline"])
        listings.append(item)
    return listings


def set_listing_removed(database: Database, admin_id: int, listing_id: int, removed: bool, reason: str) -> dict[str, str] | None:
    reason, reason_error = clean_reason(reason)
    if reason_error:
        return {"listing": reason_error}
    if not reason:
        return {"listing": "Enter a reason before removing or restoring a listing."}

    with database.transaction() as connection:
        listing = connection.execute(
            """
            SELECT listings.id, listings.title, listings.removed, companies.recruiter_id
            FROM listings JOIN companies ON companies.id = listings.company_id
            WHERE listings.id = ?
            """,
            (listing_id,),
        ).fetchone()
        if listing is None:
            return None
        if bool(listing["removed"]) == removed:
            return {"listing": "This listing is already removed." if removed else "This listing is already visible."}
        connection.execute("UPDATE listings SET removed = ? WHERE id = ?", (int(removed), listing_id))
        action = "Removed listing" if removed else "Restored listing"
        audit_entry.record(connection, admin_id, action, reason=reason, target_listing_id=listing_id)

        verb = "removed" if removed else "restored"
        affected = {listing["recruiter_id"]}
        affected.update(
            row["student_id"] for row in connection.execute(
                "SELECT DISTINCT student_id FROM applications WHERE listing_id = ? AND status <> 'Withdrawn'",
                (listing_id,),
            )
        )
        for user_id in affected:
            NotificationService.notify(
                connection, user_id, event_key(f"listing:{listing_id}:{verb}"),
                f"The listing “{listing['title']}” was {verb} by an administrator. Reason: {reason}",
            )
    return {}