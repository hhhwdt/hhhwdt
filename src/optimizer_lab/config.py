from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class PipelineConfig:
    """Configuration knobs for optimization pipeline."""

    batch_size: int = 20
    max_workers: int = 4
    retry_times: int = 2
    retry_backoff_s: float = 0.05
    rate_limit_qps: int = 40
    cache_enabled: bool = True
    deduplicate_input: bool = True
    fallback_to_default: bool = True

    def validate(self) -> None:
        if self.batch_size <= 0:
            raise ValueError("batch_size must be > 0")
        if self.max_workers <= 0:
            raise ValueError("max_workers must be > 0")
        if self.retry_times < 0:
            raise ValueError("retry_times must be >= 0")
        if self.retry_backoff_s < 0:
            raise ValueError("retry_backoff_s must be >= 0")
        if self.rate_limit_qps <= 0:
            raise ValueError("rate_limit_qps must be > 0")
