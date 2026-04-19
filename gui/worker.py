from __future__ import annotations

import asyncio
import logging

from PySide6.QtCore import QThread, Signal

from config.settings import load_app_config
from core.application import Application
from utils.logger import setup_logging
from utils.singleton import SingleInstanceGuard
from utils.status import StatusSnapshot


class MonitorWorker(QThread):
    status_changed = Signal(dict)
    runner_error = Signal(str)
    runner_finished = Signal()

    def __init__(self, config_path: str | None, mode_override: str | None = None, parent=None) -> None:
        super().__init__(parent)
        self.config_path = config_path
        self.mode_override = mode_override
        self.loop: asyncio.AbstractEventLoop | None = None
        self.stop_event: asyncio.Event | None = None

    def run(self) -> None:
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        self.stop_event = asyncio.Event()
        try:
            self.loop.run_until_complete(self._run_application())
        except Exception as exc:
            self.runner_error.emit(str(exc))
        finally:
            pending = [task for task in asyncio.all_tasks(self.loop) if not task.done()]
            for task in pending:
                task.cancel()
            if pending:
                self.loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
            self.loop.close()
            self.runner_finished.emit()

    def stop(self) -> None:
        if self.loop is None or self.stop_event is None:
            return
        self.loop.call_soon_threadsafe(self.stop_event.set)

    async def _run_application(self) -> None:
        config = load_app_config(self.config_path)
        setup_logging(config.logging, config.app.app_name)
        logger = logging.getLogger(config.app.app_name)

        with SingleInstanceGuard(config.app.lock_file, timeout_seconds=0.0):
            application = Application(
                config,
                logger,
                status_callback=self._emit_status,
                stop_event=self.stop_event,
            )
            await application.run(mode_override=self.mode_override, run_once=False)

    def _emit_status(self, snapshot: StatusSnapshot) -> None:
        self.status_changed.emit(snapshot.to_dict())

