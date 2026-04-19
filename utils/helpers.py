from __future__ import annotations

import hashlib

from engine.page_operator import ElementSnapshot


def build_state_signature(states: dict[str, ElementSnapshot]) -> str:
    joined = "|".join(
        f"{name}:{snapshot.exists}:{snapshot.visible}:{snapshot.enabled}:{snapshot.actionable}:"
        f"{snapshot.attribute_value}:{snapshot.text}"
        for name, snapshot in sorted(states.items())
    )
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()


def format_snapshot_map(states: dict[str, ElementSnapshot]) -> str:
    parts = [f"{name}[{snapshot.compact()}]" for name, snapshot in sorted(states.items())]
    return "; ".join(parts)

