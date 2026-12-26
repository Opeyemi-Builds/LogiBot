from fastapi import APIRouter, Depends

from schemas.chatSchema import ChatBody, ChatResponse
from assistant.controller import handle_chat
from core.security import require_api_key

router = APIRouter(dependencies=[Depends(require_api_key)])


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatBody):
    return handle_chat(request)
