from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class LatencyTracker:
    started_at: float = field(default_factory=time.perf_counter)
    first_event_at: Optional[float] = None

    def mark_first_event(self) -> None:
        if self.first_event_at is None:
            self.first_event_at = time.perf_counter()

    def elapsed(self) -> float:
        return time.perf_counter() - self.started_at

    def first_event_elapsed(self) -> float:
        if self.first_event_at is None:
            return 0.0
        return self.first_event_at - self.started_at
