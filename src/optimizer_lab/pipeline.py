from __future__ import annotations

import concurrent.futures
import hashlib
import threading
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass

from .config import PipelineConfig


@dataclass(slots=True)
class PipelineMetrics:
    total_input: int = 0
    total_unique: int = 0
    total_output: int = 0
    cache_hits: int = 0
    retries: int = 0
    failures: int = 0
    duration_s: float = 0.0


class RateLimiter:
    def __init__(self, qps: int) -> None:
        self.interval = 1.0 / qps
        self._lock = threading.Lock()
        self._next_free = 0.0

    def acquire(self) -> None:
        with self._lock:
            now = time.perf_counter()
            wait_s = self._next_free - now
            if wait_s > 0:
                time.sleep(wait_s)
                now = time.perf_counter()
            self._next_free = now + self.interval


class OptimizerPipeline:
    """A reusable optimization pipeline inspired by high-throughput service patterns.

    Features:
    - deduplicate input payloads
    - cache repeated requests
    - rate limiting
    - configurable retries/backoff
    - concurrent execution
    - metrics output
    """

    def __init__(self, config: PipelineConfig) -> None:
        config.validate()
        self.config = config
        self._cache: dict[str, str] = {}
        self._cache_lock = threading.Lock()
        self._metrics_lock = threading.Lock()
        self._limiter = RateLimiter(config.rate_limit_qps)

    @staticmethod
    def _cache_key(item: str) -> str:
        return hashlib.sha1(item.encode("utf-8")).hexdigest()

    def _inc_metric(self, metrics: PipelineMetrics, attr: str) -> None:
        with self._metrics_lock:
            setattr(metrics, attr, getattr(metrics, attr) + 1)

    def _run_single(
        self,
        item: str,
        worker: Callable[[str], str],
        metrics: PipelineMetrics,
    ) -> str:
        key = self._cache_key(item)

        if self.config.cache_enabled:
            with self._cache_lock:
                cached = self._cache.get(key)
            if cached is not None:
                self._inc_metric(metrics, "cache_hits")
                return cached

        attempt = 0
        while True:
            self._limiter.acquire()
            try:
                result = worker(item)
                if self.config.cache_enabled:
                    with self._cache_lock:
                        self._cache[key] = result
                return result
            except Exception:
                if attempt >= self.config.retry_times:
                    self._inc_metric(metrics, "failures")
                    if self.config.fallback_to_default:
                        return "<FALLBACK>"
                    raise
                attempt += 1
                self._inc_metric(metrics, "retries")
                time.sleep(self.config.retry_backoff_s * attempt)

    @staticmethod
    def _chunks(data: list[str], size: int) -> Iterable[list[str]]:
        for idx in range(0, len(data), size):
            yield data[idx : idx + size]

    def process(self, data: list[str], worker: Callable[[str], str]) -> tuple[list[str], PipelineMetrics]:
        metrics = PipelineMetrics()
        started = time.perf_counter()

        metrics.total_input = len(data)
        if self.config.deduplicate_input:
            unique_data = list(dict.fromkeys(data))
        else:
            unique_data = data[:]

        metrics.total_unique = len(unique_data)
        output: list[str] = []

        with concurrent.futures.ThreadPoolExecutor(max_workers=self.config.max_workers) as pool:
            for batch in self._chunks(unique_data, self.config.batch_size):
                futures = [pool.submit(self._run_single, item, worker, metrics) for item in batch]
                output.extend(f.result() for f in futures)

        metrics.total_output = len(output)
        metrics.duration_s = time.perf_counter() - started
        return output, metrics


def demo_worker(text: str) -> str:
    """Example worker: uppercase text, and fail if text contains #FAIL."""
    if "#FAIL" in text:
        raise RuntimeError("forced failure")
    return text.upper()
