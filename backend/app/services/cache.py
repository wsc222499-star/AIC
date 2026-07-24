import hashlib
import json
import time
from copy import deepcopy
from threading import Lock
from typing import Any, Optional


class TTLCache:
    def __init__(self, ttl_seconds: int = 600, max_entries: int = 500):
        self.ttl_seconds = ttl_seconds
        self.max_entries = max_entries
        self._items: dict[str, tuple[float, Any]] = {}
        self._lock = Lock()

    @staticmethod
    def key_for(payload: dict) -> str:
        serialized = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(serialized.encode("utf-8")).hexdigest()

    def get(self, key: str) -> Optional[Any]:
        now = time.monotonic()
        with self._lock:
            item = self._items.get(key)
            if not item:
                return None
            expires_at, value = item
            if expires_at <= now:
                self._items.pop(key, None)
                return None
            return deepcopy(value)

    def set(self, key: str, value: Any) -> None:
        now = time.monotonic()
        with self._lock:
            expired = [item_key for item_key, item in self._items.items() if item[0] <= now]
            for item_key in expired:
                self._items.pop(item_key, None)
            if len(self._items) >= self.max_entries:
                oldest = next(iter(self._items))
                self._items.pop(oldest, None)
            self._items[key] = (now + self.ttl_seconds, deepcopy(value))

    def clear(self) -> None:
        with self._lock:
            self._items.clear()

