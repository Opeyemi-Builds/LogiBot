from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import chat,tts,stt

app = FastAPI()

app.include_router(chat.router, prefix="/api")
app.include_router(tts.router, prefix="/api")
app.include_router(stt.router, prefix="/api")