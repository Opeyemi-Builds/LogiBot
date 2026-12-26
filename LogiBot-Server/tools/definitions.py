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
from tools.gmail_tool import create_email_draft, read_email, search_emails


MODEL = "openai/gpt-oss-20b"

TOOLS = [
    {"type": "browser_search"},
    {"type": "code_interpreter"},
    {
        "type": "function",
        "function": {
            "name": "create_calendar_event",
            "description": "Create an event on the user's primary Google Calendar.",
            "parameters": {
                "type": "object",
                "properties": {
                    "summary": {"type": "string", "description": "Event title."},
                    "start_iso": {
                        "type": "string",
                        "description": "ISO 8601 start time with offset, e.g. 2026-12-27T16:00:00+01:00.",
                    },
                    "end_iso": {
                        "type": "string",
                        "description": "ISO 8601 end time with offset, e.g. 2026-12-27T17:00:00+01:00.",
                    },
                    "description": {"type": "string", "description": "Optional notes."},
                    "location": {"type": "string", "description": "Optional location."},
                },
                "required": ["summary", "start_iso", "end_iso"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_calendar_events",
            "description": "List events from the user's primary Google Calendar in a time window.",
            "parameters": {
                "type": "object",
                "properties": {
                    "start_iso": {
                        "type": "string",
                        "description": "ISO 8601 range start with offset, e.g. 2026-12-26T00:00:00+01:00.",
                    },
                    "end_iso": {
                        "type": "string",
                        "description": "ISO 8601 range end with offset, e.g. 2026-12-26T23:59:59+01:00.",
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "Maximum events to return (default 10).",
                    },
                },
                "required": ["start_iso", "end_iso"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_calendar_event",
            "description": "Delete a calendar event by ID. Call list_calendar_events first to get the ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "event_id": {"type": "string", "description": "Google Calendar event ID."},
                },
                "required": ["event_id"],
            },
        },
    },
]
DRIVE_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_drive_files",
            "description": "Search or list non-trashed files in Google Drive by name.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Name filter; empty lists recent files."},
                    "page_size": {"type": "integer", "description": "Max files to return (1-25)."},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_drive_file",
            "description": "Read text content from a Drive file, Google Doc, or Sheet.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_id": {"type": "string", "description": "Drive file ID."},
                    "max_chars": {"type": "integer", "description": "Max characters to return."},
                },
                "required": ["file_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_drive_file",
            "description": "Create a new text file in Google Drive.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "File name."},
                    "content": {"type": "string", "description": "Initial text content."},
                    "folder_id": {"type": "string", "description": "Optional parent folder ID."},
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_drive_file",
            "description": "Rename a Drive file and/or replace its text content.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_id": {"type": "string", "description": "Drive file ID."},
                    "new_name": {"type": "string", "description": "New file name."},
                    "new_content": {"type": "string", "description": "Replacement text content."},
                },
                "required": ["file_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_drive_file",
            "description": "Trash a Drive file (default) or permanently delete it.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_id": {"type": "string", "description": "Drive file ID."},
                    "permanent": {"type": "boolean", "description": "True to skip trash."},
                },
                "required": ["file_id"],
            },
        },
    },
]

TOOLS.extend(DRIVE_TOOLS)

TOOL_MAP = {
    "create_calendar_event": create_calendar_event,
    "list_calendar_events": list_calendar_events,
    "delete_calendar_event": delete_calendar_event,
    "search_drive_files": search_drive_files,
    "read_drive_file": read_drive_file,
    "create_drive_file": create_drive_file,
    "update_drive_file": update_drive_file,
    "delete_drive_file": delete_drive_file,
}



GMAIL_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_emails",
            "description": "Search Gmail messages using Gmail search syntax (e.g. 'is:unread', 'from:bank').",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Gmail search query."},
                    "max_results": {"type": "integer", "description": "Max messages (1-20)."},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_email",
            "description": "Read a Gmail message by ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "message_id": {"type": "string", "description": "Gmail message ID."},
                    "max_chars": {"type": "integer", "description": "Max body chars to return."},
                },
                "required": ["message_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_email_draft",
            "description": "Create an email draft in Gmail without sending it.",
            "parameters": {
                "type": "object",
                "properties": {
                    "to": {"type": "string", "description": "Recipient email address."},
                    "subject": {"type": "string", "description": "Email subject."},
                    "body": {"type": "string", "description": "Plain-text email body."},
                },
                "required": ["to", "subject", "body"],
            },
        },
    },
]

TOOLS.extend(GMAIL_TOOLS)

TOOL_MAP.update(
    {
        "search_emails": search_emails,
        "read_email": read_email,
        "create_email_draft": create_email_draft,
    }
)
