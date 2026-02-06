import asyncio
import logging

import httpx

from agent.core.config import get_settings
from agent.core.state import state

logger = logging.getLogger(__name__)


async def sync_loop(stop_event: asyncio.Event) -> None:
    settings = get_settings()
    async with httpx.AsyncClient(timeout=5.0) as client:
        while not stop_event.is_set():
            try:
                await client.get(f"{settings.control_api_url}/api/v1/health")
                state.heartbeat()
            except Exception as exc:
                logger.warning("control plane heartbeat failed: %s", exc)
            try:
                await asyncio.wait_for(stop_event.wait(), timeout=settings.sync_interval_seconds)
            except TimeoutError:
                continue
