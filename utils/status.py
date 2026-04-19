from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any, Callable


@dataclass
class StatusSnapshot:
    phase: str
    state: str
    message: str
    current_url: str = ""
    session_ready: bool = False
    headless: bool = False
    last_cycle_at: str = ""
    last_action_at: str = ""
    actions_executed: bool = False
    monitor_states: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


StatusCallback = Callable[[StatusSnapshot], None]


class StatusPublisher:
    def __init__(self, callback: StatusCallback | None = None) -> None:
        self.callback = callback

    def publish(
        self,
        phase: str,
        state: str,
        message: str,
        **payload: Any,
    ) -> None:
        if self.callback is None:
            return

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        snapshot = StatusSnapshot(
            phase=phase,
            state=state,
            message=message,
            last_cycle_at=payload.pop("last_cycle_at", timestamp),
            **payload,
        )
        self.callback(snapshot)
