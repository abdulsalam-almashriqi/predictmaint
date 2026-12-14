"""PredictMaint command-line entry point."""

import argparse
import json

from predictmaint.application.runtime import run_demo


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the PredictMaint end-to-end demonstration."
    )
    parser.add_argument("--duration", type=float, default=10.0)
    parser.add_argument("--interval-ms", type=int, default=100)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output-dir", default="artifacts/demo")
    args = parser.parse_args()

    report = run_demo(
        output_dir=args.output_dir,
        duration_seconds=args.duration,
        sample_interval_ms=args.interval_ms,
        seed=args.seed,
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
