from __future__ import annotations

import asyncio
import logging

from config.settings import AppConfig
from core.mode_manager import ModeManager
from core.monitor_service import MonitorService
from core.scheduler import IntervalScheduler
from engine.browser_client import BrowserClient
from engine.page_operator import PageOperator
from engine.session_manager import SessionManager
from utils.status import StatusCallback, StatusPublisher


class Application:
    def __init__(
        self,
        config: AppConfig,
        logger: logging.Logger,
        status_callback: StatusCallback | None = None,
        stop_event: asyncio.Event | None = None,
    ) -> None:
        self.config = config
        self.logger = logger
        self.stop_event = stop_event
        self.status_publisher = StatusPublisher(status_callback)

    async def run(self, mode_override: str | None = None, run_once: bool = False) -> None:
        session_manager = SessionManager(self.config.browser.storage_state_path, self.logger)
        self.status_publisher.publish(
            phase="application",
            state="starting",
            message="应用正在初始化",
            headless=self.config.browser.headless,
            session_ready=self.config.browser.storage_state_path.exists(),
        )

        async with BrowserClient(
            browser_config=self.config.browser,
            resilience_config=self.config.resilience,
            session_manager=session_manager,
            logger=self.logger,
            status_publisher=self.status_publisher,
        ) as browser_client:
            page_operator = PageOperator(self.config, self.logger)
            monitor_service = MonitorService(
                self.config,
                browser_client,
                page_operator,
                self.logger,
                self.status_publisher,
            )
            scheduler = IntervalScheduler(self.logger)
            manager = ModeManager(
                self.config,
                monitor_service,
                scheduler,
                self.logger,
                stop_event=self.stop_event,
            )
            await manager.run(mode_override=mode_override, run_once=run_once)

        self.status_publisher.publish(
            phase="application",
            state="stopped",
            message="应用已停止",
            headless=self.config.browser.headless,
            session_ready=self.config.browser.storage_state_path.exists(),
        )
