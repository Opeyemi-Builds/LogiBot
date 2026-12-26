"""Tool-facing RAG wrappers + Drive ingestion helpers."""
from assistant.rag import (
    search,
    add_document,
    split_text,
    embed_texts,
)
from db.supabase import supabase
from core.config import CONVERSATION_ID
from tools.drive_tools import search_drive_files, read_drive_file


def search_knowledge_base(query: str, top_k: int = 5) -> dict:
    """Search indexed documents, notes, and past conversations."""
    return search(query, top_k=top_k)


def index_text(content: str, source: str = "note") -> dict:
    """Add a piece of text to the knowledge base."""
    return add_document(content, source=source)


def ingest_drive_file(file_id: str, max_chars: int = 200000) -> dict:
    """Fetch a Drive file and index its text."""
    meta = read_drive_file(file_id, max_chars=max_chars)
    if not isinstance(meta, dict) or meta.get("error"):
        return {"error": (meta or {}).get("error", "Could not read Drive file.")}
    name = meta.get("name") or file_id
    return add_document(meta.get("content", ""), source=f"drive:{name}")


def ingest_drive_folder(query: str = "", page_size: int = 25) -> dict:
    """Index a batch of Drive files matching a name query."""
    listed = search_drive_files(query=query, page_size=page_size)
    if not isinstance(listed, dict) or listed.get("error"):
        return listed
    results = []
    for f in listed.get("files", []):
        mime = f.get("mime_type", "")
        if mime not in (
            "application/vnd.google-apps.document",
            "application/vnd.google-apps.spreadsheet",
            "text/plain",
            "application/pdf",
        ) and "text" not in mime:
            continue
        results.append(ingest_drive_file(f["id"]))
    return {"indexed": len(results), "results": results}


def ingest_chat_history() -> dict:
    """Index the recent conversation messages as searchable knowledge."""
    try:
        rows = (
            supabase.table("messages")
            .select("id, role, content, created_at")
            .eq("conversation_id", CONVERSATION_ID)
            .order("id", desc=True)
            .limit(500)
            .execute()
        ).data or []
    except Exception as exc:
        return {"error": f"Could not load messages: {exc}"}
    if not rows:
        return {"indexed": 0, "note": "No messages to index."}

    # Group consecutive messages into chunks of ~2000 chars.
    rows = list(reversed(rows))
    chunks = []
    current = []
    size = 0
    for r in rows:
        line = f"{r['role'].upper()}: {r['content']}"
        current.append(line)
        size += len(line)
        if size >= 2000:
            chunks.append("\n".join(current))
            current = []
            size = 0
    if current:
        chunks.append("\n".join(current))

    indexed = 0
    for i, chunk in enumerate(chunks):
        res = add_document(chunk, source=f"chat-history:{i+1}")
        if res.get("status") == "indexed":
            indexed += 1
    return {"indexed": indexed, "chunks": len(chunks)}
