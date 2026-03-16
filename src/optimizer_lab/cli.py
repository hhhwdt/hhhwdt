from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from .config import PipelineConfig
from .pipeline import OptimizerPipeline, demo_worker


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Optimizer Lab CLI")
    parser.add_argument("--input", required=True, help="Input txt/jsonl file path")
    parser.add_argument("--output", required=True, help="Output file path")

    parser.add_argument("--batch-size", type=int, default=20)
    parser.add_argument("--max-workers", type=int, default=4)
    parser.add_argument("--retry-times", type=int, default=2)
    parser.add_argument("--retry-backoff", type=float, default=0.05)
    parser.add_argument("--rate-limit-qps", type=int, default=40)
    parser.add_argument("--no-cache", action="store_true")
    parser.add_argument("--no-dedupe", action="store_true")
    parser.add_argument("--no-fallback", action="store_true")
    return parser


def read_input(path: Path) -> list[str]:
    if path.suffix == ".jsonl":
        lines = [json.loads(line)["text"] for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        return lines
    return [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    args = build_parser().parse_args()

    config = PipelineConfig(
        batch_size=args.batch_size,
        max_workers=args.max_workers,
        retry_times=args.retry_times,
        retry_backoff_s=args.retry_backoff,
        rate_limit_qps=args.rate_limit_qps,
        cache_enabled=not args.no_cache,
        deduplicate_input=not args.no_dedupe,
        fallback_to_default=not args.no_fallback,
    )

    data = read_input(Path(args.input))
    pipeline = OptimizerPipeline(config)
    output, metrics = pipeline.process(data, demo_worker)

    out = Path(args.output)
    out.write_text("\n".join(output) + "\n", encoding="utf-8")

    print(json.dumps(asdict(metrics), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
