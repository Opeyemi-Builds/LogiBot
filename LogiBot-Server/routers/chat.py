from fastapi import APIRouter

from schemas.chatSchema import ChatBody, ChatResponse
from assistant.controller import handle_chat

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatBody):

    return handle_chat(request)