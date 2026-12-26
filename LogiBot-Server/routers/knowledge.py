"""Knowledge base admin endpoints (RAG)."""
from fastapi import APIRouter, Depends, UploadFile, File
from pydantic import BaseModel

from core.security import require_api_key
from assistant import rag
from tools import rag_tool

router = APIRouter(prefix="/knowledge", dependencies=[Depends(require_api_key)])


class IndexTextBody(BaseModel):
    content: str
    source: str = "text"


@router.get("/documents")
def documents():
    return rag.list_documents()


@router.post("/index-text")
def index_text(body: IndexTextBody):
    return rag.add_document(body.content, source=body.source)


@router.post("/index-file")
async def index_file(file: UploadFile = File(...)):
    raw = await file.read()
    text = raw.decode("utf-8", errors="replace")
    return rag.add_document(text, source=f"file:{file.filename or 'upload'}")


@router.post("/ingest-drive")
def ingest_drive(query: str = "", page_size: int = 25):
    return rag_tool.ingest_drive_folder(query=query, page_size=page_size)


@router.post("/ingest-chat-history")
def ingest_chat_history():
    return rag_tool.ingest_chat_history()


@router.get("/search")
def search(q: str, top_k: int = 5):
    return rag.search(q, top_k=top_k)


@router.delete("/documents/{document_id}")
def delete_document(document_id: str):
    return rag.delete_document(document_id)
