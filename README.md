# LogiBot

**A personal AI assistant powered by FastAPI, Groq, and ESP32.**

LogiBot is a personal voice assistant designed to understand spoken requests, respond conversationally, perform tasks, and interact with physical hardware.

The project combines artificial intelligence, backend engineering, embedded systems, speech processing, and automation.

LogiBot is currently being developed software-first. The backend can be developed and tested independently before purchasing or connecting the hardware.

---

## Table of Contents

- [Project Overview](#project-overview)
- [Features](#features)
- [System Architecture](#system-architecture)
- [How LogiBot Works](#how-logibot-works)
- [Technology Stack](#technology-stack)
- [AI Architecture](#ai-architecture)
- [Tool Calling](#tool-calling)
- [Hardware Architecture](#hardware-architecture)
- [Offline Functionality](#offline-functionality)
- [Project Structure](#project-structure)
- [Installation](#installation)
- [Environment Variables](#environment-variables)
- [Running the Backend](#running-the-backend)
- [API Endpoints](#api-endpoints)
- [Speech Processing](#speech-processing)
- [Conversation Management](#conversation-management)
- [Database Design](#database-design)
- [Future Integrations](#future-integrations)
- [Development Roadmap](#development-roadmap)
- [Testing](#testing)
- [Contributing](#contributing)

---

## Project Overview

LogiBot aims to become a physical personal assistant that can interact with its user through speech, visual expressions, and connected services.

The intended device includes an ESP32, microphone, speaker, LCD display, and SD card module.

The ESP32 communicates with a Python backend that handles language processing, speech recognition, speech synthesis, conversation management, and assistant actions.

### Example interactions

**Conversation**

> User: Explain neural networks.  
> LogiBot: Neural networks are computational models that learn patterns from data.

**Reminders**

> User: Remind me to drink water in 20 minutes.  
> LogiBot: Your reminder has been created.

**Exercise tracking**

> User: I'm going for a run. Time me and encourage me every five minutes.  
> LogiBot: Your running timer has started.

**Calendar**

> User: What appointments do I have tomorrow?  
> LogiBot: You have two appointments tomorrow.

**Weather**

> User: What's the weather like today?  
> LogiBot: Let me check the latest forecast.

These examples describe the intended experience. Calendar access, scheduling, weather, and physical device integration are planned capabilities.

---

## Features

### AI conversation

- Natural language interaction.
- Configurable assistant personality.
- Conversation history.
- LLM-powered responses.
- Planned support for tool calling.

### Speech processing

- Speech-to-text using Whisper.
- Text-to-speech using Groq-supported speech models.
- Audio input through a future ESP32 microphone.
- Audio playback through a future speaker.

### Personal assistant functions

- Time and date tools.
- Reminders and alarms.
- Exercise timers.
- Scheduled encouragement.
- Calendar integration.
- Weather information.
- Persistent preferences and activity history.

### Physical device

- ESP32-based controller.
- Microphone input.
- Speaker output.
- LCD facial expressions.
- SD card for stored audio.
- Offline fallback behavior.

The project is being built incrementally. Some features are architectural goals and are not yet implemented.

---

## System Architecture

LogiBot uses a backend-powered architecture.

The ESP32 handles physical interaction. The backend handles AI inference requests, application logic, and persistent data.

```text
                  USER
                   │
                   ▼
          ┌─────────────────┐
          │  LogiBot Device │
          │                 │
          │ Microphone      │
          │ Speaker         │
          │ LCD Display     │
          │ SD Card         │
          │ ESP32           │
          └────────┬────────┘
                   │
                 Wi-Fi
                   │
                   ▼
          ┌─────────────────┐
          │ FastAPI Backend │
          └────────┬────────┘
                   │
                   ▼
          ┌─────────────────┐
          │ Assistant       │
          │ Controller      │
          └────────┬────────┘
                   │
       ┌───────────┼───────────┐
       ▼           ▼           ▼
   Groq LLM     Tools       Database
                   │
        ┌──────────┼──────────┐
        ▼          ▼          ▼
     Timers     Calendar    Weather

Speech services
    ├── STT — Audio to text
    └── TTS — Text to audio
```

### Architectural approach

The initial backend follows a modular monolith architecture.

This means the backend runs as one application while organizing responsibilities into separate Python modules.

This approach makes it easier to:

- Develop and test locally.
- Understand each component.
- Reuse code across endpoints.
- Change AI providers later.
- Add new assistant capabilities.
- Avoid unnecessary deployment complexity.

---

## How LogiBot Works

### Text interaction

When a user sends a text message, the backend prepares the conversation and requests a response from the language model.

```text
User message
    ↓
FastAPI chat endpoint
    ↓
Validate request
    ↓
Prepare conversation messages
    ↓
Groq LLM
    ↓
Extract response
    ↓
Update conversation history
    ↓
Return JSON
```

### Voice interaction

When a user speaks to the physical device, the ESP32 captures audio and sends it to the backend.

```text
User speaks
    ↓
Microphone captures audio
    ↓
ESP32 records audio
    ↓
ESP32 sends audio to FastAPI
    ↓
Speech-to-Text
    ↓
Transcribed text
    ↓
Assistant controller
    ↓
LLM + optional tools
    ↓
Response text
    ↓
Text-to-Speech
    ↓
Audio returned to ESP32
    ↓
Speaker plays response
```

The first voice prototype can return transcription and response text as JSON. Audio playback can be added afterward.

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| FastAPI | HTTP API framework |
| Pydantic | Request and response validation |
| Groq Python SDK | Access to hosted AI models |
| Python-dotenv | Load environment variables |
| Uvicorn | Run the FastAPI application |
| Whisper | Speech recognition |
| GPT-OSS | Language model |
| Orpheus | Speech synthesis |
| SQLite | Planned local database |
| SQLAlchemy | Optional database access layer |
| APScheduler | Planned scheduling support |
| ESP32 | Physical device controller |
| Arduino / ESP-IDF | Firmware development |
| I2S | Digital audio communication |
| SD card | Local media storage |
| pytest | Backend testing |

### AI models

Example model IDs used during development

| Model ID | Function |
|---|---|
| `openai/gpt-oss-20b` | Chat and language processing |
| `whisper-large-v3-turbo` | Speech transcription |
| `canopylabs/orpheus-v1-english` | English speech synthesis |

Model availability, pricing, and terms may change. Check the Groq documentation and available models before choosing production models.

---

## AI Architecture

LogiBot's initial voice pipeline uses three AI capabilities.

### 1. Speech-to-Text (STT)

STT converts recorded speech into text.

```text
Audio → Whisper → Text
```

Example

```text
Audio recording
       ↓
"Remind me to drink water"
```

The resulting text can be passed directly into the assistant's conversation logic.

### 2. Large Language Model (LLM)

The LLM processes language and generates responses.

It can:

- Interpret natural language requests.
- Generate conversational answers.
- Use conversation history.
- Request available tools.
- Interpret tool results.
- Produce a final response.

```text
Text + Conversation + Tool definitions
                  ↓
                 LLM
                  ↓
       Response or tool request
```

LogiBot uses pretrained models through Groq's API.

Training a language model from scratch is outside the initial project scope.

### 3. Text-to-Speech (TTS)

TTS converts generated text into spoken audio.

```text
Text → Orpheus → Audio
```

Example

```text
"Your timer has started."
              ↓
        Speech audio
```

The resulting audio can be returned to the ESP32 or saved for later playback.

---

## Tool Calling

Tool calling allows an LLM to request functions implemented by the backend.

The model decides which available function it wants to use. The backend validates the request and executes the function.

### Example

User request

> What time is it?

The model may request a tool

```json
{
  "name": "get_current_time",
  "arguments": {}
}
```

The backend executes a Python function.

```python
from datetime import datetime


def get_current_time() -> str:
    return datetime.now().strftime("%I:%M %p")
```

Example result

```text
03:42 PM
```

The backend sends the result to the model, which can generate a natural response.

> It's 3:42 PM.

### Tool-calling workflow

```text
User request
    ↓
LLM
    ↓
Tool request
    ↓
Backend validates arguments
    ↓
Python function executes
    ↓
Tool result
    ↓
LLM generates final answer
```

### Planned tools

| Tool | Purpose |
|---|---|
| `get_current_time` | Return the current time |
| `get_current_date` | Return the current date |
| `create_reminder` | Create a reminder |
| `list_reminders` | Retrieve reminders |
| `start_run` | Start a running timer |
| `stop_run` | Finish a running timer |
| `get_weather` | Retrieve weather data |
| `get_calendar_events` | Retrieve calendar events |

Tool calling should use explicit function definitions and validated arguments.

The application remains responsible for executing actions and reporting their actual results.

---

## Hardware Architecture

The physical device is planned around an ESP32-class microcontroller.

### Proposed components

| Component | Purpose |
|---|---|
| ESP32-S3 | Main device controller |
| I2S microphone | Capture speech |
| I2S amplifier | Drive the speaker |
| Speaker | Play assistant responses |
| LCD display | Show expressions and device states |
| SD card module | Store local audio and graphics |
| Push button | Activate recording |
| Power supply | Power the device |

The exact board, pins, and audio components will be selected during hardware development.

### ESP32 responsibilities

The ESP32 will eventually:

- Capture microphone audio.
- Send audio to the backend.
- Receive responses.
- Play generated audio.
- Display facial expressions.
- Read local audio files.
- Track device state.
- Handle connection interruptions.

The LLM runs through the backend's Groq integration.

### LCD expressions

The display can represent assistant states through facial animations.

| State | Display behavior |
|---|---|
| `idle` | Neutral expression |
| `listening` | Listening animation |
| `thinking` | Thinking animation |
| `speaking` | Mouth animation |
| `happy` | Smiling expression |
| `offline` | Offline indicator |
| `error` | Error expression |

A future backend response could include device instructions.

```json
{
  "bot_reply": "Your timer has started.",
  "emotion": "happy",
  "state": "speaking"
}
```

The firmware can map these values to locally stored animations.

---

## Offline Functionality

LogiBot is designed to support limited offline functionality using an SD card.

### SD card contents

```text
sdcard/
├── audio/
│   ├── hello.wav
│   ├── offline.wav
│   ├── alarm.wav
│   ├── error.wav
│   └── encouragement/
│       ├── keep_going.wav
│       └── well_done.wav
└── faces/
    ├── idle/
    ├── happy/
    └── listening/
```

### Example offline behavior

```text
Backend unavailable
       ↓
ESP32 detects connection failure
       ↓
LCD displays offline state
       ↓
ESP32 plays offline.wav
```

### Feature availability

| Feature | Online | Offline |
|---|---|---|
| LLM conversation | Yes | No |
| Speech recognition through Groq | Yes | No |
| Generated speech | Yes | No |
| Stored audio playback | Yes | Yes |
| LCD expressions | Yes | Yes |
| Local stopwatch | Yes | Yes |
| Local alarm | Yes | With reliable local time |
| Live weather | Yes | No |
| Calendar retrieval | Yes | Cached events only |

A real-time clock module may be added for reliable offline alarms after power interruptions.

The SD card stores local media. The backend database stores application data and conversation records.

---

## Project Structure

The proposed project organization is shown below.

```text
LogiBot/
│
├── LogiBot-Server/
│   ├── main.py
│   ├── requirements.txt
│   ├── .env
│   │
│   ├── llm/
│   │   ├── __init__.py
│   │   └── groq_client.py
│   │
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── chat.py
│   │   └── speech.py
│   │
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── chat_schema.py
│   │   └── speech_schema.py
│   │
│   ├── assistant/
│   │   ├── __init__.py
│   │   └── controller.py
│   │
│   ├── speech/
│   │   ├── __init__.py
│   │   ├── stt.py
│   │   └── tts.py
│   │
│   ├── tools/
│   │   ├── __init__.py
│   │   └── time_tool.py
│   │
│   └── tests/
│
├── LogiBot-Firmware/
│   ├── src/
│   │   └── main.cpp
│   └── Firmware.md
│
├── LogiBot-Docs/
│   ├── HARDWARE.md
│   └── ARCHITECTURE.md
│
├── .gitignore
└── README.md
```

The structure represents the intended organization. Modules can be added as their functionality is implemented.

### Module responsibilities

| Module | Responsibility |
|---|---|
| `main.py` | Create and assemble the FastAPI application |
| `routers/` | Define HTTP endpoints |
| `schemas/` | Validate request and response data |
| `llm/` | Initialize and communicate with the language model provider |
| `assistant/` | Coordinate conversation and tool execution |
| `speech/` | Convert between speech and text |
| `tools/` | Implement callable assistant functions |
| `tests/` | Test application behavior |
| `LogiBot-Firmware/` | Physical device firmware |
| `LogiBot-Docs/` | Hardware and architecture documentation |

---

## Installation

### Prerequisites

Install the following before running the backend

- Python 3.10 or newer.
- Git.
- A Groq account and API key.
- A Python-compatible editor such as VS Code.

### 1. Clone the repository

```powershell
git clone https://github.com/Opeyemi-Builds/LogiBot.git
```

### 2. Open the backend directory

```powershell
cd LogiBot/LogiBot-Server
```

### 3. Create a virtual environment

```powershell
python -m venv .venv
```

Activate it in PowerShell.

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

If the repository contains a `requirements.txt` file

```powershell
python -m pip install -r requirements.txt
```

For the initial backend prototype

```powershell
python -m pip install fastapi uvicorn groq python-dotenv pydantic
```

For multipart audio uploads, also install

```powershell
python -m pip install python-multipart
```

### 5. Configure the environment

Create a `.env` file inside `LogiBot-Server`.

```dotenv
GROQ_API_KEY=your_groq_api_key
```

Keep the actual key outside version control.

---

## Environment Variables

The backend uses environment variables for configuration.

| Variable | Purpose |
|---|---|
| `GROQ_API_KEY` | Groq API credential |

Example client initialization in `llm/groq_client.py`

```python
import os

from dotenv import load_dotenv
from groq import Groq

load_dotenv()

groq_client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)
```

The initialized client can be imported by modules that need to communicate with Groq.

```python
from llm.groq_client import groq_client
```

### Git exclusions

The repository's `.gitignore` should include local environment files and generated artifacts.

```gitignore
.env
.venv/
__pycache__/
*.pyc
```

Keep generated recordings and private conversation data out of the repository unless deliberately included as non-sensitive test assets.

A `.gitignore` entry applies to untracked files. It does not remove files from existing commits.

---

## Running the Backend

From the `LogiBot-Server` directory

```powershell
python -m uvicorn main:app --reload
```

The backend should be available at

```text
http://127.0.0.1:8000
```

### Interactive API documentation

Open

```text
http://127.0.0.1:8000/docs
```

FastAPI automatically generates interactive API documentation.

The documentation allows developers to inspect endpoints, submit requests, and view responses.

### Basic entry point

Example `main.py`

```python
from fastapi import FastAPI

from routers import chat, speech

app = FastAPI(
    title="LogiBot API",
    version="0.1.0"
)

app.include_router(chat.router, prefix="/api")
app.include_router(speech.router, prefix="/api")


@app.get("/")
def root():
    return {
        "message": "LogiBot backend is running"
    }
```

This example assumes the referenced router modules have been created.

### Local network testing

When testing with an ESP32 on the same network

```powershell
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

The ESP32 can then use the computer's local network address to reach the backend.

This command is intended for local development.

---

## API Endpoints

The following endpoints describe the initial API design.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Check whether the backend is running |
| POST | `/api/chat` | Send a text message |
| POST | `/api/transcribe` | Convert audio into text |
| POST | `/api/voice` | Process a voice request end to end |

The `/api/voice` endpoint is planned for the integrated voice pipeline.

### Chat endpoint

**POST** `/api/chat`

Example request

```json
{
  "user_message": "Hello LogiBot",
  "chat_history": []
}
```

Example response

```json
{
  "bot_reply": "Hello! How can I help you?",
  "chat_history": [
    {
      "role": "user",
      "content": "Hello LogiBot"
    },
    {
      "role": "assistant",
      "content": "Hello! How can I help you?"
    }
  ]
}
```

### Chat schemas

Defined in `schemas/chat_schema.py`

```python
from typing import Literal

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatBody(BaseModel):
    user_message: str
    chat_history: list[ChatMessage] = Field(
        default_factory=list
    )


class ChatResponse(BaseModel):
    bot_reply: str
    chat_history: list[ChatMessage]
```

`ChatMessage` represents one conversation message.

`ChatBody` defines the incoming request.

`ChatResponse` defines the outgoing response.

`Field(default_factory=list)` creates an empty history when one is not provided.

### Example chat router

```python
from fastapi import APIRouter

from llm.groq_client import groq_client
from schemas.chat_schema import (
    ChatBody,
    ChatMessage,
    ChatResponse,
)

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatBody):

    messages = [
        {
            "role": "system",
            "content": (
                "You are LogiBot, a helpful personal "
                "assistant. Keep responses clear and brief."
            )
        }
    ]

    messages.extend(
        message.model_dump()
        for message in request.chat_history
    )

    messages.append({
        "role": "user",
        "content": request.user_message
    })

    response = groq_client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=messages
    )

    bot_reply = response.choices[0].message.content or ""

    updated_history = [
        *request.chat_history,
        ChatMessage(
            role="user",
            content=request.user_message
        ),
        ChatMessage(
            role="assistant",
            content=bot_reply
        )
    ]

    return ChatResponse(
        bot_reply=bot_reply,
        chat_history=updated_history
    )
```

This is an initial text-chat implementation. As the project grows, the message preparation and Groq call should move into `assistant/controller.py` so they can also be reused by the voice endpoint.

---

## Speech Processing

Speech processing consists of two independent operations.

### Speech-to-Text

The backend receives audio and sends it to a transcription model.

Example `speech/stt.py`

```python
from llm.groq_client import groq_client


def transcribe_wav(audio_bytes: bytes) -> str:

    transcription = groq_client.audio.transcriptions.create(
        model="whisper-large-v3-turbo",
        file=(
            "recording.wav",
            audio_bytes,
            "audio/wav"
        )
    )

    return transcription.text
```

This example expects a complete WAV file containing its header and audio samples.

### Transcription response schema

`schemas/speech_schema.py`

```python
from pydantic import BaseModel


class TranscriptionResponse(BaseModel):
    text: str
```

### Transcription endpoint with WAV upload

```python
from fastapi import APIRouter, File, UploadFile

from schemas.speech_schema import TranscriptionResponse
from speech.stt import transcribe_wav

router = APIRouter()


@router.post(
    "/transcribe",
    response_model=TranscriptionResponse
)
async def transcribe(
    audio: UploadFile = File(...)
):
    audio_bytes = await audio.read()

    text = transcribe_wav(audio_bytes)

    return TranscriptionResponse(text=text)
```

This version accepts a file upload using multipart form data.

For a production implementation, move synchronous provider calls off the asynchronous event loop or use an asynchronous Groq client.

Example response

```json
{
  "text": "What time is it?"
}
```

### Raw ESP32 audio

The ESP32 can alternatively send raw PCM audio bytes.

For an initial prototype, both devices can agree on the following format.

| Property | Value |
|---|---|
| Sample rate | 16,000 Hz |
| Channels | 1 |
| Sample size | 16 bits |
| Encoding | Signed PCM, little-endian |
| Content type | `application/octet-stream` |

Raw PCM has no WAV header.

The backend can wrap these samples in a WAV container before sending them to Groq.

```python
import io
import wave


def pcm_to_wav(pcm_audio: bytes) -> bytes:

    buffer = io.BytesIO()

    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(16000)
        wav.writeframes(pcm_audio)

    return buffer.getvalue()
```

A raw audio endpoint can receive the bytes using FastAPI's `Body()`.

```python
from fastapi import Body


@router.post("/transcribe-pcm")
def transcribe_pcm(
    audio: bytes = Body(
        media_type="application/octet-stream"
    )
):
    wav_audio = pcm_to_wav(audio)

    text = transcribe_wav(wav_audio)

    return {"text": text}
```

Validate audio format assumptions and input length as the endpoint develops.

### Text-to-Speech

Example `speech/tts.py`

```python
from llm.groq_client import groq_client


def synthesize_speech(text: str) -> bytes:

    response = groq_client.audio.speech.create(
        model="canopylabs/orpheus-v1-english",
        voice="autumn",
        input=text,
        response_format="wav"
    )

    return response.read()
```

Check the installed Groq SDK's response methods and supported model voices when integrating this function.

For a standalone test, the SDK can write the speech response to a file.

```python
response = groq_client.audio.speech.create(
    model="canopylabs/orpheus-v1-english",
    voice="autumn",
    input="Hello! I am LogiBot.",
    response_format="wav"
)

response.write_to_file("hello.wav")
```

Model terms may need to be accepted in the Groq console before using a particular speech model.

### Integrated voice workflow

```text
Audio input
    ↓
Transcription
    ↓
Chat controller
    ↓
Assistant response
    ↓
Speech synthesis
    ↓
Audio output
```

Both text and voice endpoints should reuse the same assistant controller.

---

## Conversation Management

An LLM receives conversation context through a list of messages.

Example

```python
messages = [
    {
        "role": "system",
        "content": "You are LogiBot."
    },
    {
        "role": "user",
        "content": "My name is Opeyemi."
    },
    {
        "role": "assistant",
        "content": "Nice to meet you, Opeyemi!"
    },
    {
        "role": "user",
        "content": "What is my name?"
    }
]
```

### Message roles

| Role | Purpose |
|---|---|
| `system` | Instructions for assistant behavior |
| `user` | User input |
| `assistant` | Previous model responses |
| `tool` | Results from executed tools |

The backend controls which messages are sent to the model.

### Conversation history

The initial prototype can return history to the client after each request.

The client then includes that history with its next request.

Future versions can store conversations in the backend and identify them using a session ID.

Long conversations require context management because models have finite context windows and API requests may have usage limits.

Possible approaches include

- Keeping recent messages.
- Summarizing older conversation.
- Retrieving relevant stored information.
- Saving long-term preferences separately.

---

## Database Design

Persistent storage is planned for features that need to survive backend restarts.

SQLite is a suitable starting point for a local, single-user prototype.

### Proposed tables

| Table | Purpose |
|---|---|
| `conversations` | Conversation sessions |
| `messages` | Individual chat messages |
| `reminders` | Scheduled reminders |
| `activities` | Exercise sessions |
| `preferences` | User preferences |
| `device_events` | Pending device notifications |

### Example reminder

```json
{
  "id": 1,
  "message": "Drink water",
  "due_at": "2026-12-24T15:20:00Z",
  "status": "pending"
}
```

Store timestamps consistently and retain the user's timezone for interpreting requests such as “tomorrow at 7 AM.”

### Scheduling

The scheduler will handle events that must occur without a new user request.

```text
Reminder created
    ↓
Saved in database
    ↓
Scheduler checks due time
    ↓
Reminder becomes due
    ↓
Device event created
    ↓
ESP32 receives notification
```

The scheduler should account for backend restarts and devices that are temporarily offline.

---

## Future Integrations

### Calendar

Integrate a supported calendar provider to retrieve and create events.

```text
User request
    ↓
LLM tool request
    ↓
Calendar integration
    ↓
Calendar result
    ↓
Assistant response
```

### Weather

Connect a weather service to provide current conditions and forecasts.

### Exercise tracking

Support

- Start and stop timers.
- Track session duration.
- Save activity history.
- Schedule encouragement.
- Summarize completed sessions.

Timers should be implemented using application logic with reliable time measurement.

### Apple Watch and iPhone

A future Apple-platform companion application could retrieve supported health data through HealthKit with user authorization.

```text
Apple Watch
    ↓
Apple Health / HealthKit
    ↓
iPhone companion app
    ↓
LogiBot backend
```

Live workout measurements may require a dedicated watchOS workout application.

### ESP32 camera

A camera module may later support

- Image capture.
- Object descriptions.
- Visual assistant interactions.

Camera functionality is outside the initial backend milestone.

---

## Development Roadmap

### Phase 1 — Backend foundation

- [ ] Create FastAPI entry point.
- [ ] Organize backend modules.
- [ ] Initialize Groq SDK client.
- [ ] Create chat schemas.
- [ ] Implement chat endpoint.
- [ ] Test conversation history.

### Phase 2 — Tool calling

- [ ] Implement time and date functions.
- [ ] Define tool schemas.
- [ ] Handle model tool requests.
- [ ] Execute validated Python functions.
- [ ] Return tool results to the model.

### Phase 3 — Speech processing

- [ ] Test Whisper transcription.
- [ ] Implement transcription endpoint.
- [ ] Test Orpheus speech synthesis.
- [ ] Create reusable STT and TTS functions.
- [ ] Connect STT, LLM, and TTS.

### Phase 4 — Persistence and scheduling

- [ ] Add SQLite.
- [ ] Store conversation history.
- [ ] Create reminders.
- [ ] Implement scheduling.
- [ ] Add running timers.
- [ ] Handle pending device notifications.

### Phase 5 — Device simulation

- [ ] Create a Python ESP32 simulator.
- [ ] Send recorded audio to the backend.
- [ ] Receive and inspect responses.
- [ ] Define device state messages.
- [ ] Test connection failures.

### Phase 6 — Physical hardware

- [ ] Select ESP32 board.
- [ ] Connect I2S microphone.
- [ ] Connect amplifier and speaker.
- [ ] Add LCD display.
- [ ] Add SD card module.
- [ ] Implement local audio playback.
- [ ] Implement offline fallback behavior.

### Phase 7 — External integrations

- [ ] Weather API.
- [ ] Calendar provider.
- [ ] iPhone companion application.
- [ ] Apple Health integration.
- [ ] Optional camera module.

---

## Testing

### Test the backend

Start the application

```powershell
python -m uvicorn main:app --reload
```

Open

```text
http://127.0.0.1:8000/docs
```

Submit a request to `/api/chat`.

```json
{
  "user_message": "Hello LogiBot",
  "chat_history": []
}
```

### Test available models

```python
from llm.groq_client import groq_client

models = groq_client.models.list()

for model in models.data:
    print(model.id)
```

Run package-based test scripts from the server directory.

```powershell
python -m llm.test_models
```

### Test TTS

Generate a short WAV file and verify that it plays correctly.

### Test STT

Upload a recorded speech file through the transcription endpoint.

Compare the returned text with the original speech.

### Test Python functions

Individual tools should be testable without calling an LLM.

```python
from tools.time_tool import get_current_time


def test_current_time():
    result = get_current_time()

    assert isinstance(result, str)
    assert result
```

Install pytest

```powershell
python -m pip install pytest
```

Run tests

```powershell
python -m pytest
```

### Common errors

| Error | Possible cause |
|---|---|
| `ModuleNotFoundError: llm` | Running from the wrong directory or using an incorrect import |
| `ModuleNotFoundError: groq` | Groq SDK missing from the active environment |
| `model_not_found` | Requested model unavailable |
| `model_terms_required` | Model terms need acceptance by the organization administrator |
| HTTP 422 | Request data does not match the FastAPI schema |
| Connection failure | Backend unavailable or device cannot reach it |

---

## Development Principles

LogiBot follows a few core architectural principles.

### Separate responsibilities

Each module should have a clear purpose.

Routers handle HTTP requests.

Schemas describe data.

The assistant controller coordinates the workflow.

AI modules communicate with models.

Tools execute application functions.

### Reuse assistant logic

Both text and voice requests should use the same assistant controller.

```text
/api/chat ───────────────┐
                         ▼
                  Assistant controller
                         ▲
/api/voice → STT ────────┘
```

This avoids duplicating conversation and tool-calling logic.

### Keep actions deterministic

The backend should manage actual timers, reminders, and database operations.

The LLM interprets user requests and requests actions through defined tools.

### Build incrementally

Every major component should be tested independently before being connected to the complete system.

Recommended order

1. Text conversation.
2. Tool calling.
3. Speech transcription.
4. Speech synthesis.
5. Integrated voice processing.
6. Device communication.
7. Physical hardware.

---

## Documentation

Useful resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Pydantic Documentation](https://docs.pydantic.dev/)
- [Groq Documentation](https://console.groq.com/docs)
- [Groq Python SDK](https://github.com/groq/groq-python)
- [Groq Tool Calling](https://console.groq.com/docs/tool-use)
- [Groq Speech-to-Text](https://console.groq.com/docs/speech-to-text)
- [Groq Text-to-Speech](https://console.groq.com/docs/text-to-speech)
- [ESP-IDF Documentation](https://docs.espressif.com/projects/esp-idf/en/stable/)
- [Arduino ESP32 Documentation](https://docs.espressif.com/projects/arduino-esp32/en/latest/)

---

## Contributing

LogiBot is being developed as a learning and engineering project.

When contributing

1. Create a branch for the feature.
2. Keep changes focused on one responsibility.
3. Add tests where appropriate.
4. Update documentation when behavior changes.
5. Keep local credentials and personal recordings out of commits.
6. Submit changes for review.

---

## Project Status

**Current stage — Backend and AI integration**

The immediate development focus is establishing a reliable text-chat API, understanding Groq's SDK, implementing speech processing, and preparing the assistant controller for tool calling.

Physical hardware, persistent scheduling, and external integrations will be introduced in later phases.

---

## Author

**Opeyemi**

Project repository

[GitHub — LogiBot](https://github.com/Opeyemi-Builds/LogiBot)