"""In-process pub/sub used to push service-driven events to connected clients."""
import asyncio
import logging
from typing import Any

logger = logging.getLogger(__name__)

_subscribers: set[asyncio.Queue] = set()


class Subscription:
    def __init__(self):
        self.queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=50)
        _subscribers.add(self.queue)

    def __iter__(self):
        return iter(self.queue)

    async def get(self) -> dict[str, Any]:
        return await self.queue.get()

    def close(self):
        _subscribers.discard(self.queue)


def subscribe() -> Subscription:
    return Subscription()


def publish(event: dict[str, Any]) -> None:
    """Fan an event out to every connected subscriber."""
    for q in list(_subscribers):
        try:
            q.put_nowait(event)
        except asyncio.QueueFull:
            logger.warning("Event queue full; dropping event %s", event.get("type"))
        except Exception:
            logger.exception("Failed to publish event")
