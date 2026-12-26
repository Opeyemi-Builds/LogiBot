import os
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = [
    "https://www.googleapis.com/auth/calendar",
    "https://www.googleapis.com/auth/drive",
]
TOKEN_PATH = "token.json"
CREDENTIALS_PATH = "credentials.json"
DEFAULT_TZ = "Africa/Lagos"


def get_calendar_service():
    creds = None
    if os.path.exists(TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(CREDENTIALS_PATH):
                raise FileNotFoundError(
                    "Missing credentials.json and valid token.json for Google Calendar."
                )
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_PATH, SCOPES)
            creds = flow.run_local_server(port=0)

        with open(TOKEN_PATH, "w", encoding="utf-8") as token_file:
            token_file.write(creds.to_json())

    return build("calendar", "v3", credentials=creds)


def create_calendar_event(
    summary: str,
    start_iso: str,
    end_iso: str,
    description: str = "",
    location: str = "",
) -> dict:
    service = get_calendar_service()
    body = {
        "summary": summary,
        "start": {"dateTime": start_iso, "timeZone": DEFAULT_TZ},
        "end": {"dateTime": end_iso, "timeZone": DEFAULT_TZ},
    }
    if description:
        body["description"] = description
    if location:
        body["location"] = location

    created = service.events().insert(calendarId="primary", body=body).execute()
    return {
        "status": "created",
        "id": created.get("id"),
        "summary": created.get("summary"),
        "start": created.get("start", {}).get("dateTime", start_iso),
        "end": created.get("end", {}).get("dateTime", end_iso),
        "html_link": created.get("htmlLink"),
    }


def list_calendar_events(
    start_iso: str,
    end_iso: str,
    max_results: int = 10,
) -> dict:
    service = get_calendar_service()
    res = (
        service.events()
        .list(
            calendarId="primary",
            timeMin=start_iso,
            timeMax=end_iso,
            maxResults=max_results,
            singleEvents=True,
            orderBy="startTime",
        )
        .execute()
    )
    items = res.get("items", [])
    return {
        "count": len(items),
        "events": [
            {
                "id": item.get("id"),
                "summary": item.get("summary", "(No title)"),
                "start": item.get("start", {}).get("dateTime")
                or item.get("start", {}).get("date"),
                "end": item.get("end", {}).get("dateTime")
                or item.get("end", {}).get("date"),
                "location": item.get("location", ""),
            }
            for item in items
        ],
    }


def delete_calendar_event(event_id: str) -> dict:
    service = get_calendar_service()
    service.events().delete(calendarId="primary", eventId=event_id).execute()
    return {"status": "deleted", "event_id": event_id}


#for google drive

def get_drive_service():
    creds = None
    if os.path.exists(TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(CREDENTIALS_PATH):
                raise FileNotFoundError(
                    "Missing credentials.json and valid token.json for Google Drive."
                )
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_PATH, SCOPES)
            creds = flow.run_local_server(port=0)

        with open(TOKEN_PATH, "w", encoding="utf-8") as token_file:
            token_file.write(creds.to_json())