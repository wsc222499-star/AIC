import logging
import time
from collections import defaultdict, deque
from threading import Lock


class RateLimitExceeded(RuntimeError):
    pass


class SlidingWindowRateLimiter:
    def __init__(self, limit: int, window_seconds: int = 60, max_clients: int = 2000):
        self.limit = limit
        self.window_seconds = window_seconds
        self.max_clients = max_clients
        self._requests: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, client: str) -> None:
        now = time.monotonic()
        with self._lock:
            queue = self._requests[client]
            while queue and now - queue[0] >= self.window_seconds:
                queue.popleft()
            if len(queue) >= self.limit:
                raise RateLimitExceeded("请求过于频繁，请稍后重试")
            queue.append(now)
            if len(self._requests) > self.max_clients:
                stale = [key for key, value in self._requests.items() if not value]
                for key in stale:
                    self._requests.pop(key, None)
                while len(self._requests) > self.max_clients:
                    self._requests.pop(next(iter(self._requests)), None)


class Metrics:
    def __init__(self):
        self.started_at = time.time()
        self.request_count = 0
        self.error_count = 0
        self.total_latency_ms = 0.0
        self.by_path: dict[str, int] = defaultdict(int)
        self._lock = Lock()

    def observe(self, path: str, status_code: int, latency_ms: float) -> None:
        with self._lock:
            self.request_count += 1
            self.by_path[path] += 1
            self.total_latency_ms += latency_ms
            if status_code >= 400:
                self.error_count += 1

    def snapshot(self) -> dict:
        with self._lock:
            average = (
                round(self.total_latency_ms / self.request_count, 2)
                if self.request_count
                else 0.0
            )
            return {
                "uptime_seconds": round(time.time() - self.started_at),
                "request_count": self.request_count,
                "error_count": self.error_count,
                "average_latency_ms": average,
                "requests_by_path": dict(self.by_path),
            }


metrics = Metrics()


def configure_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

