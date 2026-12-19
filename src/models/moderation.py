from datetime import UTC, datetime

from src.models.time_utils import format_cairo
from src.repositories import moderation_store, audit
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
    role = role if role in ROLES else ""
    state = state if state in ACCOUNT_STATES else ""
    with database.connection() as connection:
        rows = moderation_store.search_accounts(connection, query, role, state, SEARCH_LIMIT)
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
        account = moderation_store.account(connection, user_id)
        if account is None:
            return None
        if account["state"] == state:
            return {"account": f"This account is already {state.lower()}."}
        moderation_store.set_state(connection, user_id, state)
        action = "Suspended account" if state == "Suspended" else "Reactivated account"
        audit.record(connection, admin_id, action, reason=reason, target_user_id=user_id)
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
    with database.connection() as connection:
        rows = moderation_store.search_listings(connection, query, visibility, SEARCH_LIMIT)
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
        listing = moderation_store.listing(connection, listing_id)
        if listing is None:
            return None
        if bool(listing["removed"]) == removed:
            return {"listing": "This listing is already removed." if removed else "This listing is already visible."}
        moderation_store.set_removed(connection, listing_id, removed)
        action = "Removed listing" if removed else "Restored listing"
        audit.record(connection, admin_id, action, reason=reason, target_listing_id=listing_id)

        verb = "removed" if removed else "restored"
        affected = {listing["recruiter_id"]}
        affected.update(moderation_store.affected_students(connection, listing_id))
        for user_id in affected:
            NotificationService.notify(
                connection, user_id, event_key(f"listing:{listing_id}:{verb}"),
                f"The listing “{listing['title']}” was {verb} by an administrator. Reason: {reason}",
            )
    return {}
