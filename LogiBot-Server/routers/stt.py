from fastapi import (
    APIRouter,
    HTTPException,
    status,
    File,
    UploadFile,
)

from llm.groq.groq_client import groq_client
from schemas.speech import TranscriptionResponse

router = APIRouter()


def transcribe_audio(audio_bytes: bytes, filename: str) -> str:
    transcription = groq_client.audio.transcriptions.create(
        model="whisper-large-v3-turbo",
        file=(filename, audio_bytes),
    )

    return transcription.text


@router.post(
    "/transcribe",
    status_code=status.HTTP_200_OK,
    response_model=TranscriptionResponse,
)
async def transcribe(audio: UploadFile = File(...)):
    try:
        audio_bytes = await audio.file.read()
        filename = audio.filename or "recording.wav"

        transcription_text = transcribe_audio(
            audio_bytes,
            filename,
        )

        return TranscriptionResponse(
            transcription=transcription_text
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Speech transcription failed.",
        )