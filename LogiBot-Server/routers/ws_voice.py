"""WebSocket voice chat: persistent connection, event push, streaming-ish replies."""
import base64
import json
import logging
import threading

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from core.security import check_ws_api_key
from core.events import subscribe
from core.audio import audio_url
from assistant.controller import (
    handle_chat,
    generate_speech,
    build_chat_messages,
    synthesize_chunk,
    thinking_line,
)
from assistant.llm_service import generate_reply
from db.messages import save_message, append_cached
from core.config import CONVERSATION_ID
from schemas.chatSchema import ChatBody
from llm.groq.groq_client import groq_client
from routers.stt import transcribe_audio
from core.config import STT_MODEL, STT_PARTIAL_MODEL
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
    return _clean_transcript(transcribe_audio(audio_bytes, filename))


async def _stream_turn(
    ws: WebSocket,
    messages: list[dict],
    stop_flag: threading.Event,
    interrupt_event: asyncio.Event,
) -> tuple[str, int, bool]:
    """Run the LLM turn and push audio sentence-by-sentence as it streams.

    Returns (bot_reply, chunks_sent, interrupted). A short filler line is
    spoken in parallel when a tool starts. When the client sends "interrupt"
    (the user started talking over LogiBot) the turn is abandoned mid-stream.
    """
    loop = asyncio.get_running_loop()
    queue: asyncio.Queue = asyncio.Queue()

    def emit(kind: str, payload) -> None:
        loop.call_soon_threadsafe(queue.put_nowait, (kind, payload))

    def worker() -> None:
        filler_sent = {"done": False}

        def on_tools(names: list[str]) -> None:
            if stop_flag.is_set() or filler_sent["done"]:
                return
            line = thinking_line(names)
            if not line:
                return
            filler_sent["done"] = True

            def speak_filler() -> None:
                if stop_flag.is_set():
                    return
                chunk = synthesize_chunk(line)
                if chunk and not stop_flag.is_set():
                    emit("chunk", {**chunk, "interim": True})

            threading.Thread(target=speak_filler, daemon=True).start()

        def on_sentence(sentence: str) -> None:
            if stop_flag.is_set():
                return
            chunk = synthesize_chunk(sentence)
            if chunk and not stop_flag.is_set():
                emit("chunk", {**chunk, "interim": False})

        try:
            reply = generate_reply(messages, on_sentence=on_sentence, on_tools=on_tools)
            emit("done", reply)
        except Exception as exc:  # surfaced to the client below
            emit("error", exc)

    task = asyncio.create_task(asyncio.to_thread(worker))
    chunks_sent = 0
    reply = ""
    while True:
        getter = asyncio.create_task(queue.get())
        interrupter = asyncio.create_task(interrupt_event.wait())
        done, _ = await asyncio.wait(
            {getter, interrupter}, return_when=asyncio.FIRST_COMPLETED
        )
        if interrupter in done and interrupt_event.is_set():
            getter.cancel()
            stop_flag.set()
            await task
            return "", chunks_sent, True
        interrupter.cancel()
        kind, payload = getter.result()
        if kind == "chunk":
            await ws.send_json({"type": "speech_chunk", **payload})
            chunks_sent += 1
        elif kind == "done":
            reply = payload
            break
        elif kind == "error":
            await task
            raise payload
    await task
    return reply, chunks_sent, False



async def _persist(user_text: str, bot_reply: str) -> None:
    """Save the turn after the reply has been sent (off the hot path)."""
    try:
        await asyncio.to_thread(save_message, CONVERSATION_ID, "user", user_text)
        await asyncio.to_thread(save_message, CONVERSATION_ID, "assistant", bot_reply)
        append_cached(CONVERSATION_ID, "user", user_text)
        append_cached(CONVERSATION_ID, "assistant", bot_reply)
    except Exception:
        logger.exception("Failed to persist voice turn")


