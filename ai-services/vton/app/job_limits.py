from __future__ import annotations

import os
from collections.abc import MutableMapping
from typing import Any

from app.providers.base import VtonJobResult

_BUSY_MESSAGE = "Try-on service is at capacity; retry later."


def max_jobs() -> int:
    try:
        return max(1, int(os.getenv("VTON_MAX_JOBS", "200")))
    except ValueError:
        return 200


def is_terminal(entry: dict[str, Any]) -> bool:
    status = entry.get("status")
    if status in ("completed", "failed"):
        return True
    if entry.get("done") is True:
        return True
    return False


def _oldest_terminal_key(jobs: MutableMapping[str, dict[str, Any]]) -> str | None:
    for key in jobs:
        if is_terminal(jobs[key]):
            return key
    return None


def prepare_job_slot(jobs: MutableMapping[str, dict[str, Any]], job_id: str) -> VtonJobResult | None:
    """Caller must hold the job store lock. Evicts oldest terminal jobs until under cap."""
    if job_id in jobs:
        return None
    cap = max_jobs()
    while len(jobs) >= cap:
        victim = _oldest_terminal_key(jobs)
        if victim is None:
            return VtonJobResult(
                job_id=job_id,
                status="failed",
                error_code="BUSY",
                error_message=_BUSY_MESSAGE,
            )
        del jobs[victim]
    return None