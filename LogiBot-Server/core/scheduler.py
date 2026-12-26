"""Background scheduler: fires reminders and the daily briefing."""
import asyncio
import logging
from datetime import datetime, timedelta, timezone

from core.config import REMINDER_POLL_SECONDS, BRIEFING_HOUR, BRIEFING_MINUTE
from core.events import publish

logger = logging.getLogger(__name__)

LAGOS = timezone(timedelta(hours=1))
_task: asyncio.Task | None = None
_briefing_day: str | None = None


async def _tick() -> None:
    from tools.reminder_tool import due_reminders, mark_fired

    for r in await asyncio.to_thread(due_reminders):
        payload = {"type": "reminder", "id": r["id"], "message": r["message"], "remind_at": r.get("remind_at")}
        await asyncio.to_thread(mark_fired, r["id"])
        publish(payload)
        logger.info("Fired reminder %s: %s", r["id"], r["message"])


async def _maybe_briefing() -> None:
    global _briefing_day
    now = datetime.now(LAGOS)
    today = now.strftime("%Y-%m-%d")
    if _briefing_day == today:
        return
    if now.hour == BRIEFING_HOUR and now.minute >= BRIEFING_MINUTE:
        _briefing_day = today
        try:
            from tools.briefing_tool import get_daily_briefing
            briefing = await asyncio.to_thread(get_daily_briefing)
            publish({"type": "briefing", "date": today, "briefing": briefing})
            logger.info("Published daily briefing for %s", today)
        except Exception:
            logger.exception("Daily briefing failed")


async def _loop() -> None:
    while True:
        try:
            await _tick()
            await _maybe_briefing()
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Scheduler tick failed")
        await asyncio.sleep(REMINDER_POLL_SECONDS)


def start() -> None:
    global _task
    if _task is None or _task.done():
        _task = asyncio.create_task(_loop(), name="logibot-scheduler")
        logger.info("Scheduler started")


async def stop() -> None:
    global _task
    if _task and not _task.done():
        _task.cancel()
        try:
            await _task
        except asyncio.CancelledError:
            pass
    _task = None
