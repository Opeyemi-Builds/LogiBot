from fastapi import APIRouter, Depends

from core.security import require_api_key
from tools.reminder_tool import list_reminders, create_reminder, delete_reminder
from tools.briefing_tool import get_daily_briefing

router = APIRouter(dependencies=[Depends(require_api_key)])


@router.get("/reminders")
def get_reminders():
    return list_reminders()


@router.post("/reminders")
def add_reminder(body: dict):
    return create_reminder(body.get("message", ""), body.get("remind_at_iso", ""))


@router.delete("/reminders/{reminder_id}")
def remove_reminder(reminder_id: str):
    return delete_reminder(reminder_id)


@router.get("/briefing")
def daily_briefing(location: str = "Lagos"):
    return get_daily_briefing(location=location)
