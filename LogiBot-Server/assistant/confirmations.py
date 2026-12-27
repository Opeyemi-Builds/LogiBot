"""Human-in-the-loop confirmation for destructive tool actions.

The single-user LogiBot keeps at most one pending action per conversation:
the model proposes something irreversible (sending email, deleting a Drive
file or calendar event, inviting guests), we hold it and ask the user. On the
next turn a short yes/no decides whether it runs.
"""
from __future__ import annotations

import time

# Tools that always need an explicit yes from the user before running.
CONFIRM_TOOLS = {
    "send_email",
    "reply_to_email",
    "delete_drive_file",
    "delete_calendar_event",
}

_PENDING: dict[str, dict] = {}
_APPROVED_ONCE: dict[str, tuple[str, dict]] = {}

_AFFIRM_PREFIXES = (
    "yes", "yeah", "yep", "yup", "ya", "sure", "ok", "okay", "go ahead", "go on",
    "go for it", "do it", "confirm", "confirmed", "proceed", "please do",
    "send it", "send", "delete it", "delete", "affirmative", "absolutely",
    "correct", "that's right", "sounds good", "alright", "alright do it",
)
_NEGATE_PREFIXES = (
    "no", "nope", "nah", "cancel", "stop", "abort", "don't", "dont", "do not",
    "never mind", "nevermind", "forget it", "negative", "leave it", "not now",
    "hold on", "wait",
)


def needs_confirmation(tool_name: str, args: dict) -> bool:
    """True when this call is irreversible enough to require a yes."""
    if tool_name in CONFIRM_TOOLS:
        return True
    # Inviting other people to an event notifies them, so gate it too.
    if tool_name == "create_calendar_event" and args.get("attendees"):
        return True
    return False


def summarize(tool_name: str, args: dict) -> str:
    """Short human-readable description of what is about to happen."""
    if tool_name == "send_email":
        return f"send an email to {args.get('to', '?')} with subject '{args.get('subject', '')}'"
    if tool_name == "reply_to_email":
        return f"reply to the email (message {args.get('message_id', '?')})"
    if tool_name == "delete_drive_file":
        return f"delete the Drive file {args.get('file_id', '?')}"
    if tool_name == "delete_calendar_event":
        return f"delete the calendar event {args.get('event_id', '?')}"
    if tool_name == "create_calendar_event":
        people = ", ".join(args.get("attendees") or [])
        return f"create the event '{args.get('summary', '')}' and invite {people}"
    return f"run {tool_name}"


def set_pending(conversation_id: str, tool_name: str, args: dict) -> str:
    summary = summarize(tool_name, args)
    _PENDING[conversation_id] = {
        "tool": tool_name,
        "args": args,
        "summary": summary,
        "at": time.time(),
    }
    return summary


def get_pending(conversation_id: str) -> dict | None:
    return _PENDING.get(conversation_id)


def clear_pending(conversation_id: str) -> None:
    _PENDING.pop(conversation_id, None)


def approve_once(conversation_id: str, tool_name: str, args: dict) -> None:
    """Allow exactly this (tool, args) call through the gate one time."""
    _APPROVED_ONCE[conversation_id] = (tool_name, args)


def take_approval(conversation_id: str, tool_name: str, args: dict) -> bool:
    approved = _APPROVED_ONCE.get(conversation_id)
    if approved and approved[0] == tool_name and approved[1] == args:
        _APPROVED_ONCE.pop(conversation_id, None)
        return True
    return False


def classify_reply(text: str) -> str | None:
    """Return 'confirm', 'cancel', or None for an ordinary message."""
    t = " ".join((text or "").lower().strip(" .!?,;:\"'").split())
    if not t:
        return None
    for p in _NEGATE_PREFIXES:
        if t == p or t.startswith(p + " ") or t.startswith(p + ","):
            return "cancel"
    for p in _AFFIRM_PREFIXES:
        if t == p or t.startswith(p + " ") or t.startswith(p + ","):
            return "confirm"
    return None
