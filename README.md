# LogiBot
### A personal AI robot by Zymic Systems

**Your workspace assistant, brought to life.**

LogiBot is a voice-controlled AI assistant designed for engineers, developers, and technical professionals. It combines conversational intelligence with real-world tools, allowing you to interact with your workspace through natural language.

Ask LogiBot to check your schedule, draft an email, search the web, or help you find a file. Its long-term goal is to become a physical, expressive robot that can move around your workspace and assist you throughout the day.

Built with Python, FastAPI, Groq, and embedded systems in mind.

---

## Meet LogiBot

Imagine sitting at your desk and saying

> “LogiBot, what's on my calendar today?”

Or

> “Draft an email to my project supervisor explaining that the report is ready.”

Or even

> “Schedule a meeting tomorrow at 2 PM and remind me 30 minutes before.”

LogiBot interprets your request, chooses an available tool, executes the required operation through the backend, and responds naturally.

The project is designed to grow from a software-based voice assistant into a connected physical robot.

---

## Features

### Conversational AI

- Natural language conversations powered by Groq-hosted LLMs.
- Configurable personality and behavior through system prompts.
- Persistent conversation history using Supabase.
- Context-aware responses across multiple interactions.
- Custom tool calling for real application operations.

### Voice interaction

- Speech-to-text using Whisper.
- Text-to-speech using Orpheus.
- An integrated voice pipeline that processes speech and generates spoken replies.
- WAV output for playback and reusable audio clips.

### Workspace tools

| Integration | Capabilities |
|---|---|
| Google Calendar | Create, retrieve and delete events |
| Gmail | Search, read and draft emails, send and reply |
| Google Drive | Access and manage files through Drive tools |
| Browser Search | Retrieve current information from the web (Groq built-in `browser_search`, with a Bing/DuckDuckGo fallback) |
| Weather | Current conditions and short forecast for any city |
| YouTube & Media | Search YouTube, play/pause/skip, volume control |
| Desktop control | Open apps, run shell commands, screenshots, clipboard, list files |
| Reminders | Create and manage time-based reminders and alarms |
| Daily briefing | Weather, calendar and unread email summary |
| Memory | Remember and recall facts across conversations |
| Knowledge base | Index documents, files and past chats for search |
| Time & Date | Provide current date and time using Python |
| Supabase | Store and retrieve conversation history |

### Physical robotics

The planned physical LogiBot includes

- ESP32-based hardware control.
- Microphone and speaker for voice interaction.
- A 2.4-inch TFT display with animated expressions.
- SD card storage for offline audio.
- A custom curved enclosure branded by Zymic Systems.
- Future motor control and autonomous movement.

---

## Architecture

LogiBot is built around a modular backend that connects AI models, application logic, databases, and external services.

```text
                   USER
                     |
              Voice or Text
                     |
             FastAPI Backend
                     |
          +----------+----------+
          |                     |
         STT                 Text Input
          |                     |
          +----------+----------+
                     |
            Assistant Controller
                     |
              LLM Service
                     |
             Groq Language Model
                     |
              Tool Execution
                     |
       +------+------+------+------+
       |      |      |      |      |
    Calendar Gmail  Drive  Search  Time
       |      |      |      |      |
       +------+------+------+------+
                     |
               Final Response
                     |
              +------+------+
              |             |
           JSON Reply       TTS
                            |
                         WAV Audio
```

Supabase stores conversation history so the assistant can retrieve previous interactions after a backend restart.

### How voice conversations work

1. LogiBot receives an audio recording.
2. Whisper transcribes the recording into text.
3. The assistant retrieves recent conversation history.
4. The LLM interprets the request.
5. If needed, LogiBot executes a registered tool.
6. The model generates a final response.
7. The conversation is saved to Supabase.
8. Orpheus converts the response into speech.

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend and application logic |
| FastAPI | REST API |
| Pydantic | Request and response validation |
| Groq | LLM and speech inference |
| Whisper | Speech recognition |
| Orpheus | Speech synthesis |
| Supabase | Persistent conversation storage |
| Google Calendar API | Scheduling |
| Gmail API | Email integration |
| Google Drive API | File integration |
| ESP32 | Planned embedded hardware controller |

---

## Project Structure