async def _partial_transcript(ws: WebSocket, msg: dict, state: dict) -> None:
    """Transcribe an in-progress utterance and push live text to the client."""
    seq = msg.get("seq", 0)
    state["partial_running"] = True
    try:
        audio_bytes = base64.b64decode(msg.get("data", ""))
        text = await asyncio.to_thread(
            transcribe_audio, audio_bytes, "partial.wav", STT_PARTIAL_MODEL
        )
        text = _clean_transcript(text)
        if text and not state["busy"] and seq >= state["partial_seq"]:
            state["partial_seq"] = seq
            await ws.send_json({"type": "partial", "text": text, "seq": seq})
    except Exception:
        logger.debug("Partial transcription failed", exc_info=True)
    finally:
        state["partial_running"] = False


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
    # Live-partial bookkeeping for this connection.
    state = {"busy": False, "partial_running": False, "partial_seq": -1}
    inbox: asyncio.Queue = asyncio.Queue()
    interrupt_event = asyncio.Event()

    async def _reader() -> None:
        """Read frames continuously so an interrupt can arrive mid-turn."""
        try:
            while True:
                raw = await ws.receive_text()
                try:
                    incoming = json.loads(raw)
                except json.JSONDecodeError:
                    await inbox.put({"_bad": True})
                    continue
                if incoming.get("type") == "interrupt":
                    interrupt_event.set()
                    continue
                await inbox.put(incoming)
        except Exception:
            await inbox.put(None)

    reader_task = asyncio.create_task(_reader())
    await ws.send_json({"type": "ready"})

    try:
        while True:
            msg = await inbox.get()
            if msg is None:
                break
            if msg.get("_bad"):
                await ws.send_json({"type": "error", "detail": "Invalid JSON."})
                continue

            kind = msg.get("type", "text")

            if kind == "ping":
                await ws.send_json({"type": "pong"})
                continue

            if kind == "partial":
                # Skip if a partial is already in flight — only the newest
                # text matters for the live caption.
                if not state["partial_running"] and not state["busy"]:
                    asyncio.create_task(_partial_transcript(ws, msg, state))
                continue

            try:
                state["busy"] = True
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
                    await ws.send_json({"type": "status", "stage": "speaking"})
                    interrupt_event.clear()
                    stop_flag = threading.Event()
                    bot_reply, chunks_sent, interrupted = await _stream_turn(
                        ws, messages, stop_flag, interrupt_event
                    )
                    if interrupted:
                        await ws.send_json({"type": "status", "stage": "listening"})
                        continue
                    await ws.send_json(
                        {
                            "type": "reply",
                            "transcription": text,
                            "bot_reply": bot_reply,
                            "speech": None,
                            "streamed_audio": chunks_sent > 0,
                        }
                    )
                    asyncio.create_task(_persist(text, bot_reply))
                elif kind == "text":
                    text = (msg.get("text") or "").strip()
                    if not text:
                        await ws.send_json({"type": "error", "detail": "Empty text."})
                        continue
                    await ws.send_json({"type": "status", "stage": "thinking"})
                    _, _, messages = await asyncio.to_thread(build_chat_messages, text, True)
                    chunks_sent = 0
                    if msg.get("speak", True):
                        await ws.send_json({"type": "status", "stage": "speaking"})
                        interrupt_event.clear()
                        stop_flag = threading.Event()
                        bot_reply, chunks_sent, interrupted = await _stream_turn(
                            ws, messages, stop_flag, interrupt_event
                        )
                    else:
                        interrupted = False
                        bot_reply = await asyncio.to_thread(generate_reply, messages)
                    if interrupted:
                        await ws.send_json({"type": "status", "stage": "listening"})
                        continue
                    await ws.send_json(
                        {
                            "type": "reply",
                            "transcription": text,
                            "bot_reply": bot_reply,
                            "speech": None,
                            "streamed_audio": chunks_sent > 0,
                        }
                    )
                    asyncio.create_task(_persist(text, bot_reply))
                else:
                    await ws.send_json({"type": "error", "detail": f"Unknown message type '{kind}'."})
            except Exception as exc:
                logger.exception("WebSocket request failed")
                await ws.send_json({"type": "error", "detail": str(exc)})
            finally:
                state["busy"] = False
    except WebSocketDisconnect:
        pass
    finally:
        sender_task.cancel()
        reader_task.cancel()
        sub.close()
