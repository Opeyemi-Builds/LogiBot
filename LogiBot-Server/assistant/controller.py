import io as _io
import re
import wave

from fastapi import HTTPException

from schemas.chatSchema import ChatBody, ChatResponse
from schemas.speech import InputText
from llm.groq.groq_client import groq_client
from core.config import CONVERSATION_ID, TTS_MODEL, TTS_VOICE
from core.audio import new_audio_path, prune_audio, audio_url
from assistant.prompt import build_system_prompt
from assistant.memory import memories_prompt_block
from assistant.llm_service import generate_reply
from db.messages import (
    save_message,
    get_cached_history,
    append_cached,
)

from core.config import HISTORY_LIMIT


def _rag_block(user_message: str) -> str:
    """Build a retrieval-augmented context block for the current user message."""
    try:
        from assistant.rag import retrieve_context_block
        return retrieve_context_block(user_message) or ""
    except Exception:
        return ""


def build_chat_messages(user_message: str, retrieve: bool = True) -> tuple[str, list[dict], list[dict]]:
    """Assemble (system_prompt, history, full_messages) for one turn.

    History is served from the in-process cache after the first fetch so a
    voice turn costs one Supabase read instead of three.
    """
    history = get_cached_history(CONVERSATION_ID, limit=HISTORY_LIMIT)
    rag_block = _rag_block(user_message) if retrieve else ""

    system = build_system_prompt(
        memory_block=memories_prompt_block(),
        rag_block=rag_block,
    )
    messages = [
        {"role": "system", "content": system},
        *history,
        {"role": "user", "content": user_message},
    ]
    return system, history, messages


def handle_chat(request: ChatBody, retrieve: bool = True) -> ChatResponse:
    _, history, messages = build_chat_messages(request.user_message, retrieve=retrieve)

    bot_reply = generate_reply(messages)

    save_message(CONVERSATION_ID, "user", request.user_message)
    save_message(CONVERSATION_ID, "assistant", bot_reply)
    append_cached(CONVERSATION_ID, "user", request.user_message)
    append_cached(CONVERSATION_ID, "assistant", bot_reply)

    updated_history = [
        *history,
        {"role": "user", "content": request.user_message},
        {"role": "assistant", "content": bot_reply},
    ]

    return ChatResponse(bot_reply=bot_reply, chat_history=updated_history)


_CODE_FENCE = re.compile(r"```.*?```", re.S)
_MD_LINK = re.compile(r"\[([^\]]+)\]\([^)]*\)")
_URL = re.compile(r"https?://\S+|www\.\S+")
_EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]+")
_MD_MARKS = re.compile(r"[*_`#>|~]+")
_SPACES = re.compile(r"\s+")
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


def clean_for_speech(text: str) -> str:
    """Strip things Orpheus mumbles or misreads: markdown, code, URLs, emoji."""
    t = _CODE_FENCE.sub(" ", text or "")
    t = _MD_LINK.sub(r"\1", t)
    t = _URL.sub(" ", t)
    t = _EMOJI.sub(" ", t)
    t = _MD_MARKS.sub(" ", t)
    return _SPACES.sub(" ", t).strip()


def chunk_for_speech(text: str, max_chars: int = 320) -> list[str]:
    """Split into sentence-sized chunks; short inputs halve the garble risk."""
    if len(text) <= max_chars:
        return [text] if text else []
    chunks: list[str] = []
    current = ""
    for sentence in _SENTENCE_SPLIT.split(text):
        candidate = f"{current} {sentence}".strip()
        if len(candidate) <= max_chars or not current:
            current = candidate
        else:
            chunks.append(current)
            current = sentence
        while len(current) > max_chars:
            chunks.append(current[:max_chars])
            current = current[max_chars:]
    if current:
        chunks.append(current)
    return chunks


def _synth_wav(text: str) -> bytes:
    response = groq_client.audio.speech.create(
        model=TTS_MODEL,
        input=text,
        voice=TTS_VOICE,
        response_format="wav",
    )
    return response.read()


def generate_speech(text: str) -> dict:
    speech_file_path = new_audio_path()
    chunks = chunk_for_speech(clean_for_speech(text))
    if not chunks:
        raise HTTPException(status_code=400, detail="Nothing to speak.")
    try:
        frames: list[bytes] = []
        params = None
        for chunk in chunks:
            with wave.open(_io.BytesIO(_synth_wav(chunk)), "rb") as reader:
                params = reader.getparams()
                frames.append(reader.readframes(reader.getnframes()))
        with wave.open(str(speech_file_path), "wb") as writer:
            writer.setnchannels(params.nchannels)
            writer.setsampwidth(params.sampwidth)
            writer.setframerate(params.framerate)
            for frame in frames:
                writer.writeframes(frame)
        prune_audio()
        return {
            "message": "Text-to-speech conversion successful",
            "file_path": str(speech_file_path),
            "audio_url": audio_url(speech_file_path),
        }
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Text-to-speech conversion failed.",
        )


def handle_tts(request: InputText) -> dict:
    return generate_speech(request.message)
