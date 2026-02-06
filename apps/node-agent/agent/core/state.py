from datetime import UTC, datetime
from typing import Any


class AgentState:
    def __init__(self) -> None:
        self.last_seen = datetime.now(UTC)
        self.last_apply_status = "idle"
        self.last_bundle_hash: str | None = None
        self.events: list[dict[str, Any]] = []
        self.usage_reports: list[dict[str, Any]] = []

    def heartbeat(self) -> None:
        self.last_seen = datetime.now(UTC)

    def apply_result(self, status: str, bundle_hash: str | None) -> None:
        self.last_apply_status = status
        self.last_bundle_hash = bundle_hash
        self.heartbeat()


state = AgentState()
