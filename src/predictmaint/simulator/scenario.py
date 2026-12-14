"""Reference industrial simulation scenario and execution report."""

import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path

from predictmaint.simulator.fault_log import write_faults_csv
from predictmaint.simulator.faults import FaultEvent, FaultInjector, FaultKind
from predictmaint.simulator.generator import HealthySignalGenerator
from predictmaint.simulator.runner import (
    SimulationConfig,
    SimulationResult,
    SimulationRunner,
)

REFERENCE_MACHINE_IDS = (
    "motor-01",
    "motor-02",
    "motor-03",
    "motor-04",
    "pump-01",
    "pump-02",
    "fan-01",
    "compressor-01",
)


@dataclass(frozen=True, slots=True)
class ScenarioReport:
    """Simulation measurements and output artifact locations."""

    seed: int
    machine_count: int
    sensor_count_per_machine: int
    fault_event_count: int
    expected_readings_count: int
    simulation: SimulationResult
    faults_csv: str
    report_json: str


def build_reference_faults() -> tuple[FaultEvent, ...]:
    """Create a reproducible fault schedule based on the project brief."""
    return (
        FaultEvent(
            machine_id="motor-01",
            sensor="temperature",
            kind=FaultKind.SPIKE,
            start_ms=0,
            end_ms=30_000,
        ),
        FaultEvent(
            machine_id="motor-02",
            sensor="temperature",
            kind=FaultKind.DRIFT,
            start_ms=0,
            end_ms=45 * 60 * 1000,
        ),
        FaultEvent(
            machine_id="motor-03",
            sensor="vibration",
            kind=FaultKind.BEARING_WEAR,
            start_ms=0,
            end_ms=40 * 60 * 1000,
        ),
        FaultEvent(
            machine_id="motor-04",
            sensor="current",
            kind=FaultKind.STUCK,
            start_ms=0,
            end_ms=90_000,
        ),
        FaultEvent(
            machine_id="pump-01",
            sensor="pressure",
            kind=FaultKind.DROPOUT,
            start_ms=0,
            end_ms=20_000,
        ),
        FaultEvent(
            machine_id="pump-02",
            sensor="vibration",
            kind=FaultKind.INCREASED_NOISE,
            start_ms=0,
            end_ms=20 * 60 * 1000,
        ),
    )


def run_reference_scenario(
    output_dir: str | Path = "artifacts/simulation",
    *,
    duration_seconds: float = 7200.0,
    sample_interval_ms: int = 10,
    realtime: bool = False,
    seed: int = 42,
) -> ScenarioReport:
    """Run the reference scenario and write its CSV and JSON reports."""
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)

    events = build_reference_faults()
    generator = HealthySignalGenerator(seed=seed)
    injector = FaultInjector(events=events, seed=seed)

    config = SimulationConfig(
        machine_ids=REFERENCE_MACHINE_IDS,
        duration_seconds=duration_seconds,
        sample_interval_ms=sample_interval_ms,
        realtime=realtime,
    )

    runner = SimulationRunner(
        generator=generator,
        fault_injector=injector,
    )

    faults_path = write_faults_csv(
        events,
        destination / "faults.csv",
    )
    result = runner.run(config)

    sensor_count = len(generator._profiles)
    ticks = len(
        range(
            0,
            int(duration_seconds * 1000),
            sample_interval_ms,
        )
    )
    expected_count = (
        ticks * len(REFERENCE_MACHINE_IDS) * sensor_count
    )

    report_path = destination / "report.json"
    report_data = {
        "seed": seed,
        "machine_count": len(REFERENCE_MACHINE_IDS),
        "sensor_count_per_machine": sensor_count,
        "fault_event_count": len(events),
        "expected_readings_count": expected_count,
        "generated_readings_count": result.generated_readings_count,
        "delivered_readings_count": result.readings_count,
        "dropped_readings_count": result.dropped_readings_count,
        "simulated_duration_seconds": result.simulated_duration_seconds,
        "wall_duration_seconds": result.wall_duration_seconds,
        "generated_rate_per_second": result.achieved_rate_per_second,
        "delivered_rate_per_second": (
            result.readings_count / result.wall_duration_seconds
            if result.wall_duration_seconds > 0
            else 0.0
        ),
        "realtime": realtime,
        "sample_interval_ms": sample_interval_ms,
    }

    report_path.write_text(
        json.dumps(report_data, indent=2),
        encoding="utf-8",
    )

    return ScenarioReport(
        seed=seed,
        machine_count=len(REFERENCE_MACHINE_IDS),
        sensor_count_per_machine=sensor_count,
        fault_event_count=len(events),
        expected_readings_count=expected_count,
        simulation=result,
        faults_csv=str(faults_path),
        report_json=str(report_path),
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the PredictMaint reference simulation."
    )
    parser.add_argument("--duration", type=float, default=7200.0)
    parser.add_argument("--interval-ms", type=int, default=10)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--realtime", action="store_true")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("artifacts/simulation"),
    )
    args = parser.parse_args()

    report = run_reference_scenario(
        output_dir=args.output_dir,
        duration_seconds=args.duration,
        sample_interval_ms=args.interval_ms,
        realtime=args.realtime,
        seed=args.seed,
    )

    print(json.dumps(asdict(report), indent=2))


if __name__ == "__main__":
    main()
