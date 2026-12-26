from db.supabase import supabase
from core.config import HISTORY_LIMIT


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
