from core.config import MODEL  # noqa: F401  (re-exported for llm_service)

from tools.calendar_tool import (
    create_calendar_event,
    delete_calendar_event,
    list_calendar_events,
)
from tools.drive_tools import (
    search_drive_files,
    read_drive_file,
    create_drive_file,
    update_drive_file,
    delete_drive_file,
)
from tools.gmail_tool import (
    create_email_draft,
    send_email,
    reply_to_email,
    read_email,
    search_emails,
)
from tools.weather_tool import get_weather
from tools.web_tool import web_search, read_webpage
from tools.media_tool import search_youtube, media_control
from tools.desktop_tool import (
    open_app,
    open_browser,
    run_command,
    take_screenshot,
    clipboard_read,
    clipboard_write,
    list_files,
    system_info,
)
from tools.reminder_tool import create_reminder, list_reminders, delete_reminder
from tools.briefing_tool import get_daily_briefing
from tools.memory_tool import remember_fact, list_memories, forget_memory


def _fn(name, description, properties, required=None):
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required or [],
            },
        },
    }


CALENDAR_TOOLS = [
    _fn(
        "create_calendar_event",
        "Create an event on the user's primary Google Calendar.",
        {
            "summary": {"type": "string", "description": "Event title."},
            "start_iso": {"type": "string", "description": "ISO 8601 start time with offset, e.g. 2026-12-27T16:00:00+01:00."},
            "end_iso": {"type": "string", "description": "ISO 8601 end time with offset, e.g. 2026-12-27T17:00:00+01:00."},
            "description": {"type": "string", "description": "Optional notes."},
            "location": {"type": "string", "description": "Optional location."},
            "attendees": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Optional list of guest email addresses to invite.",
            },
        },
        ["summary", "start_iso", "end_iso"],
    ),
    _fn(
        "list_calendar_events",
        "List events from the user's primary Google Calendar in a time window.",
        {
            "start_iso": {"type": "string", "description": "ISO 8601 range start with offset."},
            "end_iso": {"type": "string", "description": "ISO 8601 range end with offset."},
            "max_results": {"type": "integer", "description": "Maximum events to return (default 10)."},
        },
        ["start_iso", "end_iso"],
    ),
    _fn(
        "delete_calendar_event",
        "Delete a calendar event by ID. Call list_calendar_events first to get the ID.",
        {"event_id": {"type": "string", "description": "Google Calendar event ID."}},
        ["event_id"],
    ),
]

DRIVE_TOOLS = [
    _fn(
        "search_drive_files",
        "Search or list non-trashed files in Google Drive by name.",
        {
            "query": {"type": "string", "description": "Name filter; empty lists recent files."},
            "page_size": {"type": "integer", "description": "Max files to return (1-25)."},
        },
    ),
    _fn(
        "read_drive_file",
        "Read text content from a Drive file, Google Doc, or Sheet.",
        {
            "file_id": {"type": "string", "description": "Drive file ID."},
            "max_chars": {"type": "integer", "description": "Max characters to return."},
        },
        ["file_id"],
    ),
    _fn(
        "create_drive_file",
        "Create a new text file in Google Drive.",
        {
            "name": {"type": "string", "description": "File name."},
            "content": {"type": "string", "description": "Initial text content."},
            "folder_id": {"type": "string", "description": "Optional parent folder ID."},
        },
        ["name"],
    ),
    _fn(
        "update_drive_file",
        "Rename a Drive file and/or replace its text content.",
        {
            "file_id": {"type": "string", "description": "Drive file ID."},
            "new_name": {"type": "string", "description": "New file name."},
            "new_content": {"type": "string", "description": "Replacement text content."},
        },
        ["file_id"],
    ),
    _fn(
        "delete_drive_file",
        "Trash a Drive file (default) or permanently delete it.",
        {
            "file_id": {"type": "string", "description": "Drive file ID."},
            "permanent": {"type": "boolean", "description": "True to skip trash."},
        },
        ["file_id"],
    ),
]

