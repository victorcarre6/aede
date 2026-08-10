"""A tiny async pub/sub bus for Server-Sent Events.

spotdl's progress hooks fire from worker threads (yt-dlp / ffmpeg run in an executor),
so ``publish_threadsafe`` marshals events back onto the event loop before fan-out.
"""

from __future__ import annotations

import asyncio
from typing import Any, Dict, Optional, Set


class EventBus:
    def __init__(self) -> None:
        self._subscribers: Set[asyncio.Queue] = set()
        self._loop: Optional[asyncio.AbstractEventLoop] = None

    def bind_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    async def subscribe(self) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue(maxsize=1000)
        self._subscribers.add(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue) -> None:
        self._subscribers.discard(queue)

    def publish_nowait(self, event: Dict[str, Any]) -> None:
        """Fan out to every subscriber; drop on a slow/full queue rather than block."""
        for queue in list(self._subscribers):
            try:
                queue.put_nowait(event)
            except asyncio.QueueFull:
                pass

    def publish_threadsafe(self, event: Dict[str, Any]) -> None:
        """Publish from any thread (progress callbacks run off the loop)."""
        loop = self._loop
        if loop is None or not loop.is_running():
            self.publish_nowait(event)
        else:
            loop.call_soon_threadsafe(self.publish_nowait, event)
