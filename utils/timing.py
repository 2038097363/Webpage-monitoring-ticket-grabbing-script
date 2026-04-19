from __future__ import annotations

import asyncio
import logging
import random

from config.settings import DelayRange


def interval_with_jitter(base_seconds: float, jitter_seconds: float) -> float:
    if jitter_seconds <= 0:
        return max(0.0, base_seconds)
    return max(0.0, random.uniform(base_seconds - jitter_seconds, base_seconds + jitter_seconds))


async def sleep_with_log(seconds: float, logger: logging.Logger, reason: str) -> None:
    bounded = max(0.0, seconds)
    logger.debug("Sleeping %.2fs for %s", bounded, reason)
    await asyncio.sleep(bounded)


async def natural_delay(delay_range: DelayRange, logger: logging.Logger, step_name: str) -> float:
    delay = random.uniform(delay_range.minimum, delay_range.maximum)
    await sleep_with_log(delay, logger, reason=f"natural delay before/after {step_name}")
    return delay