GMAIL_TOOLS = [
    _fn(
        "search_emails",
        "Search Gmail messages using Gmail search syntax (e.g. 'is:unread', 'from:bank').",
        {
            "query": {"type": "string", "description": "Gmail search query."},
            "max_results": {"type": "integer", "description": "Max messages (1-20)."},
        },
    ),
    _fn(
        "read_email",
        "Read a Gmail message by ID.",
        {
            "message_id": {"type": "string", "description": "Gmail message ID."},
            "max_chars": {"type": "integer", "description": "Max body chars to return."},
        },
        ["message_id"],
    ),
    _fn(
        "create_email_draft",
        "Create an email draft in Gmail without sending it.",
        {
            "to": {"type": "string", "description": "Recipient email address."},
            "subject": {"type": "string", "description": "Email subject."},
            "body": {"type": "string", "description": "Plain-text email body."},
        },
        ["to", "subject", "body"],
    ),
    _fn(
        "send_email",
        "Send an email immediately. Only use when the user explicitly asks to send it.",
        {
            "to": {"type": "string", "description": "Recipient email address."},
            "subject": {"type": "string", "description": "Email subject."},
            "body": {"type": "string", "description": "Plain-text email body."},
            "cc": {"type": "string", "description": "Optional CC address."},
            "bcc": {"type": "string", "description": "Optional BCC address."},
        },
        ["to", "subject", "body"],
    ),
    _fn(
        "reply_to_email",
        "Reply to an existing Gmail message by its message ID (keeps the thread).",
        {
            "message_id": {"type": "string", "description": "Gmail message ID to reply to."},
            "body": {"type": "string", "description": "Plain-text reply body."},
            "to": {"type": "string", "description": "Optional override recipient."},
            "subject": {"type": "string", "description": "Optional override subject."},
        },
        ["message_id", "body"],
    ),
]

WEATHER_TOOLS = [
    _fn(
        "get_weather",
        "Get current weather and a short forecast for a city.",
        {
            "location": {"type": "string", "description": "City name, e.g. 'Lagos'."},
            "days": {"type": "integer", "description": "Forecast days (1-7, default 1)."},
        },
    ),
]

WEB_TOOLS = [
    _fn(
        "web_search",
        "Search the web and return titles, URLs, and snippets.",
        {
            "query": {"type": "string", "description": "Search query."},
            "max_results": {"type": "integer", "description": "Max results (1-10, default 5)."},
        },
        ["query"],
    ),
    _fn(
        "read_webpage",
        "Fetch a URL and return its readable text.",
        {
            "url": {"type": "string", "description": "Page URL."},
            "max_chars": {"type": "integer", "description": "Max chars to return."},
        },
        ["url"],
    ),
]

MEDIA_TOOLS = [
    _fn(
        "search_youtube",
        "Search YouTube for videos and return titles and URLs.",
        {
            "query": {"type": "string", "description": "Search query."},
            "max_results": {"type": "integer", "description": "Max results (1-10, default 5)."},
        },
        ["query"],
    ),
    _fn(
        "media_control",
        "Control media playback on the desktop (play/pause, next, previous, volume).",
        {
            "action": {"type": "string", "description": "play_pause | next | previous | stop | volume_up | volume_down | mute | play"},
            "query": {"type": "string", "description": "Optional YouTube search query to open in the browser."},
        },
        ["action"],
    ),
]

DESKTOP_TOOLS = [
    _fn(
        "open_app",
        "Open an application on the user's computer by name (e.g. 'notepad', 'chrome', 'code', 'spotify').",
        {"app_name": {"type": "string", "description": "Application name."}},
        ["app_name"],
    ),
    _fn(
        "open_browser",
        "Open a website or URL in the user's default browser. Use this when asked to open the browser or a site. For looking up information on the web, use browser_search instead.",
        {"url": {"type": "string", "description": "URL to open (e.g. 'youtube.com'). Omit for a blank browser window."}},
    ),
    _fn(
        "run_command",
        "Run a shell command on the user's computer and return stdout/stderr.",
        {
            "command": {"type": "string", "description": "Shell command to run."},
            "timeout": {"type": "integer", "description": "Timeout in seconds (default 60)."},
        },
        ["command"],
    ),
    _fn(
        "take_screenshot",
        "Capture a screenshot of the user's screen.",
        {},
    ),
    _fn(
        "clipboard_read",
        "Read the current clipboard text.",
        {},
    ),
    _fn(
        "clipboard_write",
        "Write text to the clipboard.",
        {"text": {"type": "string", "description": "Text to copy."}},
        ["text"],
    ),
    _fn(
        "list_files",
        "List files in a directory (default: user home folder).",
        {"directory": {"type": "string", "description": "Directory path."}},
    ),
    _fn(
        "system_info",
        "Return basic system information (OS, disk space, cwd).",
        {},
    ),
]

