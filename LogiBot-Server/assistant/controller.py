from fastapi import HTTPException

from schemas.chatSchema import ChatBody, ChatResponse
from schemas.speech import InputText
from llm.groq.groq_client import groq_client
from core.config import CONVERSATION_ID, TTS_MODEL, TTS_VOICE
from core.audio import new_audio_path, prune_audio, audio_url
from assistant.prompt import build_system_prompt
from assistant.memory import memories_prompt_block
from assistant.llm_service import generate_reply
from db.messages import save_message, get_recent_messages


def _rag_block(user_message: str) -> str:
    """Build a retrieval-augmented context block for the current user message."""
    try:
        from assistant.rag import retrieve_context_block
        return retrieve_context_block(user_message) or ""
    except Exception:
        return ""


def handle_chat(request: ChatBody, retrieve: bool = True) -> ChatResponse:
    conversation_id = CONVERSATION_ID
    history = get_recent_messages(conversation_id)

    rag_block = _rag_block(request.user_message) if retrieve else ""

    messages = [
        {
            "role": "system",
            "content": build_system_prompt(
                memory_block=memories_prompt_block(),
                rag_block=rag_block,
            ),
        },
        *history,
        {
            "role": "user",
            "content": request.user_message,
        },
    ]

    bot_reply = generate_reply(messages)

    save_message(conversation_id, "user", request.user_message)
    save_message(conversation_id, "assistant", bot_reply)

    updated_history = [
        *history,
        {"role": "user", "content": request.user_message},
        {"role": "assistant", "content": bot_reply},
    ]

    return ChatResponse(bot_reply=bot_reply, chat_history=updated_history)


def generate_speech(text: str) -> dict:
    speech_file_path = new_audio_path()
    try:
        response = groq_client.audio.speech.create(
            model=TTS_MODEL,
            input=text,
            voice=TTS_VOICE,
            response_format="wav",
        )
        response.write_to_file(str(speech_file_path))
        prune_audio()
        return {
            "message": "Text-to-speech conversion successful",
            "file_path": str(speech_file_path),
            "audio_url": audio_url(speech_file_path),
        }
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Text-to-speech conversion failed.",
        )


def handle_tts(request: InputText) -> dict:
    return generate_speech(request.message)
