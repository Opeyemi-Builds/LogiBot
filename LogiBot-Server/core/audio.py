"""Audio helpers: prune old TTS files, serve them over HTTP."""
from datetime import datetime
from pathlib import Path

from core.config import AUDIO_DIR, AUDIO_KEEP


def new_audio_path() -> Path:
    date_now = datetime.now().strftime("%Y-%m-%d_%H-%M-%S_%f")
    return AUDIO_DIR / f"{date_now}.wav"


def prune_audio(keep: int = AUDIO_KEEP) -> int:
    """Delete the oldest WAV files so generated_audio/ never grows unbounded."""
    try:
        files = sorted(AUDIO_DIR.glob("*.wav"), key=lambda p: p.stat().st_mtime)
        excess = len(files) - keep
        if excess <= 0:
            return 0
        for f in files[:excess]:
            try:
                f.unlink()
            except OSError:
                pass
        return excess
    except Exception:
        return 0


def audio_url(path: Path) -> str:
    return f"/api/audio/{path.name}"
