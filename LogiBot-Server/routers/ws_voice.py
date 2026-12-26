"""WebSocket voice chat: persistent connection, event push, streaming-ish replies."""
import base64
import json
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from core.security import check_ws_api_key
from core.events import subscribe
from core.audio import audio_url
from assistant.controller import handle_chat, generate_speech, build_chat_messages
from assistant.llm_service import generate_reply
from db.messages import save_message, append_cached
from core.config import CONVERSATION_ID
from schemas.chatSchema import ChatBody
from llm.groq.groq_client import groq_client
from core.config import STT_MODEL
import asyncio

logger = logging.getLogger(__name__)

router = APIRouter()


# Whisper invents phrases on silence/noise ("Thank you.", "Thanks for watching!",
# ".", " ..."). Those get dropped instead of being fed to the LLM as commands.
_HALLUCINATION_PHRASES = {
    "thank you", "thanks", "thanks for watching", "thank you for watching",
    "thank you for watching!", "subtitles by", "amara.org", "you", "bye",
    "thanks!", "okay.",
}


def _clean_transcript(text: str) -> str:
    """Return a usable transcript, or "" if Whisper produced noise."""
    t = (text or "").strip()
    if not t:
        return ""
    # Too few real characters to be a spoken command.
    if sum(ch.isalnum() for ch in t) < 2:
        return ""
    normalized = t.lower().strip(" .!?,;:\"'")
    if normalized in _HALLUCINATION_PHRASES:
        return ""
    return t


def _transcribe(audio_bytes: bytes, filename: str) -> str:
    transcription = groq_client.audio.transcriptions.create(
        model=STT_MODEL,
        file=(filename, audio_bytes),
        language="en",
        prompt="LogiBot is a personal AI assistant. The user gives short spoken commands about calendar, email, weather, reminders and files.",
    )
    return _clean_transcript(transcription.text)


async def _persist(user_text: str, bot_reply: str) -> None:
    """Save the turn after the reply has been sent (off the hot path)."""
    try:
        await asyncio.to_thread(save_message, CONVERSATION_ID, "user", user_text)
        await asyncio.to_thread(save_message, CONVERSATION_ID, "assistant", bot_reply)
        append_cached(CONVERSATION_ID, "user", user_text)
        append_cached(CONVERSATION_ID, "assistant", bot_reply)
    except Exception:
        logger.exception("Failed to persist voice turn")


async def _sender(ws: WebSocket, sub):
    """Push scheduler/briefing events to the client while connected."""
    try:
        while True:
            event = await sub.get()
            await ws.send_json({"type": "event", **event})
    except Exception:
        pass


@router.websocket("/ws/voice")
async def ws_voice(ws: WebSocket, api_key: str | None = None):
    if not check_ws_api_key(api_key):
        await ws.close(code=1008)
        return

    await ws.accept()
    sub = subscribe()
    sender_task = asyncio.create_task(_sender(ws, sub))
    await ws.send_json({"type": "ready"})

    try:
        while True:
            raw = await ws.receive_text()
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                await ws.send_json({"type": "error", "detail": "Invalid JSON."})
                continue

            kind = msg.get("type", "text")

            if kind == "ping":
                await ws.send_json({"type": "pong"})
                continue

            try:
                if kind == "audio":
                    audio_bytes = base64.b64decode(msg.get("data", ""))
                    filename = msg.get("filename") or "recording.wav"

                    await ws.send_json({"type": "status", "stage": "transcribing"})
                    text = await asyncio.to_thread(_transcribe, audio_bytes, filename)
                    if not text:
                        # Whisper heard only noise — ask for a retry instead of
                        # feeding a hallucinated phrase to the LLM.
                        await ws.send_json({"type": "status", "stage": "listening"})
                        continue
                    await ws.send_json({"type": "transcription", "text": text})

                    await ws.send_json({"type": "status", "stage": "thinking"})
                    _, _, messages = await asyncio.to_thread(build_chat_messages, text, False)
                    bot_reply = await asyncio.to_thread(generate_reply, messages)

                    await ws.send_json({"type": "status", "stage": "speaking"})
                    speech = await asyncio.to_thread(generate_speech, bot_reply)
                    await ws.send_json(
                        {
                            "type": "reply",
                            "transcription": text,
                            "bot_reply": bot_reply,
                            "speech": {"file_path": speech["file_path"], "audio_url": speech["audio_url"]},
                        }
                    )
                    # Persist after the reply is already on the wire.
                    asyncio.create_task(_persist(text, bot_reply))
                elif kind == "text":
                    text = (msg.get("text") or "").strip()
                    if not text:
                        await ws.send_json({"type": "error", "detail": "Empty text."})
                        continue
                    await ws.send_json({"type": "status", "stage": "thinking"})
                    _, _, messages = await asyncio.to_thread(build_chat_messages, text, True)
                    bot_reply = await asyncio.to_thread(generate_reply, messages)
                    speech = None
                    if msg.get("speak", True):
                        await ws.send_json({"type": "status", "stage": "speaking"})
                        speech = await asyncio.to_thread(generate_speech, bot_reply)
                    await ws.send_json(
                        {
                            "type": "reply",
                            "transcription": text,
                            "bot_reply": bot_reply,
                            "speech": {"file_path": speech["file_path"], "audio_url": speech["audio_url"]} if speech else None,
                        }
                    )
                    asyncio.create_task(_persist(text, bot_reply))
                else:
                    await ws.send_json({"type": "error", "detail": f"Unknown message type '{kind}'."})
            except Exception as exc:
                logger.exception("WebSocket request failed")
                await ws.send_json({"type": "error", "detail": str(exc)})
    except WebSocketDisconnect:
        pass
    finally:
        sender_task.cancel()
        sub.close()
