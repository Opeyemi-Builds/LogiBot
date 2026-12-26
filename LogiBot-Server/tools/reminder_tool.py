"""Reminders and alarms backed by Supabase, fired by the background scheduler."""
import logging
from datetime import datetime, timezone, timedelta

from db.supabase import supabase
from core.config import CONVERSATION_ID

logger = logging.getLogger(__name__)
TABLE = "reminders"
LAGOS = timezone(timedelta(hours=1))


def _to_utc_iso(dt_iso: str) -> str | None:
    """Parse an ISO string (with or without offset) into a UTC ISO timestamp."""
    try:
        dt = datetime.fromisoformat(dt_iso.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            # Assume Lagos time if naive.
            dt = dt.replace(tzinfo=LAGOS)
        return dt.astimezone(timezone.utc).isoformat()
    except Exception:
        return None


def create_reminder(message: str, remind_at_iso: str) -> dict:
    """Schedule a reminder. remind_at_iso should be ISO 8601 in Africa/Lagos (+01:00)."""
    if not message or not message.strip():
        return {"error": "Reminder message is required."}
    when_utc = _to_utc_iso(remind_at_iso)
    if not when_utc:
        return {"error": f"Invalid time '{remind_at_iso}'. Use ISO 8601, e.g. 2026-12-27T16:00:00+01:00."}
    try:
        row = (
            supabase.table(TABLE)
            .insert(
                {
                    "conversation_id": CONVERSATION_ID,
                    "message": message.strip(),
                    "remind_at": when_utc,
                    "fired": False,
                }
            )
            .execute()
        ).data
        return {"status": "scheduled", "id": row[0]["id"] if row else None, "message": message, "remind_at": when_utc}
    except Exception:
        logger.exception("Failed to create reminder")
        return {"error": "Failed to save reminder (is the reminders table created?)."}


def list_reminders() -> dict:
    try:
        rows = (
            supabase.table(TABLE)
            .select("id, message, remind_at, fired")
            .eq("conversation_id", CONVERSATION_ID)
            .eq("fired", False)
            .order("remind_at", desc=False)
            .limit(50)
            .execute()
        ).data or []
        return {"count": len(rows), "reminders": rows}
    except Exception:
        logger.exception("Failed to list reminders")
        return {"error": "Failed to load reminders."}


def delete_reminder(reminder_id: str) -> dict:
    try:
        supabase.table(TABLE).delete().eq("id", reminder_id).execute()
        return {"status": "deleted", "id": reminder_id}
    except Exception:
        logger.exception("Failed to delete reminder")
        return {"error": "Failed to delete reminder."}


def due_reminders() -> list[dict]:
    """Return unfired reminders whose time has passed."""
    now = datetime.now(timezone.utc).isoformat()
    try:
        rows = (
            supabase.table(TABLE)
            .select("id, message, remind_at")
            .eq("conversation_id", CONVERSATION_ID)
            .eq("fired", False)
            .lte("remind_at", now)
            .order("remind_at", desc=False)
            .limit(25)
            .execute()
        ).data or []
        return rows
    except Exception:
        logger.exception("Failed to poll reminders")
        return []


def mark_fired(reminder_id: str) -> None:
    try:
        supabase.table(TABLE).update({"fired": True}).eq("id", reminder_id).execute()
    except Exception:
        logger.exception("Failed to mark reminder fired")
