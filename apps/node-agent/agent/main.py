import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI

from agent.api.router import router
from agent.core.config import get_settings
from agent.services.certs import ensure_certificate
from agent.services.sync import sync_loop

settings = get_settings()

_sync_task: asyncio.Task | None = None
_stop_event = asyncio.Event()


@asynccontextmanager
async def lifespan(_: FastAPI):
    global _sync_task, _stop_event
    ensure_certificate()
    _stop_event = asyncio.Event()
    _sync_task = asyncio.create_task(sync_loop(_stop_event))
    yield
    _stop_event.set()
    if _sync_task:
        await _sync_task


app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
app.include_router(router)
