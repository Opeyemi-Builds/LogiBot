import io
from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaIoBaseUpload

SCOPES = [
    "https://www.googleapis.com/auth/calendar",
    "https://www.googleapis.com/auth/drive",
]


def get_drive_service(credentials_path: str = "credentials.json", token_path: str = "token.json"):
    creds = None
    token_file = Path(token_path)

    if token_file.exists():
        creds = Credentials.from_authorized_user_file(str(token_file), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(credentials_path, SCOPES)
            creds = flow.run_local_server(port=0)
        token_file.write_text(creds.to_json(), encoding="utf-8")

    return build("drive", "v3", credentials=creds)


def search_drive_files(query: str = "", page_size: int = 10) -> dict:
    """List or search non-trashed files in Google Drive by name."""
    service = get_drive_service()
    safe_size = max(1, min(page_size, 25))
    q_parts = ["trashed = false"]
    if query.strip():
        escaped = query.strip().replace("'", "\\'")
        q_parts.append(f"name contains '{escaped}'")

    try:
        results = (
            service.files()
            .list(
                pageSize=safe_size,
                q=" and ".join(q_parts),
                fields="files(id, name, mimeType, modifiedTime)",
            )
            .execute()
        )
        items = results.get("files", [])
        return {
            "count": len(items),
            "files": [
                {
                    "id": i.get("id"),
                    "name": i.get("name"),
                    "mime_type": i.get("mimeType"),
                    "modified": i.get("modifiedTime"),
                }
                for i in items
            ],
        }
    except HttpError as exc:
        return {"error": f"Drive API error ({exc.resp.status}): {exc._get_reason()}"}


def read_drive_file(file_id: str, max_chars: int = 4000) -> dict:
    """Read text content from a Google Doc or plain-text file."""
    service = get_drive_service()
    try:
        meta = service.files().get(fileId=file_id, fields="id, name, mimeType").execute()
        mime_type = meta.get("mimeType", "")

        if mime_type == "application/vnd.google-apps.document":
            raw = service.files().export(fileId=file_id, mimeType="text/plain").execute()
        elif mime_type == "application/vnd.google-apps.spreadsheet":
            raw = service.files().export(fileId=file_id, mimeType="text/csv").execute()
        else:
            raw = service.files().get_media(fileId=file_id).execute()

        text = raw.decode("utf-8", errors="replace")
        return {
            "id": meta.get("id"),
            "name": meta.get("name"),
            "content": text[:max_chars],
            "truncated": len(text) > max_chars,
        }
    except HttpError as exc:
        return {"error": f"Drive API error ({exc.resp.status}): {exc._get_reason()}"}


def create_drive_file(name: str, content: str = "", folder_id: str = "") -> dict:
    """Create a new plain-text file (or folder if content is empty and needed)."""
    service = get_drive_service()
    metadata = {"name": name, "mimeType": "text/plain"}
    if folder_id:
        metadata["parents"] = [folder_id]

    try:
        media = MediaIoBaseUpload(
            io.BytesIO(content.encode("utf-8")),
            mimetype="text/plain",
            resumable=False,
        )
        created = (
            service.files()
            .create(body=metadata, media_body=media, fields="id, name, webViewLink")
            .execute()
        )
        return {
            "status": "created",
            "id": created.get("id"),
            "name": created.get("name"),
            "link": created.get("webViewLink"),
        }
    except HttpError as exc:
        return {"error": f"Drive API error ({exc.resp.status}): {exc._get_reason()}"}


def update_drive_file(file_id: str, new_name: str = "", new_content: str | None = None) -> dict:
    """Rename a Drive file and/or overwrite its text content."""
    service = get_drive_service()
    body = {}
    if new_name:
        body["name"] = new_name

    media = None
    if new_content is not None:
        media = MediaIoBaseUpload(
            io.BytesIO(new_content.encode("utf-8")),
            mimetype="text/plain",
            resumable=False,
        )

    try:
        updated = (
            service.files()
            .update(fileId=file_id, body=body, media_body=media, fields="id, name, modifiedTime")
            .execute()
        )
        return {
            "status": "updated",
            "id": updated.get("id"),
            "name": updated.get("name"),
            "modified": updated.get("modifiedTime"),
        }
    except HttpError as exc:
        return {"error": f"Drive API error ({exc.resp.status}): {exc._get_reason()}"}


def delete_drive_file(file_id: str, permanent: bool = False) -> dict:
    """Move a file to trash (default, safer) or permanently delete it."""
    service = get_drive_service()
    try:
        if permanent:
            service.files().delete(fileId=file_id).execute()
            return {"status": "permanently_deleted", "file_id": file_id}
        service.files().update(fileId=file_id, body={"trashed": True}).execute()
        return {"status": "trashed", "file_id": file_id}
    except HttpError as exc:
        return {"error": f"Drive API error ({exc.resp.status}): {exc._get_reason()}"}
