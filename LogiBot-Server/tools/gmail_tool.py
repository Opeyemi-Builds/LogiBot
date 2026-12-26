SCOPES = [
    "https://www.googleapis.com/auth/calendar",
    "https://www.googleapis.com/auth/drive",
    "https://www.googleapis.com/auth/gmail.modify",  # read/search/labels + drafts; omit send unless needed
]
import base64
from email.message import EmailMessage
from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/calendar",
    "https://www.googleapis.com/auth/drive",
    "https://www.googleapis.com/auth/gmail.modify",
]


def get_gmail_service(token_path: str = "token.json"):
    token_file = Path(token_path)
    creds = Credentials.from_authorized_user_file(str(token_file), GMAIL_SCOPES)
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        token_file.write_text(creds.to_json(), encoding="utf-8")
    return build("gmail", "v1", credentials=creds)


def _extract_headers(payload: dict) -> dict:
    headers = {h["name"].lower(): h["value"] for h in payload.get("headers", [])}
    return {
        "from": headers.get("from", ""),
        "to": headers.get("to", ""),
        "subject": headers.get("subject", ""),
        "date": headers.get("date", ""),
    }


def _decode_plain_body(payload: dict) -> str:
    body = payload.get("body", {})
    if body.get("data"):
        return base64.urlsafe_b64decode(body["data"]).decode("utf-8", errors="replace")
    for part in payload.get("parts", []):
        if part.get("mimeType") == "text/plain" and part.get("body", {}).get("data"):
            return base64.urlsafe_b64decode(part["body"]["data"]).decode("utf-8", errors="replace")
        nested = _decode_plain_body(part)
        if nested:
            return nested
    return ""


def search_emails(query: str = "is:unread", max_results: int = 10) -> dict:
    """Search Gmail messages using standard Gmail query syntax."""
    service = get_gmail_service()
    safe_limit = max(5, min(max_results, 20))
    try:
        resp = (
            service.users()
            .messages()
            .list(userId="me", q=query, maxResults=safe_limit)
            .execute()
        )
        refs = resp.get("messages", [])
        messages = []
        for ref in refs:
            msg = (
                service.users()
                .messages()
                .get(
                    userId="me",
                    id=ref["id"],
                    format="metadata",
                    metadataHeaders=["From", "Subject", "Date"],
                )
                .execute()
            )
            hdrs = _extract_headers(msg.get("payload", {}))
            messages.append(
                {
                    "id": msg["id"],
                    "thread_id": msg.get("threadId"),
                    "from": hdrs["from"],
                    "subject": hdrs["subject"],
                    "date": hdrs["date"],
                    "snippet": msg.get("snippet", "")[:240],
                }
            )
        return {"count": len(messages), "messages": messages}
    except HttpError as exc:
        return {"error": f"Gmail API error ({exc.resp.status}): {exc._get_reason()}"}


def read_email(message_id: str, max_chars: int = 3000) -> dict:
    """Read headers and decoded text body of a single Gmail message."""
    service = get_gmail_service()
    try:
        msg = (
            service.users()
            .messages()
            .get(userId="me", id=message_id, format="full")
            .execute()
        )
        payload = msg.get("payload", {})
        hdrs = _extract_headers(payload)
        text = _decode_plain_body(payload) or msg.get("snippet", "")
        return {
            "id": msg["id"],
            "thread_id": msg.get("threadId"),
            **hdrs,
            "body": text[:max_chars],
            "truncated": len(text) > max_chars,
        }
    except HttpError as exc:
        return {"error": f"Gmail API error ({exc.resp.status}): {exc._get_reason()}"}


def create_email_draft(to: str, subject: str, body: str) -> dict:
    """Create a Gmail draft so you can review before sending."""
    service = get_gmail_service()
    mime = EmailMessage()
    mime["To"] = to
    mime["Subject"] = subject
    mime.set_content(body)
    encoded = base64.urlsafe_b64encode(mime.as_bytes()).decode("utf-8")
    try:
        draft = (
            service.users()
            .drafts()
            .create(userId="me", body={"message": {"raw": encoded}})
            .execute()
        )
        return {"status": "draft_created", "draft_id": draft.get("id")}
    except HttpError as exc:
        return {"error": f"Gmail API error ({exc.resp.status}): {exc._get_reason()}"}
