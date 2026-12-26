"""In-memory store for photos and results. Nothing is written to disk, so a restart also deletes everything."""
import logging
import secrets
import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Callable, Deque, Dict, Optional, Tuple

logger = logging.getLogger(__name__)


class StoreFull(RuntimeError):
    """No room for another photo or result right now."""


@dataclass
class Blob:
    data: bytes
    name: str = ""                       # the user's file name: used for downloads, never logged
    meta: dict = field(default_factory=dict)
    created: float = 0.0


class Store:
    """Unguessable id -> Blob, with a fixed lifetime and a total size limit."""

    def __init__(self, ttl: float, max_bytes: int, clock: Callable[[], float] = time.time):
        self.ttl, self.max_bytes, self.clock = ttl, max_bytes, clock
        self._items: Dict[str, Blob] = {}
        self._bytes = 0
        self._lock = threading.Lock()

    def put(self, data: bytes, name: str = "", meta: Optional[dict] = None, created: Optional[float] = None) -> str:
        self.sweep()
        key = secrets.token_urlsafe(24)
        with self._lock:
            if self._bytes + len(data) > self.max_bytes:
                raise StoreFull("The server is holding too many photos right now. Please try again in a few minutes.")
            self._items[key] = Blob(data, name, meta or {}, self.clock() if created is None else created)
            self._bytes += len(data)
        return key

    def get(self, key: str) -> Optional[Blob]:
        with self._lock:
            blob = self._items.get(key)
            return blob if blob and self.clock() - blob.created < self.ttl else None

    def delete(self, key: str) -> bool:
        with self._lock:
            blob = self._items.pop(key, None)
            if blob:
                self._bytes -= len(blob.data)
            return blob is not None

    def sweep(self) -> int:
        now = self.clock()
        with self._lock:
            old = [k for k, b in self._items.items() if now - b.created >= self.ttl]
        removed = sum(self.delete(k) for k in old)
        if removed:
            logger.info("Expired: %d stored images deleted", removed)
        return removed

    @property
    def used_bytes(self) -> int:
        return self._bytes

    def __len__(self) -> int:
        return len(self._items)


class RateLimiter:
    """Sliding one-minute window per (client, action). Client addresses stay in memory and are never logged."""

    def __init__(self, clock: Callable[[], float] = time.monotonic, window: float = 60.0):
        self.clock, self.window = clock, window
        self._hits: Dict[Tuple[str, str], Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, client: str, action: str, limit: int) -> float:
        """0 if allowed, otherwise the seconds to wait."""
        now = self.clock()
        with self._lock:
            hits = self._hits[(client, action)]
            while hits and now - hits[0] >= self.window:
                hits.popleft()
            if len(hits) >= limit:
                return max(1.0, self.window - (now - hits[0]))
            hits.append(now)
            return 0.0

    def sweep(self) -> None:
        now = self.clock()
        with self._lock:
            for key in [k for k, h in self._hits.items() if not h or now - h[-1] >= self.window]:
                del self._hits[key]