REMINDER_TOOLS = [
    _fn(
        "create_reminder",
        "Schedule a reminder or alarm that LogiBot will send at the given time.",
        {
            "message": {"type": "string", "description": "What to remind the user about."},
            "remind_at_iso": {"type": "string", "description": "ISO 8601 time with offset, e.g. 2026-12-27T16:00:00+01:00."},
        },
        ["message", "remind_at_iso"],
    ),
    _fn(
        "list_reminders",
        "List upcoming active reminders.",
        {},
    ),
    _fn(
        "delete_reminder",
        "Delete a reminder by ID.",
        {"reminder_id": {"type": "string", "description": "Reminder ID."}},
        ["reminder_id"],
    ),
]

BRIEFING_TOOLS = [
    _fn(
        "get_daily_briefing",
        "Get a summary of today: weather, calendar events, and important unread emails.",
        {"location": {"type": "string", "description": "City for weather (default Lagos)."}},
    ),
]

MEMORY_TOOLS = [
    _fn(
        "remember_fact",
        "Store a durable fact about the user for future conversations.",
        {
            "content": {"type": "string", "description": "The fact to remember."},
            "category": {"type": "string", "description": "Optional category like 'preference', 'work', 'personal'."},
        },
        ["content"],
    ),
    _fn(
        "list_memories",
        "List all long-term facts LogiBot remembers about the user.",
        {},
    ),
    _fn(
        "forget_memory",
        "Forget a stored memory by ID.",
        {"memory_id": {"type": "string", "description": "Memory ID."}},
        ["memory_id"],
    ),
]

RAG_TOOLS = [
    _fn(
        "search_knowledge_base",
        "Search the user's indexed documents, notes, and past conversations.",
        {
            "query": {"type": "string", "description": "What to look for."},
            "top_k": {"type": "integer", "description": "Number of results (default 5)."},
        },
        ["query"],
    ),
    _fn(
        "index_text",
        "Add a piece of text (e.g. a note) to the knowledge base for later searching.",
        {
            "content": {"type": "string", "description": "Text to index."},
            "source": {"type": "string", "description": "Optional source label."},
        },
        ["content"],
    ),
]


TOOLS = [
    {"type": "browser_search"},
    {"type": "code_interpreter"},
    *CALENDAR_TOOLS,
    *DRIVE_TOOLS,
    *GMAIL_TOOLS,
    *WEATHER_TOOLS,
    *WEB_TOOLS,
    *MEDIA_TOOLS,
    *DESKTOP_TOOLS,
    *REMINDER_TOOLS,
    *BRIEFING_TOOLS,
    *MEMORY_TOOLS,
    *RAG_TOOLS,
]


def _build_tool_map() -> dict:
    from tools.rag_tool import search_knowledge_base, index_text

    tool_map = {
        "create_calendar_event": create_calendar_event,
        "list_calendar_events": list_calendar_events,
        "delete_calendar_event": delete_calendar_event,
        "search_drive_files": search_drive_files,
        "read_drive_file": read_drive_file,
        "create_drive_file": create_drive_file,
        "update_drive_file": update_drive_file,
        "delete_drive_file": delete_drive_file,
        "search_emails": search_emails,
        "read_email": read_email,
        "create_email_draft": create_email_draft,
        "send_email": send_email,
        "reply_to_email": reply_to_email,
        "get_weather": get_weather,
        "web_search": web_search,
        "read_webpage": read_webpage,
        "search_youtube": search_youtube,
        "media_control": media_control,
        "open_app": open_app,
        "open_browser": open_browser,
        "run_command": run_command,
        "take_screenshot": take_screenshot,
        "clipboard_read": clipboard_read,
        "clipboard_write": clipboard_write,
        "list_files": list_files,
        "system_info": system_info,
        "create_reminder": create_reminder,
        "list_reminders": list_reminders,
        "delete_reminder": delete_reminder,
        "get_daily_briefing": get_daily_briefing,
        "remember_fact": remember_fact,
        "list_memories": list_memories,
        "forget_memory": forget_memory,
        "search_knowledge_base": search_knowledge_base,
        "index_text": index_text,
    }
    return tool_map


try:
    TOOL_MAP = _build_tool_map()
except Exception:  # pragma: no cover - RAG may not be present yet during early dev
    TOOL_MAP = {}
