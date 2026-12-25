from datetime import datetime
from pathlib import Path

from fastapi import HTTPException

from schemas.chatSchema import ChatBody, ChatResponse
from schemas.speech import InputText
from llm.groq.groq_client import groq_client
from assistant.prompt import SYSTEM_PROMPT
from assistant.llm_service import generate_reply
from db.messages import save_message, get_recent_messages


def handle_chat(request: ChatBody) -> ChatResponse:

    conversation_id = "Logibot-Main"

    # Retrieve previous conversation.
    history = get_recent_messages(conversation_id)

    # Prepare the messages for the LLM.
    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        },
        *history,
        {
            "role": "user",
            "content": request.user_message
        }
    ]

    # Generate the answer, including any tool calls.
    bot_reply = generate_reply(messages)

    # Save the completed exchange.
    save_message(
        conversation_id,
        "user",
        request.user_message
    )

    save_message(
        conversation_id,
        "assistant",
        bot_reply
    )

    # Prepare the response history.
    updated_history = [
        *history,
        {
            "role": "user",
            "content": request.user_message
        },
        {
            "role": "assistant",
            "content": bot_reply
        }
    ]

    return ChatResponse(
        bot_reply=bot_reply,
        chat_history=updated_history
    )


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
            response_format="wav"
        )

        response.write_to_file(str(speech_file_path))

        return {
            "message": "Text-to-speech conversion successful",
            "file_path": str(speech_file_path)
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Text-to-speech conversion failed."
        )