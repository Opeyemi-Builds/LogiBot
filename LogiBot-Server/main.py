import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from core.config import ALLOWED_ORIGINS
from core.audio import prune_audio
from core import scheduler
from routers import chat, tts, stt, audio, reminders, ws_voice, knowledge
from main_routers import chatting

logger = logging.getLogger("logibot")


@asynccontextmanager
async def lifespan(app: FastAPI):
    prune_audio()
    scheduler.start()
    try:
        yield
    finally:
        await scheduler.stop()


app = FastAPI(lifespan=lifespan)


app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router, prefix="/api")
app.include_router(tts.router, prefix="/api")
app.include_router(stt.router, prefix="/api")
app.include_router(chatting.router, prefix="/api")
app.include_router(audio.router, prefix="/api")
app.include_router(reminders.router, prefix="/api")
app.include_router(ws_voice.router, prefix="/api")
app.include_router(knowledge.router, prefix="/api")


@app.get("/health")
def health():
    return {"status": "ok"}
