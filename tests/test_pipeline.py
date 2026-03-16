from optimizer_lab.config import PipelineConfig
from optimizer_lab.pipeline import OptimizerPipeline


def test_pipeline_dedupe_and_cache() -> None:
    cfg = PipelineConfig(batch_size=2, max_workers=2, rate_limit_qps=1000)
    pipeline = OptimizerPipeline(cfg)

    calls = {"n": 0}

    def worker(x: str) -> str:
        calls["n"] += 1
        return x.upper()

    out1, m1 = pipeline.process(["a", "a", "b"], worker)
    assert out1 == ["A", "B"]
    assert m1.total_input == 3
    assert m1.total_unique == 2

    out2, m2 = pipeline.process(["a", "b"], worker)
    assert out2 == ["A", "B"]
    assert m2.cache_hits == 2
    assert calls["n"] == 2


def test_pipeline_retry_and_fallback() -> None:
    cfg = PipelineConfig(retry_times=1, retry_backoff_s=0.0, rate_limit_qps=1000)
    pipeline = OptimizerPipeline(cfg)

    def worker(_: str) -> str:
        raise RuntimeError("boom")

    out, metrics = pipeline.process(["x"], worker)
    assert out == ["<FALLBACK>"]
    assert metrics.retries == 1
    assert metrics.failures == 1
