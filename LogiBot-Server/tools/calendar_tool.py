from googleapiclient.errors import HttpError

from tools.google_auth import get_google_service

DEFAULT_TZ = "Africa/Lagos"


def get_calendar_service():
    return get_google_service("calendar", "v3")


def create_calendar_event(
    summary: str,
    start_iso: str,
    end_iso: str,
    description: str = "",
    location: str = "",
    attendees: list[str] | None = None,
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
    guests = [a for a in (attendees or []) if isinstance(a, str) and "@" in a]
    if guests:
        body["attendees"] = [{"email": a} for a in guests]

    try:
        created = service.events().insert(calendarId="primary", body=body).execute()
        return {
            "status": "created",
            "id": created.get("id"),
            "summary": created.get("summary"),
            "start": created.get("start", {}).get("dateTime", start_iso),
            "end": created.get("end", {}).get("dateTime", end_iso),
            "attendees": guests,
            "html_link": created.get("htmlLink"),
        }
    except HttpError as exc:
        return {"error": f"Calendar API error ({exc.resp.status}): {exc._get_reason()}"}


def list_calendar_events(
    start_iso: str,
    end_iso: str,
    max_results: int = 10,
) -> dict:
    service = get_calendar_service()
    safe_max = max(1, min(max_results, 50))
    try:
        res = (
            service.events()
            .list(
                calendarId="primary",
                timeMin=start_iso,
                timeMax=end_iso,
                maxResults=safe_max,
                singleEvents=True,
                orderBy="startTime",
            )
            .execute()
        )
    except HttpError as exc:
        return {"error": f"Calendar API error ({exc.resp.status}): {exc._get_reason()}"}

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
    try:
        service.events().delete(calendarId="primary", eventId=event_id).execute()
        return {"status": "deleted", "event_id": event_id}
    except HttpError as exc:
        return {"error": f"Calendar API error ({exc.resp.status}): {exc._get_reason()}"}
