# LogiBot Server

LogiBot is a FastAPI backend for a personal AI assistant powered by Groq. It exposes a chat API that connects an LLM tool-calling loop to Google Workspace (Calendar, Drive, and Gmail) alongside Groq's built-in web search and code interpreter tools.

## Features Built

* **Multi-Round Tool-Calling Loop (`assistant/llm_service.py`):** Sends conversation history and tool schemas to Groq, executes requested Python tools, feeds results back to the model, and loops until a final text reply is produced. Includes safe JSON parsing, `datetime`-safe serialization (`default=str`), and clean HTTP `429` (rate limit) / `400` (bad request) handling.
* **Google Calendar Integration:** Create, list, and delete events (`create_calendar_event`, `list_calendar_events`, `delete_calendar_event`).
* **Google Drive Integration:** Search, read, create, update, and delete files (`search_drive_files`, `read_drive_file`, `create_drive_file`, `update_drive_file`, `delete_drive_file`).
* **Gmail Integration:** Search messages, read full emails, and create drafts (`search_emails`, `read_email`, `create_email_draft`).
* **Built-in Groq Tools:** `browser_search` (live web/news search) and `code_interpreter` (math/code execution).
* **Zero-Token Tool Testing (`ind_func_test/`):** Standalone script for verifying Google API tools directly in Python without consuming Groq tokens.

## Project Structure

```text
LogiBot-Server/
├── main.py                      # FastAPI app entrypoint & router registration
├── routers/
│   └── chat.py                  # HTTP endpoints (e.g., POST /api/chat)
├── assistant/
│   ├── controller.py            # Request orchestration & message/prompt assembly
│   ├── llm_service.py           # Groq completion loop, tool execution, error handling
│   └── prompts.py               # System prompt defining assistant behavior & tool usage
├── llm/
│   └── groq/
│       └── groq_client.py       # Initializes the Groq SDK client from .env
├── tools/
│   ├── definitions.py           # MODEL constant, TOOLS schemas (13 total), and TOOL_MAP
│   ├── calendar_tool.py         # Google Calendar API functions
│   ├── drive_tool.py            # Google Drive API functions
│   └── gmail_tool.py            # Gmail API functions
├── ind_func_test/
│   └── functions.py             # Standalone test runner (adds server root to sys.path)
├── .env                         # Local secrets (gitignored)
├── .env.example                 # Template for required environment variables
├── credentials.json             # Google OAuth client secret (gitignored)
├── token.json                   # Generated Google OAuth user token (gitignored)
├── requirements.txt             # Python dependencies
└── README.md
