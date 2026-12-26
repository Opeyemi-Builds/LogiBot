import logging
from datetime import datetime

from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from fastapi.concurrency import run_in_threadpool

from schemas.chatSchema import ChatBody
from schemas.speech import InputText
from assistant.controller import handle_chat, handle_tts
from routers.stt import transcribe_audio
from core.security import require_api_key

logger = logging.getLogger(__name__)

router = APIRouter(dependencies=[Depends(require_api_key)])


@router.post("/voice-chat")
async def voice_chat(audio: UploadFile = File(...)):
    time_now = datetime.now().strftime("%Y-%m-%d_%H-%M-%S_%f")
    audio_bytes = await audio.read()
    filename = audio.filename or f"{time_now}.wav"

    if not audio_bytes:
        raise HTTPException(status_code=400, detail="Empty audio upload.")

    try:
        text = await run_in_threadpool(transcribe_audio, audio_bytes, filename)
    except Exception:
        logger.exception("Transcription failed in voice-chat")
        raise HTTPException(status_code=500, detail="Speech transcription failed.")

    if not text or not text.strip():
        return {
            "transcription": "",
            "bot_reply": "",
            "speech": None,
            "detail": "No speech detected.",
        }

    chat_input = ChatBody(user_message=text)
    response = await run_in_threadpool(handle_chat, chat_input)
    voice_output = await run_in_threadpool(handle_tts, InputText(message=response.bot_reply))

    return {
        "transcription": text,
        "bot_reply": response.bot_reply,
        "speech": voice_output,
    }
