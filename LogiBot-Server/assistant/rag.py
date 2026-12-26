"""RAG: local text chunking + embeddings + Supabase storage + similarity search.

Design (single-user, no extra services):
- `documents` table: id, conversation_id, source, content, embedding (jsonb)
- `chunks` table:    id, document_id, conversation_id, source, content, embedding (jsonb)
We keep embeddings as JSON arrays and compute cosine similarity in Python so no
pgvector extension is required. For a personal corpus (hundreds/thousands of
chunks) this is fine; swap to pgvector later if it grows.
"""
import json
import logging
import math
from typing import Any

import httpx

from core.config import (
    CONVERSATION_ID,
    RAG_CHUNK_SIZE,
    RAG_CHUNK_OVERLAP,
    RAG_TOP_K,
    RAG_EMBEDDING_MODEL,
    RAG_ENABLED,
)
from db.supabase import supabase

logger = logging.getLogger(__name__)

CHUNKS_TABLE = "chunks"
DOCS_TABLE = "documents"



def split_text(text: str, chunk_size: int | None = None, overlap: int | None = None) -> list[str]:
    text = (text or "").strip()
    if not text:
        return []
    chunk_size = chunk_size or RAG_CHUNK_SIZE
    overlap = overlap if overlap is not None else RAG_CHUNK_OVERLAP
    overlap = max(0, min(overlap, chunk_size // 2))

    chunks = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(text):
            break
        start = end - overlap
    return chunks



def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed a batch of texts. Tries Groq, falls back to a deterministic hash embedding."""
    if not texts:
        return []
    try:
        embeddings = _embed_with_groq(texts)
        if embeddings:
            return embeddings
    except Exception:
        logger.warning("Groq embedding failed; using local hash embeddings", exc_info=True)
    return [_hash_embedding(t) for t in texts]


_EMBED_URL = "https://api.groq.com/openai/v1/embeddings"


def _embed_with_groq(texts: list[str]) -> list[list[float]]:
    from llm.groq.groq_client import groq_client
    resp = groq_client.embeddings.create(model=RAG_EMBEDDING_MODEL, input=texts)
    return [d.embedding for d in resp.data]


def _hash_embedding(text: str, dim: int = 256) -> list[float]:
    """Deterministic bag-of-words hashing embedding (no external calls).

    Used as a fallback when no embedding API is available. Gives usable
    keyword-overlap similarity for a personal corpus.
    """
    vec = [0.0] * dim
    tokens = "".join(ch.lower() if ch.isalnum() else " " for ch in text).split()
    for tok in tokens:
        h = hash(tok) & 0xFFFFFFFF
        vec[h % dim] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def _cosine(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)



def add_document(content: str, source: str = "manual") -> dict:
    """Chunk and index a document. Returns counts."""
    chunks = split_text(content)
    if not chunks:
        return {"error": "No content to index."}

    try:
        embeds = embed_texts(chunks)
        doc_row = (
            supabase.table(DOCS_TABLE)
            .insert(
                {
                    "conversation_id": CONVERSATION_ID,
                    "source": source,
                    "content": content[:20000],
                    "chunk_count": len(chunks),
                }
            )
            .execute()
        ).data
        doc_id = doc_row[0]["id"] if doc_row else None

        rows = [
            {
                "document_id": doc_id,
                "conversation_id": CONVERSATION_ID,
                "source": source,
                "content": c,
                "embedding": emb,
            }
            for c, emb in zip(chunks, embeds)
        ]
        # Insert in batches of 100.
        for i in range(0, len(rows), 100):
            supabase.table(CHUNKS_TABLE).insert(rows[i : i + 100]).execute()

        return {"status": "indexed", "document_id": doc_id, "chunks": len(chunks), "source": source}
    except Exception as exc:
        logger.exception("Indexing failed")
        return {"error": f"Indexing failed: {exc}"}


def list_documents() -> dict:
    try:
        rows = (
            supabase.table(DOCS_TABLE)
            .select("id, source, chunk_count, created_at")
            .eq("conversation_id", CONVERSATION_ID)
            .order("created_at", desc=True)
            .limit(100)
            .execute()
        ).data or []
        return {"count": len(rows), "documents": rows}
    except Exception:
        logger.exception("Failed to list documents")
        return {"error": "Failed to list documents."}


def delete_document(document_id: str) -> dict:
    try:
        supabase.table(CHUNKS_TABLE).delete().eq("document_id", document_id).execute()
        supabase.table(DOCS_TABLE).delete().eq("id", document_id).execute()
        return {"status": "deleted", "id": document_id}
    except Exception:
        logger.exception("Failed to delete document")
        return {"error": "Failed to delete document."}


# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------
def search(query: str, top_k: int | None = None) -> dict:
    """Semantic-ish search across indexed chunks."""
    if not RAG_ENABLED:
        return {"count": 0, "results": [], "note": "RAG disabled via config."}
    if not query or not query.strip():
        return {"error": "Empty query."}
    top_k = top_k or RAG_TOP_K

    try:
        rows = (
            supabase.table(CHUNKS_TABLE)
            .select("id, source, content, embedding, document_id")
            .eq("conversation_id", CONVERSATION_ID)
            .limit(5000)
            .execute()
        ).data or []
    except Exception:
        logger.exception("Failed to load chunks")
        return {"error": "Failed to search knowledge base."}

    if not rows:
        return {"count": 0, "results": [], "note": "Knowledge base is empty."}

    q_emb = embed_texts([query])[0]
    scored = []
    for row in rows:
        emb = row.get("embedding")
        if isinstance(emb, str):
            try:
                emb = json.loads(emb)
            except Exception:
                emb = None
        if not emb:
            continue
        scored.append((_cosine(q_emb, emb), row))

    scored.sort(key=lambda x: x[0], reverse=True)
    results = [
        {
            "score": round(score, 4),
            "source": row.get("source"),
            "document_id": row.get("document_id"),
            "content": row.get("content"),
        }
        for score, row in scored[: max(1, min(top_k, 20))]
    ]
    return {"count": len(results), "results": results}


def retrieve_context_block(user_message: str, top_k: int | None = None) -> str:
    """Format top search hits into a system-prompt block ("" if nothing useful)."""
    if not RAG_ENABLED:
        return ""
    res = search(user_message, top_k=top_k)
    if not isinstance(res, dict) or not res.get("results"):
        return ""
    # Only include reasonably relevant hits.
    hits = [r for r in res["results"] if r.get("score", 0) >= 0.05]
    if not hits:
        return ""
    lines = []
    for h in hits[:5]:
        lines.append(f"[{h.get('source') or 'unknown'}]\n{h['content'].strip()}")
    return (
        "RELEVANT KNOWLEDGE BASE CONTEXT (use if helpful; cite the source label):\n"
        + "\n---\n".join(lines)
    )
