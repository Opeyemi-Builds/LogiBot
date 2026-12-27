import io as _io
import logging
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
from assistant.llm_service import generate_reply, run_tool
from assistant.confirmations import get_pending, clear_pending, approve_once, classify_reply
import json
import time
from db.messages import (
    save_message,
    get_cached_history,
    append_cached,
)

from core.config import HISTORY_LIMIT

# Per-message cap on history sent to the model so long past replies don't
# eat the context window.
MAX_HISTORY_MESSAGE_CHARS = 1500


def _trim_history(history: list[dict]) -> list[dict]:
    trimmed = []
    for m in history:
        content = m.get("content") or ""
        if len(content) > MAX_HISTORY_MESSAGE_CHARS:
            content = content[:MAX_HISTORY_MESSAGE_CHARS] + " …"
        trimmed.append({**m, "content": content})
    return trimmed

logger = logging.getLogger(__name__)


def _rag_block(user_message: str) -> str:
    """Build a retrieval-augmented context block for the current user message."""
    try:
        from assistant.rag import retrieve_context_block
        return retrieve_context_block(user_message) or ""
    except Exception:
        return ""


def _resolve_pending(user_message: str) -> str:
    """Check a pending destructive action against the user's short yes/no reply."""
    pending = get_pending(CONVERSATION_ID)
    if not pending:
        return ""
    # A confirmation only makes sense right after the question.
    if time.time() - pending.get("at", 0) > 180:
        clear_pending(CONVERSATION_ID)
        return ""
    verdict = classify_reply(user_message)
    if verdict == "confirm":
        tool, args = pending["tool"], pending["args"]
        approve_once(CONVERSATION_ID, tool, args)
        clear_pending(CONVERSATION_ID)
        result = run_tool(tool, args)
        reply = _describe_outcome(tool, args, result)
        return f"<<CONFIRMATION_RESOLVED>><<DIRECT_REPLY>>{reply}"
    if verdict == "cancel":
        clear_pending(CONVERSATION_ID)
        return (
            "<<CONFIRMATION_RESOLVED>><<DIRECT_REPLY>>"
            "Alright, I won't do that."
        )
    return ""


def _describe_outcome(tool: str, args: dict, result: dict) -> str:
    """One spoken-style sentence describing what the confirmed action did."""
    if isinstance(result, dict) and result.get("error"):
        return f"Sorry, that didn't work: {result['error']}"
    if tool == "send_email":
        return f"Done. I sent the email to {args.get('to', 'them')}."
    if tool == "reply_to_email":
        return "Done. I sent the reply."
    if tool == "delete_drive_file":
        return "Done. The file is deleted."
    if tool == "delete_calendar_event":
        return "Done. The event is deleted."
    if tool == "create_calendar_event":
        return "Done. The event is on your calendar and the guests have been invited."
    return "Done."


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
    pending_note = _resolve_pending(user_message)
    messages = [
        {"role": "system", "content": system},
        *_trim_history(history),
        {"role": "user", "content": user_message},
    ]
    if pending_note:
        messages.insert(-1, {"role": "system", "content": pending_note})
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

# Month abbreviations the TTS reads letter-by-letter ("Dec" -> "deck").
_MONTH_ABBR = {
    "jan": "January", "feb": "February", "mar": "March", "apr": "April",
    "jun": "June", "jul": "July", "aug": "August", "sep": "September",
    "sept": "September", "oct": "October", "nov": "November", "dec": "December",
    "mon": "Monday", "tue": "Tuesday", "tues": "Tuesday", "wed": "Wednesday",
    "thu": "Thursday", "thur": "Thursday", "thurs": "Thursday", "fri": "Friday",
    "sat": "Saturday", "sun": "Sunday",
}
# Capitalised only: "the sun" must not become "the Sunday".
_ABBR_RE = re.compile(
    r"\b("
    + "|".join(sorted((k.capitalize() for k in _MONTH_ABBR), key=len, reverse=True))
    + r")\b\.?"
)
# ISO timestamps like 2026-12-27T09:50:00+01:00 or 2026-12-27.
_ISO_TS = re.compile(
    r"\b(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2})(?::\d{2})?"
    r"(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)?\b"
)
_MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]


def _humanize_iso(match: re.Match) -> str:
    year, month, day, hour, minute = match.groups()
    try:
        month_num = int(month)
        if not 1 <= month_num <= 12:
            return match.group(0)
        spoken = f"{_MONTH_NAMES[month_num - 1]} {int(day)}, {int(year)}"
        if hour is not None:
            h = int(hour)
            suffix = "AM" if h < 12 else "PM"
            h12 = h % 12 or 12
            spoken += f" at {h12}:{minute} {suffix}"
        return spoken
    except ValueError:
        return match.group(0)


def clean_for_speech(text: str) -> str:
    """Strip things Orpheus mumbles or misreads: markdown, code, URLs, emoji."""
    t = _CODE_FENCE.sub(" ", text or "")
    t = _MD_LINK.sub(r"\1", t)
    t = _URL.sub(" ", t)
    t = _ISO_TS.sub(_humanize_iso, t)
    t = _ABBR_RE.sub(lambda m: _MONTH_ABBR[m.group(1).lower()], t)
    t = re.sub(r"\b(\d{1,2})(am|pm)\b", r"\1 \2", t, flags=re.IGNORECASE)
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


def synthesize_chunk(text: str) -> dict:
    """Synthesize one sentence to its own WAV so the client can play it at once."""
    spoken = clean_for_speech(text)
    if not spoken:
        return {}
    speech_file_path = new_audio_path()
    try:
        speech_file_path.write_bytes(_synth_wav(spoken))
        prune_audio()
        return {
            "text": spoken,
            "file_path": str(speech_file_path),
            "audio_url": audio_url(speech_file_path),
        }
    except Exception:
        logger.exception("Chunk TTS failed")
        return {}


# Phrases spoken while a tool runs, so the user hears progress instead of silence.
THINKING_LINES: dict[str, tuple[str, ...]] = {
    "get_weather": ("Alright, checking the weather for you, give me a moment.",),
    "list_calendar_events": ("Let me check your calendar.",),
    "create_calendar_event": ("Alright, putting that on your calendar.",),
    "delete_calendar_event": ("One moment, removing that from your calendar.",),
    "search_emails": ("Checking your inbox, one moment.",),
    "read_email": ("Let me open that email.",),
    "send_email": ("Sending that email now.",),
    "reply_to_email": ("Alright, sending your reply.",),
    "create_email_draft": ("Drafting that email now.",),
    "browser_search": ("Let me look that up.",),
    "web_search": ("Let me look that up.",),
    "read_webpage": ("Let me read that page.",),
    "get_daily_briefing": ("Gathering your briefing, give me a moment.",),
    "search_youtube": ("Searching YouTube for you.",),
    "create_reminder": ("Setting that reminder.",),
    "remember_fact": ("Got it, I'll remember that.",),
    "search_knowledge_base": ("Let me search your notes.",),
    "list_files": ("Checking your files.",),
    "take_screenshot": ("Taking a screenshot.",),
    "run_command": ("Running that now.",),
    "open_app": ("Opening that for you.",),
    "open_browser": ("Opening that for you.",),
}
_DEFAULT_THINKING = ("One moment, I'm on it.",)


def thinking_line(tool_names: list[str]) -> str:
    """Pick a spoken filler for the tools about to run ("" if none match)."""
    for name in tool_names:
        lines = THINKING_LINES.get(name)
        if lines:
            return lines[0]
    return _DEFAULT_THINKING[0] if tool_names else ""


def handle_tts(request: InputText) -> dict:
    return generate_speech(request.message)
