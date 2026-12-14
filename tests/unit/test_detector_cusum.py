import pytest

from predictmaint.detector.cusum import CUSUMConfig, CUSUMDetector
from predictmaint.simulator.generator import SensorReading


def reading(value: float, timestamp: int, sensor: str = "temperature") -> SensorReading:
    return SensorReading(
        machine_id="motor-01",
        sensor=sensor,
        timestamp_ms=timestamp,
        value=value,
        unit="°C",
        quantity="temperature",
    )


def feed(
    detector: CUSUMDetector,
    values: list[float],
    start: int = 0,
    sensor: str = "temperature",
) -> list:
    return [
        detector.process(reading(value, start + index, sensor=sensor))
        for index, value in enumerate(values)
    ]


def test_config_rejects_invalid_sizes() -> None:
    with pytest.raises(ValueError):
        CUSUMConfig(baseline_size=1)

    with pytest.raises(ValueError):
        CUSUMConfig(block_size=1)


def test_config_rejects_invalid_threshold() -> None:
    with pytest.raises(ValueError):
        CUSUMConfig(threshold=0)

    with pytest.raises(ValueError):
        CUSUMConfig(kappa=float("inf"))


def test_detector_calibrates_before_evaluating_blocks() -> None:
    detector = CUSUMDetector(
        CUSUMConfig(baseline_size=4, block_size=4)
    )

    results = feed(detector, [9.0, 10.0, 11.0, 10.0])

    assert all(not result.evaluated for result in results)
    assert results[-1].baseline_ready

    partial = feed(detector, [10.0, 10.0, 10.0])
    assert all(not result.evaluated for result in partial)
    assert partial[-1].block_samples == 3


def test_detector_evaluates_only_complete_blocks() -> None:
    detector = CUSUMDetector(
        CUSUMConfig(baseline_size=4, block_size=4)
    )
    feed(detector, [9.0, 10.0, 11.0, 10.0])

    results = feed(detector, [10.0, 10.0, 10.0, 10.0], start=4)

    assert not any(result.evaluated for result in results[:-1])
    assert results[-1].evaluated
    assert results[-1].block_mean == pytest.approx(10.0)


def test_detector_accumulates_persistent_positive_shift() -> None:
    detector = CUSUMDetector(
        CUSUMConfig(
            baseline_size=4,
            block_size=4,
            kappa=0.5,
            threshold=5.0,
        )
    )
    feed(detector, [9.0, 10.0, 11.0, 10.0])

    first = feed(detector, [11.0] * 4, start=4)[-1]
    second = feed(detector, [11.0] * 4, start=8)[-1]
    third = feed(detector, [11.0] * 4, start=12)[-1]

    assert first.evaluated and not first.is_anomaly
    assert second.evaluated and not second.is_anomaly
    assert third.is_anomaly
    assert third.positive_sum >= 5.0


def test_detector_detects_negative_shift() -> None:
    detector = CUSUMDetector(
        CUSUMConfig(baseline_size=4, block_size=4)
    )
    feed(detector, [9.0, 10.0, 11.0, 10.0])

    result = feed(detector, [8.0] * 4, start=4)[-1]

    assert result.evaluated
    assert result.is_anomaly
    assert result.negative_sum >= 5.0


def test_constant_baseline_detects_a_shift() -> None:
    detector = CUSUMDetector(
        CUSUMConfig(baseline_size=4, block_size=4)
    )
    feed(detector, [10.0] * 4)

    result = feed(detector, [12.0] * 4, start=4)[-1]

    assert result.is_anomaly


def test_measurement_points_have_independent_states() -> None:
    detector = CUSUMDetector(
        CUSUMConfig(baseline_size=4, block_size=4)
    )

    feed(detector, [10.0] * 4)
    vibration = feed(
        detector,
        [2.0, 2.1, 1.9, 2.0],
        sensor="vibration",
    )

    assert vibration[-1].baseline_ready
    assert not vibration[-1].evaluated


def test_reset_clears_one_measurement_point() -> None:
    detector = CUSUMDetector(
        CUSUMConfig(baseline_size=4, block_size=4)
    )
    feed(detector, [10.0] * 4)

    detector.reset("motor-01", "temperature")

    result = detector.process(reading(10.0, 4))
    assert not result.baseline_ready


def test_reset_all_clears_every_measurement_point() -> None:
    detector = CUSUMDetector(
        CUSUMConfig(baseline_size=4, block_size=4)
    )
    feed(detector, [10.0] * 4)
    feed(detector, [2.0, 2.1, 1.9, 2.0], sensor="vibration")

    detector.reset_all()

    temperature = detector.process(reading(10.0, 5))
    vibration = detector.process(reading(2.0, 5, sensor="vibration"))

    assert not temperature.baseline_ready
    assert not vibration.baseline_ready


def test_detector_rejects_non_finite_reading() -> None:
    detector = CUSUMDetector()

    with pytest.raises(ValueError):
        detector.process(reading(float("nan"), 0))


def test_detector_rejects_invalid_reading_type() -> None:
    detector = CUSUMDetector()

    with pytest.raises(TypeError):
        detector.process("not a reading")  # type: ignore[arg-type]
