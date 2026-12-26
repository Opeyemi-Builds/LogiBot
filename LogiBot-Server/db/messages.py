import logging

from db.supabase import supabase
from core.config import HISTORY_LIMIT

logger = logging.getLogger(__name__)
_cache: dict[str, list[dict]] = {}


def save_message(conversation_id: str, role: str, content: str):
    return supabase.table("messages").insert({
        "conversation_id": conversation_id,
        "role": role,
        "content": content
    }).execute()


def get_recent_messages(conversation_id: str, limit: int = HISTORY_LIMIT):
    recent_messages = (
        supabase.table("messages")
        .select("role, content")
        .eq("conversation_id", conversation_id)
        .order("id", desc=True)
        .limit(limit)
        .execute()
    )
    return list(reversed(recent_messages.data))


def get_cached_history(conversation_id: str, limit: int = HISTORY_LIMIT) -> list[dict]:
    """History from the in-process cache after the first DB fetch."""
    cached = _cache.get(conversation_id)
    if cached is not None:
        return cached[-limit:]
    rows = get_recent_messages(conversation_id, limit)
    _cache[conversation_id] = rows
    return rows


def append_cached(conversation_id: str, role: str, content: str) -> None:
    rows = _cache.setdefault(conversation_id, [])
    rows.append({"role": role, "content": content})


def get_messages_since(conversation_id: str, since_iso: str, limit: int = 200):
    """Return messages created at/after `since_iso` (used by RAG over past chats)."""
    rows = (
        supabase.table("messages")
        .select("id, role, content, created_at")
        .eq("conversation_id", conversation_id)
        .gte("created_at", since_iso)
        .order("id", desc=False)
        .limit(limit)
        .execute()
    )
    return rows.data or []
