#schema for the speech router
from datetime import date

from pydantic import BaseModel

class InputText(BaseModel):
    message:str

class InputSpeech(BaseModel):
    audio_bytes:bytes
    filename:str
class TranscriptionResponse(BaseModel):
    transcription:str
   