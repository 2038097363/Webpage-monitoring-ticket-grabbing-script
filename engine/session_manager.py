from __future__ import annotations

import logging
from pathlib import Path

from playwright.async_api import BrowserContext


class SessionManager:
    def __init__(self, storage_state_path: Path, logger: logging.Logger) -> None:
        self.storage_state_path = storage_state_path
        self.logger = logger
        self.storage_state_path.parent.mkdir(parents=True, exist_ok=True)

    async def save(self, context: BrowserContext) -> None:
        await context.storage_state(path=self.storage_state_path.as_posix())
        self.logger.debug("Storage state persisted to %s", self.storage_state_path)
