import logging

from fastapi import APIRouter, HTTPException, status, Depends

from assistant.controller import generate_speech
from schemas.speech import InputText
from core.security import require_api_key

logger = logging.getLogger(__name__)

router = APIRouter(dependencies=[Depends(require_api_key)])


@router.post("/tts", status_code=status.HTTP_201_CREATED)
def tts(incomingText: InputText):
    try:
        return generate_speech(incomingText.message)
    except HTTPException:
        raise
    except Exception:
        logger.exception("TTS failed")
        raise HTTPException(status_code=500, detail="Text-to-speech conversion failed.")
