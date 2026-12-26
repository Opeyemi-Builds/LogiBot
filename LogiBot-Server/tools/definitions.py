from tools.calendar_tool import (
    create_calendar_event,
    delete_calendar_event,
    list_calendar_events,
)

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

TOOL_MAP = {
    "create_calendar_event": create_calendar_event,
    "list_calendar_events": list_calendar_events,
    "delete_calendar_event": delete_calendar_event,
}
