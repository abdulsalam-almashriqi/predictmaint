"""Tests for multi-machine simulation orchestration."""

import pytest

from predictmaint.simulator.generator import HealthySignalGenerator
from predictmaint.simulator.runner import SimulationConfig, SimulationRunner


def test_runner_generates_readings_for_all_machines_and_sensors() -> None:
    generator = HealthySignalGenerator(seed=42)
    runner = SimulationRunner(generator)

    result = runner.run(
        SimulationConfig(
            machine_ids=("motor-01", "pump-01"),
            duration_seconds=1.0,
            sample_interval_ms=100,
        )
    )

    # 10 ticks × 2 machines × 5 sensors
    assert result.readings_count == 100
    assert result.simulated_duration_seconds == 1.0
    assert result.wall_duration_seconds > 0
    assert result.achieved_rate_per_second > 0


def test_runner_delivers_readings_to_callback() -> None:
    received = []
    runner = SimulationRunner(
        HealthySignalGenerator(seed=42),
        on_reading=received.append,
    )

    result = runner.run(
        SimulationConfig(
            machine_ids=("motor-01",),
            duration_seconds=0.2,
            sample_interval_ms=100,
        )
    )

    assert result.readings_count == 10
    assert len(received) == 10
    assert {reading.machine_id for reading in received} == {"motor-01"}
    assert {reading.timestamp_ms for reading in received} == {0, 100}


def test_runner_uses_configured_sensor_names() -> None:
    received = []
    runner = SimulationRunner(
        HealthySignalGenerator(seed=42),
        on_reading=received.append,
        sensor_names=("temperature", "vibration"),
    )

    result = runner.run(
        SimulationConfig(
            machine_ids=("motor-01",),
            duration_seconds=0.1,
            sample_interval_ms=100,
        )
    )

    assert result.readings_count == 2
    assert {reading.sensor for reading in received} == {
        "temperature",
        "vibration",
    }


@pytest.mark.parametrize(
    "kwargs",
    [
        {"machine_ids": ()},
        {"machine_ids": ("motor-01", "motor-01")},
        {"machine_ids": ("motor-01",), "duration_seconds": 0},
        {"machine_ids": ("motor-01",), "duration_seconds": -1},
        {
            "machine_ids": ("motor-01",),
            "duration_seconds": 1,
            "sample_interval_ms": 0,
        },
    ],
)
def test_simulation_config_rejects_invalid_values(kwargs: dict) -> None:
    defaults = {
        "machine_ids": ("motor-01",),
        "duration_seconds": 1.0,
        "sample_interval_ms": 100,
    }
    defaults.update(kwargs)

    with pytest.raises(ValueError):
        SimulationConfig(**defaults)


def test_runner_rejects_duplicate_sensor_names() -> None:
    with pytest.raises(ValueError, match="unique"):
        SimulationRunner(
            HealthySignalGenerator(seed=42),
            sensor_names=("temperature", "temperature"),
        )
