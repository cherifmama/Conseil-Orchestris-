"""Limiteur de débit en mémoire (fenêtre glissante)."""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque


class RateLimiter:
    def __init__(self, max_events: int, window_seconds: float = 3600.0) -> None:
        self.max_events = max_events
        self.window = window_seconds
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str, now: float | None = None) -> tuple[bool, int]:
        """Retourne (autorisé, secondes avant nouvel essai)."""
        t = time.monotonic() if now is None else now
        with self._lock:
            q = self._events[key]
            while q and t - q[0] >= self.window:
                q.popleft()
            if len(q) >= self.max_events:
                return False, max(1, int(self.window - (t - q[0])))
            q.append(t)
            return True, 0
