"""Tests for deterministic industrial fault injection."""

import pytest

from predictmaint.simulator.faults import (
    FaultEvent,
    FaultInjector,
    FaultKind,
)
from predictmaint.simulator.generator import SensorReading


def reading(
    sensor: str = "temperature",
    value: float = 70.0,
    timestamp_ms: int = 0,
    quantity: str | None = None,
) -> SensorReading:
    return SensorReading(
        machine_id="motor-01",
        sensor=sensor,
        timestamp_ms=timestamp_ms,
        value=value,
        unit="°C" if sensor == "temperature" else "mm/s",
        quantity=quantity,
    )


def event(
    kind: FaultKind,
    sensor: str = "temperature",
    start_ms: int = 0,
    end_ms: int = 60_000,
    **kwargs,
) -> FaultEvent:
    return FaultEvent(
        machine_id="motor-01",
        sensor=sensor,
        kind=kind,
        start_ms=start_ms,
        end_ms=end_ms,
        **kwargs,
    )


def test_spike_adds_six_standard_deviations() -> None:
    injector = FaultInjector((event(FaultKind.SPIKE),))
    result = injector.apply(reading())

    assert result is not None
    assert result.value == pytest.approx(79.0)


def test_drift_increases_temperature_at_configured_rate() -> None:
    injector = FaultInjector((event(FaultKind.DRIFT, end_ms=120_000),))
    result = injector.apply(reading(timestamp_ms=60_000))

    assert result is not None
    assert result.value == pytest.approx(70.05)


def test_stuck_sensor_holds_previous_value() -> None:
    injector = FaultInjector((event(FaultKind.STUCK, start_ms=100),))
    injector.apply(reading(value=71.0, timestamp_ms=0))

    result = injector.apply(reading(value=75.0, timestamp_ms=100))

    assert result is not None
    assert result.value == 71.0


def test_dropout_removes_reading() -> None:
    injector = FaultInjector((event(FaultKind.DROPOUT),))

    assert injector.apply(reading()) is None


def test_fault_is_inactive_outside_its_time_window() -> None:
    injector = FaultInjector(
        (event(FaultKind.SPIKE, start_ms=100, end_ms=200),)
    )

    result = injector.apply(reading(timestamp_ms=200))

    assert result is not None
    assert result.value == 70.0


def test_bearing_wear_reaches_three_times_vibration_after_40_minutes() -> None:
    injector = FaultInjector(
        (
            event(
                FaultKind.BEARING_WEAR,
                sensor="vibration",
                end_ms=2_400_001,
            ),
        )
    )
    source = reading(sensor="vibration", value=2.0, timestamp_ms=2_400_000)

    result = injector.apply(source)

    assert result is not None
    assert result.value == pytest.approx(6.0)


def test_bearing_wear_temperature_rise_is_configurable() -> None:
    injector = FaultInjector(
        (
            event(
                FaultKind.BEARING_WEAR,
                start_ms=0,
                end_ms=2_400_001,
                temperature_rise=2.0,
            ),
        )
    )

    result = injector.apply(reading(timestamp_ms=2_400_000))

    assert result is not None
    assert result.value == pytest.approx(72.0)


def test_increased_noise_is_reproducible() -> None:
    fault = event(
        FaultKind.INCREASED_NOISE,
        start_ms=0,
        end_ms=60_000,
    )
    first = FaultInjector((fault,), seed=123)
    second = FaultInjector((fault,), seed=123)

    first_values = [
        first.apply(reading(timestamp_ms=t)).value
        for t in (0, 100, 200, 300)
    ]
    second_values = [
        second.apply(reading(timestamp_ms=t)).value
        for t in (0, 100, 200, 300)
    ]

    assert first_values == second_values


@pytest.mark.parametrize(
    "kwargs",
    [
        {"start_ms": -1, "end_ms": 10},
        {"start_ms": 10, "end_ms": 10},
        {"start_ms": 20, "end_ms": 10},
        {"start_ms": 0, "end_ms": 10, "temperature_rise": -1},
    ],
)
def test_fault_event_rejects_invalid_values(kwargs: dict) -> None:
    defaults = {
        "machine_id": "motor-01",
        "sensor": "temperature",
        "kind": FaultKind.SPIKE,
        "start_ms": 0,
        "end_ms": 100,
    }
    defaults.update(kwargs)

    with pytest.raises(ValueError):
        FaultEvent(**defaults)



def test_fault_injection_preserves_reading_quantity() -> None:
    injector = FaultInjector((event(FaultKind.SPIKE),))
    source = reading(quantity="temperature")

    result = injector.apply(source)

    assert result is not None
    assert result.quantity == "temperature"
