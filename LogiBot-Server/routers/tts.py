from fastapi import APIRouter,HTTPException,status
from llm.groq.groq_client import groq_client
from schemas.speech import InputText
from datetime import datetime
from pathlib import Path
from datetime import datetime

SERVER_DIR = Path(__file__).resolve().parent.parent
AUDIO_DIR = SERVER_DIR / "generated_audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

router = APIRouter()

@router.post("/tts",status_code=status.HTTP_201_CREATED)
def tts(incomingText: InputText):
    date_now = datetime.now().strftime("%Y-%m-%d_%H-%M-%S_%f")
    speech_file_path = AUDIO_DIR / f"{date_now}.wav"
    model = "canopylabs/orpheus-v1-english"
    voice = "troy"
    text = incomingText.message
    response_format = "wav"
    

    try:
        response = groq_client.audio.speech.create(
            model=model,
            input=text,
            voice=voice,
            response_format=response_format
        )
        response.write_to_file(speech_file_path)
        return {"message": "Text-to-speech conversion successful", "file_path": speech_file_path}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    