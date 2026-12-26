import base64
from email.message import EmailMessage

from googleapiclient.errors import HttpError

from tools.google_auth import get_google_service


def get_gmail_service():
    return get_google_service("gmail", "v1")


def _extract_headers(payload: dict) -> dict:
    headers = {h["name"].lower(): h["value"] for h in payload.get("headers", [])}
    return {
        "from": headers.get("from", ""),
        "to": headers.get("to", ""),
        "subject": headers.get("subject", ""),
        "date": headers.get("date", ""),
        "message_id": headers.get("message-id", ""),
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
    safe_limit = max(1, min(max_results, 20))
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
            "from": hdrs["from"],
            "to": hdrs["to"],
            "subject": hdrs["subject"],
            "date": hdrs["date"],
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


def send_email(to: str, subject: str, body: str, cc: str = "", bcc: str = "") -> dict:
    """Send a plain-text email immediately."""
    if not to or "@" not in to:
        return {"error": "A valid recipient email address is required."}
    service = get_gmail_service()
    mime = EmailMessage()
    mime["To"] = to
    if cc:
        mime["Cc"] = cc
    if bcc:
        mime["Bcc"] = bcc
    mime["Subject"] = subject
    mime.set_content(body)
    encoded = base64.urlsafe_b64encode(mime.as_bytes()).decode("utf-8")
    try:
        sent = (
            service.users()
            .messages()
            .send(userId="me", body={"raw": encoded})
            .execute()
        )
        return {
            "status": "sent",
            "message_id": sent.get("id"),
            "thread_id": sent.get("threadId"),
            "to": to,
            "subject": subject,
        }
    except HttpError as exc:
        return {"error": f"Gmail API error ({exc.resp.status}): {exc._get_reason()}"}


def reply_to_email(message_id: str, body: str, to: str = "", subject: str = "") -> dict:
    """Reply to an existing message. Reads the original to get headers/thread."""
    service = get_gmail_service()
    try:
        original = (
            service.users()
            .messages()
            .get(userId="me", id=message_id, format="metadata",
                 metadataHeaders=["From", "Subject", "Message-ID"])
            .execute()
        )
    except HttpError as exc:
        return {"error": f"Gmail API error ({exc.resp.status}): {exc._get_reason()}"}

    hdrs = _extract_headers(original.get("payload", {}))
    recipient = to or hdrs.get("from", "")
    subj = subject or hdrs.get("subject", "")
    if subj and not subj.lower().startswith("re:"):
        subj = f"Re: {subj}"

    mime = EmailMessage()
    mime["To"] = recipient
    mime["Subject"] = subj
    if hdrs.get("message_id"):
        mime["In-Reply-To"] = hdrs["message_id"]
        mime["References"] = hdrs["message_id"]
    mime.set_content(body)
    encoded = base64.urlsafe_b64encode(mime.as_bytes()).decode("utf-8")

    try:
        sent = (
            service.users()
            .messages()
            .send(
                userId="me",
                body={
                    "raw": encoded,
                    "threadId": original.get("threadId"),
                },
            )
            .execute()
        )
        return {
            "status": "sent",
            "message_id": sent.get("id"),
            "thread_id": sent.get("threadId"),
            "to": recipient,
            "subject": subj,
        }
    except HttpError as exc:
        return {"error": f"Gmail API error ({exc.resp.status}): {exc._get_reason()}"}
