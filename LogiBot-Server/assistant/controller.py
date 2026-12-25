from schemas.chatSchema import ChatBody, ChatResponse, ChatMessage
from schemas.speech import InputText
from llm.groq.groq_client import groq_client
from datetime import datetime
from pathlib import Path
from fastapi import HTTPException
from assistant.prompt import SYSTEM_PROMPT


def handle_chat(request: ChatBody) -> ChatResponse:
    messages = [
    {
        "role": "system",
        "content": SYSTEM_PROMPT
    }
]
    messages.extend([
        message.model_dump() for message in request.chat_history
    ])
    messages.append({
        "role": "user",
        "content": request.user_message
    })
    

    groq_response = groq_client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=messages)

    bot_reply = groq_response.choices[0].message.content
    
    updated_history = [
    *request.chat_history,
    ChatMessage(
        role="user",
        content=request.user_message
    ),
    ChatMessage(
        role="assistant",
        content=bot_reply
    )
]

    return ChatResponse(bot_reply=bot_reply,chat_history=updated_history)



SERVER_DIR = Path(__file__).resolve().parent.parent
AUDIO_DIR = SERVER_DIR / "generated_audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

def handle_tts(request: InputText) -> dict:
    date_now = datetime.now().strftime("%Y-%m-%d_%H-%M-%S_%f")
    speech_file_path = AUDIO_DIR / f"{date_now}.wav"

    try:
        response = groq_client.audio.speech.create(
            model="canopylabs/orpheus-v1-english",
            input=request.message,
            voice="troy",
            response_format="wav",
        )

        response.write_to_file(str(speech_file_path))

        return {
            "message": "Text-to-speech conversion successful",
            "file_path": str(speech_file_path),
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Text-to-speech conversion failed.",
        )