```text
LogiBot/
├── LogiBot-Server/
│ ├── main.py
│ ├── core/
│ │ ├── config.py
│ │ ├── security.py
│ │ ├── events.py
│ │ ├── scheduler.py
│ │ └── audio.py
│ ├── main_routers/
│ │ └── chatting.py
│ ├── routers/
│ │ ├── chat.py
│ │ ├── stt.py
│ │ ├── tts.py
│ │ ├── audio.py
│ │ ├── reminders.py
│ │ ├── knowledge.py
│ │ └── ws_voice.py
│ ├── assistant/
│ │ ├── controller.py
│ │ ├── llm_service.py
│ │ ├── prompt.py
│ │ ├── memory.py
│ │ └── rag.py
│ ├── llm/
│ │ └── groq/
│ │ ├── groq_client.py
│ │ ├── stt.py
│ │ └── tts.py
│ ├── llm/tests/
│ ├── tools/
│ │ ├── definitions.py
│ │ ├── google_auth.py
│ │ ├── calendar_tool.py
│ │ ├── drive_tools.py
│ │ ├── gmail_tool.py
│ │ ├── weather_tool.py
│ │ ├── web_tool.py
│ │ ├── media_tool.py
│ │ ├── desktop_tool.py
│ │ ├── reminder_tool.py
│ │ ├── briefing_tool.py
│ │ ├── memory_tool.py
│ │ └── rag_tool.py
│ ├── db/
│ │ ├── supabase.py
│ │ └── messages.py
│ ├── schemas/
│ │ ├── chatSchema.py
│ │ └── speech.py
│ ├── ind_func_test/
│ │ └── functions.py
│ ├── generated_audio/
│ ├── screenshots/
│ ├── supabase_schema.sql
│ ├── .env
│ └── requirements.txt
│
├── LogiBot-Firmware/
└── README.md
```

### What lives where?

| Directory | Responsibility |
|---|---|
| `core/` | Config, API key check, event bus, scheduler, audio helpers |
| `routers/` | HTTP endpoints (`chat`, `stt`, `tts`, `audio`, `reminders`, `knowledge`, `ws_voice`) |
| `main_routers/` | Voice-chat endpoint |
| `assistant/` | Conversation logic, LLM orchestration, memory and RAG |
| `llm/` | AI provider integration (`groq_client`, `stt`, `tts`) |
| `llm/tests/` | Unit tests |
| `tools/` | Functions the assistant can request |
| `db/` | Persistent storage |
| `schemas/` | Data validation |
| `ind_func_test/` | Independent function testing |
| `LogiBot-Firmware/` | Embedded device development |

The backend follows a modular architecture so individual capabilities can be developed and tested independently.

---

## Getting Started

### Prerequisites

- Python 3.10 or newer
- Groq account
- Supabase project
- Google Cloud project for Google Workspace integrations
- Git

### 1. Clone the repository

```bash
git clone https://github.com/Opeyemi-Builds/LogiBot.git
cd LogiBot/LogiBot-Server
```

### 2. Create a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

On macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create a local `.env` file in the server directory.

```dotenv
GROQ_API_KEY=your_groq_api_key
SUPABASE_URL=your_supabase_project_url
SUPABASE_KEY=your_supabase_key

# Optional: require X-API-Key on every /api route (and ?api_key= on the WebSocket)
LOGIBOT_API_KEY=your_secret_key
```

Google integrations also use locally configured Google API credentials.

The new features need a few Supabase tables. Run `supabase_schema.sql` in the Supabase SQL editor once (`memories`, `reminders`, `documents`, `chunks`).

Keep environment files and account credentials out of version control.

### 5. Start LogiBot

```bash
python -m uvicorn main:app --reload
```

The API will be available at

```text
http://127.0.0.1:8000
```

**Interactive API documentation**

```text
http://127.0.0.1:8000/docs
```

---

## Using the API

### Chat

**POST** `/api/chat`

```json
{
  "user_message": "What time is it?"
}
```

Example response

```json
{
  "bot_reply": "It's currently 4:32 PM."
}
```

The assistant can use its time tool to retrieve the current time.

### Speech-to-text

**POST** `/api/transcribe`

Upload an audio recording using `multipart/form-data`.

| Field | Type |
|---|---|
| `audio` | File |

Example response

```json
{
  "transcription": "Hello LogiBot, what's on my calendar today?"
}
```

### Text-to-speech

**POST** `/api/tts`

```json
{
  "message": "Hello! I'm LogiBot, your personal assistant."
}
```

The current implementation generates a WAV file on the backend and returns its file path.

### Voice conversation

**POST** `/api/voice-chat`

Upload a voice recording using the `audio` file field.

The endpoint transcribes the recording, generates an assistant response, and synthesizes speech.

```json
{
  "transcription": "What time is my next meeting?",
  "bot_reply": "Your next meeting is at 2 PM.",
  "speech": {
    "message": "Text-to-speech conversion successful",
    "file_path": "generated_audio/response.wav"
  }
}
```

Endpoint prefixes depend on the router configuration in `main.py`.

### Voice chat over WebSocket

**WS** `/api/ws/voice`

Keeps one connection open so replies come back in stages and reminders/briefing get pushed without polling.

```json
{"type": "text", "text": "What's on my calendar today?", "speak": true}
```

```json
{"type": "audio", "filename": "recording.wav", "data": "<base64 wav>"}
```

Messages come back as `status` (`transcribing` → `thinking` → `speaking`), `transcription`, then `reply`. Scheduler events arrive as `event` with `type: reminder` or `type: briefing`.

### Reminders and briefing

**GET** `/api/reminders` — list upcoming reminders.

**POST** `/api/reminders`

```json
{"message": "Call the supervisor", "remind_at_iso": "2026-12-27T16:00:00+01:00"}
```

