from schemas.chatSchema import ChatBody
from schemas.speech import InputText
from assistant.controller import handle_chat,handle_tts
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
async def voice_chat(audio: UploadFile = File(...)):

    time_now = datetime.now().strftime("%Y-%m-%d_%H-%M-%S_%f")
    audio_bytes = await audio.read()
    filename = audio.filename or f"{time_now}.wav"
    text = transcribe_audio(audio_bytes, filename)
    chat_input = ChatBody(user_message=text)
    response = handle_chat(chat_input)
    voice_output = handle_tts(InputText(message=response.bot_reply))  

    return {
    "transcription": text,
    "bot_reply": response.bot_reply,
    "speech": voice_output
}