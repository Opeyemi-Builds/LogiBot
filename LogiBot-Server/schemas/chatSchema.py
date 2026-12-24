from pydantic import BaseModel, Field
from typing import Literal


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatBody(BaseModel):
    user_message: str
    chat_history: list[ChatMessage] = Field(default_factory=list)


class ChatResponse(BaseModel):
    bot_reply: str
    chat_history: list[ChatMessage]