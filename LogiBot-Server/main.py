from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import chat,tts,stt
from main_routers import chatting


app = FastAPI()


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router, prefix="/api")
app.include_router(tts.router, prefix="/api")
app.include_router(stt.router, prefix="/api")
app.include_router(chatting.router, prefix="/api")