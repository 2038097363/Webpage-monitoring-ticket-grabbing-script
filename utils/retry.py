from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import TypeVar

from utils.timing import interval_with_jitter, sleep_with_log


ResultType = TypeVar("ResultType")


@dataclass(frozen=True)
class RetryPolicy:
    attempts: int
    base_seconds: float
    max_seconds: float


async def run_with_retry(
    operation: Callable[[], Awaitable[ResultType]],
    policy: RetryPolicy,
    exceptions: tuple[type[Exception], ...],
    logger: logging.Logger,
    operation_name: str,
) -> ResultType:
    last_error: Exception | None = None

    for attempt in range(1, policy.attempts + 1):
        try:
            return await operation()
        except exceptions as exc:
            last_error = exc
            if attempt >= policy.attempts:
                break

            delay = min(policy.max_seconds, policy.base_seconds * attempt)
            delay = interval_with_jitter(delay, delay * 0.25)
            logger.warning(
                "Operation %s failed on attempt %s/%s: %s",
                operation_name,
                attempt,
                policy.attempts,
                exc,
            )
            await sleep_with_log(delay, logger, reason=f"retry backoff for {operation_name}")
        except asyncio.CancelledError:
            raise

    if last_error is not None:
        raise last_error

    raise RuntimeError(f"Retry operation {operation_name} did not execute.")
