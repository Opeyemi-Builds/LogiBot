from fastapi import (
    APIRouter,
    HTTPException,
    status,
    File,
    UploadFile,
    Depends,
)
import logging

from llm.groq.groq_client import groq_client
from schemas.speech import TranscriptionResponse
from core.config import STT_MODEL
from core.security import require_api_key

logger = logging.getLogger(__name__)

router = APIRouter(dependencies=[Depends(require_api_key)])


def transcribe_audio(audio_bytes: bytes, filename: str, model: str | None = None) -> str:
    # No prompt: Whisper echoes the prompt text back on silence/noise, which
    # was the main source of hallucinated transcripts. language + temperature=0
    # keep it from free-associating on ambiguous audio.
    transcription = groq_client.audio.transcriptions.create(
        model=model or STT_MODEL,
        file=(filename, audio_bytes),
        language="en",
        temperature=0.0,
    )
    return (transcription.text or "").strip()


@router.post(
    "/transcribe",
    status_code=status.HTTP_200_OK,
    response_model=TranscriptionResponse,
)
async def transcribe(audio: UploadFile = File(...)):
    try:
        audio_bytes = await audio.read()
        filename = audio.filename or "recording.wav"
        transcription_text = transcribe_audio(audio_bytes, filename)
        return TranscriptionResponse(transcription=transcription_text)
    except Exception:
        logger.exception("Transcription failed")
        raise HTTPException(
            status_code=500,
            detail="Speech transcription failed.",
        )
