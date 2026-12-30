"""Small in-memory sliding-window rate limiter.

Adequate for the single-process prototype API (documented limitation in
docs/design/09-security-design.md §12). State is per process and resets on restart.
"""

from __future__ import annotations

import math
import threading
import time
from collections import deque
from collections.abc import Callable


class RateLimiter:
    def __init__(self, clock: Callable[[], float] | None = None) -> None:
        self._clock = clock or time.monotonic
        self._events: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def _prune(self, events: deque[float], cutoff: float) -> None:
        while events and events[0] <= cutoff:
            events.popleft()

    def _retry_after_locked(self, events: deque[float], *, limit: int, window: int, now: float) -> int | None:
        if len(events) < limit:
            return None
        # events[0] is the oldest event still inside the window.
        return max(1, math.ceil(events[0] + window - now))

    def retry_after(self, key: str, *, limit: int, window_seconds: int) -> int | None:
        """Return ``None`` when another event is allowed, otherwise seconds to wait.

        Does not record an event (used to check failure counters before an attempt).
        """

        now = self._clock()
        cutoff = now - window_seconds
        with self._lock:
            events = self._events.get(key)
            if not events:
                return None
            self._prune(events, cutoff)
            if not events:
                self._events.pop(key, None)
                return None
            return self._retry_after_locked(events, limit=limit, window=window_seconds, now=now)

    def hit(self, key: str, *, limit: int, window_seconds: int) -> int | None:
        """Record an attempt. Return ``None`` when allowed, or ``retry_after`` seconds (>=1)."""

        now = self._clock()
        cutoff = now - window_seconds
        with self._lock:
            events = self._events.setdefault(key, deque())
            self._prune(events, cutoff)
            blocked = self._retry_after_locked(events, limit=limit, window=window_seconds, now=now)
            if blocked is not None:
                return blocked
            events.append(now)
            # Opportunistic cleanup so abandoned keys do not grow without bound.
            if len(self._events) > 10_000:
                for stale_key in [k for k, v in self._events.items() if not v or v[-1] <= cutoff]:
                    self._events.pop(stale_key, None)
            return None

    def reset(self) -> None:
        with self._lock:
            self._events.clear()


limiter = RateLimiter()
