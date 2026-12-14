"""Integration tests for simulation and fault injection."""

import csv

from predictmaint.simulator.fault_log import write_faults_csv
from predictmaint.simulator.faults import (
    FaultEvent,
    FaultInjector,
    FaultKind,
)
from predictmaint.simulator.generator import HealthySignalGenerator
from predictmaint.simulator.runner import SimulationConfig, SimulationRunner


def test_runner_applies_dropout_and_counts_dropped_readings() -> None:
    received = []

    injector = FaultInjector(
        (
            FaultEvent(
                machine_id="motor-01",
                sensor="temperature",
                kind=FaultKind.DROPOUT,
                start_ms=0,
                end_ms=100,
            ),
        )
    )

    runner = SimulationRunner(
        generator=HealthySignalGenerator(seed=42),
        on_reading=received.append,
        sensor_names=("temperature", "vibration"),
        fault_injector=injector,
    )

    result = runner.run(
        SimulationConfig(
            machine_ids=("motor-01",),
            duration_seconds=0.2,
            sample_interval_ms=100,
        )
    )

    assert result.generated_readings_count == 4
    assert result.dropped_readings_count == 1
    assert result.readings_count == 3
    assert len(received) == 3
    assert all(item.sensor != "temperature" or item.timestamp_ms == 100 for item in received)


def test_runner_delivers_modified_spike_reading() -> None:
    received = []

    injector = FaultInjector(
        (
            FaultEvent(
                machine_id="motor-01",
                sensor="temperature",
                kind=FaultKind.SPIKE,
                start_ms=0,
                end_ms=100,
            ),
        )
    )

    runner = SimulationRunner(
        generator=HealthySignalGenerator(seed=42),
        on_reading=received.append,
        sensor_names=("temperature",),
        fault_injector=injector,
    )

    runner.run(
        SimulationConfig(
            machine_ids=("motor-01",),
            duration_seconds=0.1,
            sample_interval_ms=100,
        )
    )

    assert len(received) == 1
    assert received[0].value > 70.0


def test_fault_csv_contains_expected_columns_and_events(tmp_path) -> None:
    events = (
        FaultEvent(
            machine_id="motor-01",
            sensor="temperature",
            kind=FaultKind.DRIFT,
            start_ms=1000,
            end_ms=46 * 60 * 1000,
        ),
        FaultEvent(
            machine_id="pump-01",
            sensor="vibration",
            kind=FaultKind.BEARING_WEAR,
            start_ms=2000,
            end_ms=2_402_000,
        ),
    )

    destination = tmp_path / "reports" / "faults.csv"
    result_path = write_faults_csv(events, destination)

    with result_path.open(newline="", encoding="utf-8") as csv_file:
        rows = list(csv.DictReader(csv_file))

    assert result_path.exists()
    assert len(rows) == 2
    assert rows[0] == {
        "machine": "motor-01",
        "sensor": "temperature",
        "kind": "drift",
        "start_ms": "1000",
        "end_ms": str(46 * 60 * 1000),
    }
    assert rows[1]["kind"] == "bearing_wear"
