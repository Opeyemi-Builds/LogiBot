from fastapi import APIRouter
from schemas.chatSchema import ChatBody, ChatResponse, ChatMessage
from llm.groq.groq_client import groq_client

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
def recieve_chat(request: ChatBody):

    messages = [
        {"role": "system", "content": "You are LogiBot, a very good personal assistant."}
    ]

    messages.extend(
        message.model_dump() for message in request.chat_history
    )

    messages.append({
        "role": "user",
        "content": request.user_message
    })

    groq_response = groq_client.chat.completions.create(
        messages=messages,
        model="openai/gpt-oss-20b",
    )

    bot_reply = groq_response.choices[0].message.content or ""

    updated_history = [
        *request.chat_history,
        ChatMessage(role="user", content=request.user_message),
        ChatMessage(role="assistant", content=bot_reply)
    ]

    return ChatResponse(
        bot_reply=bot_reply,
        chat_history=updated_history
    )