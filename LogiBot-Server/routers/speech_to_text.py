from schemas.chatSchema import ChatBody
from assistant.controller import handle_chat
from fastapi import APIRouter, UploadFile, File
from llm.groq.groq_client import groq_client
from datetime import datetime



def transcribe_audio(audio_bytes: bytes, filename: str) -> str:
    transcription = groq_client.audio.transcriptions.create(
        model="whisper-large-v3-turbo",
        file=(filename, audio_bytes)
    )

    return transcription.text

router = APIRouter()

@router.post("/voice-chat")
def voice_chat(audio: UploadFile = File(...)):

    time_now = datetime.now().strftime("%Y-%m-%d_%H-%M-%S_%f")
    audio_bytes = audio.file.read()
    filename = audio.filename or f"{time_now}.wav"
    text = transcribe_audio(audio_bytes, filename)
    chat_input = ChatBody(user_message=text)
    response = handle_chat(chat_input)

    return {
        "bot_reply": response.bot_reply
    }