**DELETE** `/api/reminders/{id}` — delete one.

**GET** `/api/briefing?location=Lagos` — today's weather, calendar events and unread email.

### Knowledge base (RAG)

**POST** `/api/knowledge/index-text` — `{"content": "...", "source": "note"}`

**POST** `/api/knowledge/index-file` — upload a text file

**POST** `/api/knowledge/ingest-drive?query=` — index matching Drive files

**POST** `/api/knowledge/ingest-chat-history` — index past conversations

**GET** `/api/knowledge/search?q=...&top_k=5` — search the knowledge base

**GET** `/api/knowledge/documents` — list indexed documents

The assistant also searches the knowledge base automatically before answering.

### Audio files

**GET** `/api/audio/{filename}` — serve a generated WAV (the `audio_url` returned by `/api/tts` and `/api/voice-chat`).

---

## Tool Calling

Tool calling is what allows LogiBot to interact with external applications and perform useful tasks.

For example, when you say

> “Schedule a gym session tomorrow at 5 PM.”

The language model can request a calendar tool with structured arguments.

```json
{
  "name": "create_calendar_event",
  "arguments": {
    "summary": "Gym session",
    "start_iso": "2026-12-26T17:00:00+01:00",
    "end_iso": "2026-12-26T18:00:00+01:00"
  }
}
```

The backend executes the corresponding Python function, receives the result, and passes it back to the model.

```text
User request
    |
    v
Language model
    |
    v
Tool request
    |
    v
Python function
    |
    v
Tool result
    |
    v
Final assistant response
```

### Adding a new tool

1. Implement the Python function inside `tools/`.
2. Add its description and parameters to `tools/definitions.py`.
3. Register the function in the tool map used by `llm_service.py`.
4. Test the function independently.
5. Test it through the chat endpoint.

This makes it possible to extend LogiBot without rewriting the conversation pipeline.

---

## Conversation Memory

LogiBot uses Supabase to store conversation messages.

Each message contains its role, content, conversation identifier, and creation time.

```text
User: My name is Opeyemi.
LogiBot: Nice to meet you, Opeyemi!

        [Conversation saved]

User: What is my name?
LogiBot: Your name is Opeyemi.
```

The backend retrieves recent messages and includes them in the next LLM request.

This provides persistent conversational context across backend restarts. Longer-term semantic memory and document retrieval are planned extensions.

---

## Physical LogiBot

The hardware vision is a compact desktop companion with a curved enclosure and an expressive TFT face.

| Component | Purpose |
|---|---|
| ESP32 | Device controller |
| 2.4-inch TFT | Facial expressions and device status |
| I2S microphone | Voice capture |
| Speaker and amplifier | Spoken responses |
| SD card | Local audio storage |
| Motors | Future movement capabilities |

The ESP32 will communicate with the backend over Wi-Fi.

When connectivity is unavailable, stored audio clips and local display animations can provide basic offline feedback.

---

## Roadmap

### Backend and AI

- [x] FastAPI backend
- [x] Groq LLM integration
- [x] Speech-to-text
- [x] Text-to-speech
- [x] Voice conversation pipeline
- [x] Supabase conversation history
- [x] Custom tool calling
- [x] Google Calendar integration
- [x] Browser search integration
- [x] Gmail send and reply
- [x] Weather integration
- [x] Desktop control (apps, shell, screenshots, clipboard)
- [x] YouTube search and media controls
- [x] WebSocket voice chat with live event push
- [x] Persistent reminders and alarms
- [x] Daily briefing and proactive notifications
- [x] Long-term memory
- [x] Document-based RAG
- [ ] Exercise tracking and scheduled encouragement

### Hardware

- [ ] ESP32 firmware integration
- [ ] Microphone recording
- [ ] Speaker playback
- [ ] TFT facial animations
- [ ] SD card fallback audio
- [ ] Custom enclosure
- [ ] Motor control and navigation
- [ ] Optional camera integration

### Future integrations

- [ ] Web dashboard
- [ ] Apple Health and fitness integration
- [ ] Local AI processing

---

## Development

LogiBot is being developed incrementally.

Each capability should work independently before being connected to the full assistant pipeline. This keeps debugging manageable and makes it easier to introduce new features.

### Run individual tests

Use the standalone scripts in `ind_func_test/` to test functions independently of the voice pipeline.

```bash
python ind_func_test/functions.py
```

### Test through Postman

For voice requests

1. Select `POST`.
2. Enter `http://127.0.0.1:8000/api/voice-chat`.
3. Choose **Body → form-data**.
4. Add an `audio` field and select **File**.
5. Upload a recording and send the request.

---

## About the Project

LogiBot is an ongoing AI and robotics engineering project exploring how language models can connect with speech, memory, external applications, and physical hardware.

The goal is to build a useful assistant that grows from a conversational backend into an intelligent desktop robot.

**Created by Alegbeleye Opeyemi Michael**  
Founder, Zymic Systems

---

### Zymic Systems

*Building intelligent systems that interact with the real world.*