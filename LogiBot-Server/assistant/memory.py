"""Long-term memory: small facts the user wants LogiBot to remember."""
import logging

from db.supabase import supabase
from core.config import CONVERSATION_ID
from core.cache import get_or_set, invalidate

_MEM_KEY = "memories"

logger = logging.getLogger(__name__)

TABLE = "memories"


def remember_fact(content: str, category: str = "general") -> dict:
    """Store or refresh a long-term fact about the user."""
    content = " ".join(content.strip().split())
    if not content:
        return {"error": "Content is empty."}

    # Deduplicate exact/near-exact duplicates by lowercased content.
    try:
        existing = (
            supabase.table(TABLE)
            .select("id, content")
            .eq("conversation_id", CONVERSATION_ID)
            .ilike("content", content)
            .limit(1)
            .execute()
        ).data
        if existing:
            return {"status": "already_remembered", "id": existing[0]["id"], "content": existing[0]["content"]}
    except Exception:
        logger.exception("Memory dedupe lookup failed; continuing")

    try:
        row = (
            supabase.table(TABLE)
            .insert(
                {
                    "conversation_id": CONVERSATION_ID,
                    "content": content,
                    "category": category or "general",
                }
            )
            .execute()
        ).data
        invalidate(_MEM_KEY)
        return {"status": "remembered", "id": row[0]["id"] if row else None, "content": content}
    except Exception:
        logger.exception("Failed to store memory")
        return {"error": "Failed to store memory (is the memories table created?)."}


def get_memories() -> list[dict]:
    return get_or_set(_MEM_KEY, 120, _load_memories)


def _load_memories() -> list[dict]:
    try:
        rows = (
            supabase.table(TABLE)
            .select("id, content, category, created_at")
            .eq("conversation_id", CONVERSATION_ID)
            .order("created_at", desc=False)
            .limit(200)
            .execute()
        ).data
        return rows or []
    except Exception:
        logger.exception("Failed to load memories")
        return []


def list_memories() -> dict:
    mem = get_memories()
    return {"count": len(mem), "memories": [{"id": m["id"], "category": m.get("category"), "content": m["content"]} for m in mem]}


def forget_memory(memory_id: str) -> dict:
    try:
        supabase.table(TABLE).delete().eq("id", memory_id).execute()
        invalidate(_MEM_KEY)
        return {"status": "forgotten", "id": memory_id}
    except Exception:
        logger.exception("Failed to forget memory")
        return {"error": "Failed to delete memory."}


def memories_prompt_block() -> str:
    """Render stored facts for inclusion in the system prompt."""
    mem = get_memories()
    if not mem:
        return ""
    lines = [f"- {m['content']}" for m in mem[:100]]
    return (
        "\nLONG-TERM MEMORY (facts you have been asked to remember about the user)\n"
        + "\n".join(lines)
        + "\nUse these naturally when relevant; never contradict them.\n"
    )
