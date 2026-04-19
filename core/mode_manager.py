from __future__ import annotations

import asyncio
import logging

from config.settings import AppConfig
from core.monitor_service import MonitorService
from core.scheduler import IntervalScheduler
from utils.timing import interval_with_jitter, sleep_with_log


class ModeManager:
    def __init__(
        self,
        config: AppConfig,
        monitor_service: MonitorService,
        scheduler: IntervalScheduler,
        logger: logging.Logger,
        stop_event: asyncio.Event | None = None,
    ) -> None:
        self.config = config
        self.monitor_service = monitor_service
        self.scheduler = scheduler
        self.logger = logger
        self.stop_event = stop_event

    async def run(self, mode_override: str | None = None, run_once: bool = False) -> None:
        mode = (mode_override or self.config.app.mode).strip().lower()
        self.logger.info("Starting mode manager with mode=%s run_once=%s", mode, run_once)

        if run_once:
            await self.monitor_service.run_cycle()
            return

        if mode == "scheduled":
            await self.scheduler.run(
                task=self.monitor_service.run_cycle,
                interval_seconds=self.config.schedule.interval_seconds,
                run_on_startup=self.config.schedule.run_on_startup,
                max_cycles=self.config.schedule.max_cycles,
                stop_event=self.stop_event,
            )
            return

        await self._run_daemon_mode()

    async def _run_daemon_mode(self) -> None:
        self.logger.info(
            "Daemon mode is active. Poll interval=%ss jitter=%ss",
            self.config.runtime.poll_interval_seconds,
            self.config.runtime.poll_jitter_seconds,
        )
        while self.stop_event is None or not self.stop_event.is_set():
            result = await self.monitor_service.run_cycle()
            delay = interval_with_jitter(
                self.config.runtime.fast_watch_interval_seconds
                if self.monitor_service.last_trigger_actionable
                else self.config.runtime.poll_interval_seconds,
                self.config.runtime.poll_jitter_seconds,
            )
            if not result.success:
                self.logger.warning("Cycle failed. Sleeping %.2fs before next recovery attempt.", delay)
            await sleep_with_log(delay, self.logger, reason="daemon loop interval")
