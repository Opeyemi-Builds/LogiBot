import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

SERVER_DIR = Path(__file__).resolve().parent.parent
AUDIO_DIR = SERVER_DIR / "generated_audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Identity / auth
# ---------------------------------------------------------------------------
# Single-user mode: the only conversation is "Logibot-Main".
CONVERSATION_ID = "Logibot-Main"

# Optional API key. When set, all /api/* endpoints (and the voice WebSocket)
# require `X-API-Key: <key>` (or `?api_key=` for the WebSocket).
API_KEY = os.getenv("LOGIBOT_API_KEY", "").strip()

# CORS origins. Empty / "*" in dev means allow all.
_origins = os.getenv("LOGIBOT_ALLOWED_ORIGINS", "*").strip()
ALLOWED_ORIGINS = ["*"] if _origins in ("*", "") else [o.strip() for o in _origins.split(",") if o.strip()]

# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------
MODEL = os.getenv("LOGIBOT_LLM_MODEL", "openai/gpt-oss-20b")
STT_MODEL = "whisper-large-v3-turbo"
TTS_MODEL = "canopylabs/orpheus-v1-english"
TTS_VOICE = "troy"

# ---------------------------------------------------------------------------
# Misc
# ---------------------------------------------------------------------------
# How many recent messages to pull from Supabase per request.
HISTORY_LIMIT = int(os.getenv("LOGIBOT_HISTORY_LIMIT", "20"))

# How many audio files to keep in generated_audio/ before pruning old ones.
AUDIO_KEEP = int(os.getenv("LOGIBOT_AUDIO_KEEP", "50"))

# How often (seconds) the scheduler wakes up to check due reminders.
REMINDER_POLL_SECONDS = int(os.getenv("LOGIBOT_REMINDER_POLL", "15"))

# Daily briefing hour (local Africa/Lagos time, 24h).
BRIEFING_HOUR = int(os.getenv("LOGIBOT_BRIEFING_HOUR", "7"))
BRIEFING_MINUTE = int(os.getenv("LOGIBOT_BRIEFING_MINUTE", "0"))

# Google paths
GOOGLE_CREDENTIALS_PATH = os.getenv("LOGIBOT_GOOGLE_CREDENTIALS", "credentials.json")
GOOGLE_TOKEN_PATH = os.getenv("LOGIBOT_GOOGLE_TOKEN", "token.json")
GOOGLE_SCOPES = [
    "https://www.googleapis.com/auth/calendar",
    "https://www.googleapis.com/auth/drive",
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.compose",
]

# ---------------------------------------------------------------------------
# RAG
# ---------------------------------------------------------------------------
RAG_CHUNK_SIZE = int(os.getenv("LOGIBOT_RAG_CHUNK_SIZE", "1200"))
RAG_CHUNK_OVERLAP = int(os.getenv("LOGIBOT_RAG_CHUNK_OVERLAP", "200"))
RAG_TOP_K = int(os.getenv("LOGIBOT_RAG_TOP_K", "5"))
RAG_EMBEDDING_MODEL = os.getenv("LOGIBOT_RAG_EMBEDDING_MODEL", "nomic-embed-text-v1_5")
RAG_ENABLED = os.getenv("LOGIBOT_RAG_ENABLED", "1") not in ("0", "false", "False", "")
