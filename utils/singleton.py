from __future__ import annotations

from pathlib import Path

from filelock import FileLock, Timeout


class SingleInstanceGuard:
    def __init__(self, lock_file: Path, timeout_seconds: float = 0.0) -> None:
        self.lock_file = lock_file
        self.timeout_seconds = timeout_seconds
        self.lock_file.parent.mkdir(parents=True, exist_ok=True)
        self.lock = FileLock(self.lock_file.as_posix())

    def __enter__(self) -> "SingleInstanceGuard":
        try:
            self.lock.acquire(timeout=self.timeout_seconds)
        except Timeout as exc:
            raise RuntimeError(f"Another instance is already using lock file: {self.lock_file}") from exc
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.lock.release()

