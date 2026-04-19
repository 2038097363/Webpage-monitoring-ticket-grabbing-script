from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable

import logging

from utils.timing import sleep_with_log


class IntervalScheduler:
    def __init__(self, logger: logging.Logger) -> None:
        self.logger = logger

    async def run(
        self,
        task: Callable[[], Awaitable[object]],
        interval_seconds: float,
        run_on_startup: bool,
        max_cycles: int,
        stop_event: asyncio.Event | None = None,
    ) -> None:
        cycle_count = 0
        next_run = time.monotonic()
        if not run_on_startup:
            next_run += interval_seconds

        self.logger.info(
            "Scheduled mode is active. interval_seconds=%s run_on_startup=%s max_cycles=%s",
            interval_seconds,
            run_on_startup,
            max_cycles,
        )

        while (max_cycles <= 0 or cycle_count < max_cycles) and (stop_event is None or not stop_event.is_set()):
            wait_seconds = max(0.0, next_run - time.monotonic())
            if wait_seconds > 0:
                await sleep_with_log(wait_seconds, self.logger, reason="scheduled interval wait")

            if stop_event is not None and stop_event.is_set():
                break
            await task()
            cycle_count += 1
            next_run = time.monotonic() + interval_seconds
