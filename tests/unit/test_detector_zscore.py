import pytest

from predictmaint.detector.zscore import ZScoreConfig, ZScoreDetector
from predictmaint.simulator.generator import SensorReading


def reading(
    value: float,
    sensor: str = "temperature",
    machine: str = "motor-01",
    timestamp: int = 0,
) -> SensorReading:
    return SensorReading(
        machine_id=machine,
        sensor=sensor,
        timestamp_ms=timestamp,
        value=value,
        unit="°C",
        quantity="temperature",
    )


def test_detector_waits_for_minimum_reference_samples() -> None:
    detector = ZScoreDetector(
        ZScoreConfig(window_size=10, min_samples=5)
    )

    for index in range(5):
        result = detector.process(reading(70.0, timestamp=index))

        assert result.z_score is None
        assert not result.is_anomaly

    result = detector.process(reading(70.0, timestamp=5))

    assert result.z_score == 0.0
    assert not result.is_anomaly
    assert result.reference_samples == 5


def test_detector_detects_large_deviation() -> None:
    detector = ZScoreDetector(
        ZScoreConfig(window_size=20, min_samples=5, threshold=3.0)
    )

    for index, value in enumerate([69.0, 70.0, 71.0, 70.0, 69.5]):
        detector.process(reading(value, timestamp=index))

    result = detector.process(reading(100.0, timestamp=5))

    assert result.is_anomaly
    assert result.z_score is not None
    assert result.z_score >= 3.0


def test_detector_does_not_flag_normal_reading() -> None:
    detector = ZScoreDetector(
        ZScoreConfig(window_size=20, min_samples=5)
    )

    for index, value in enumerate([69.0, 70.0, 71.0, 70.0, 69.5]):
        detector.process(reading(value, timestamp=index))

    result = detector.process(reading(70.2, timestamp=5))

    assert not result.is_anomaly


def test_constant_reference_detects_different_value() -> None:
    detector = ZScoreDetector(
        ZScoreConfig(window_size=10, min_samples=5)
    )

    for index in range(5):
        detector.process(reading(70.0, timestamp=index))

    result = detector.process(reading(75.0, timestamp=5))

    assert result.is_anomaly
    assert result.z_score == float("inf")


def test_k_of_m_requires_enough_anomalous_readings() -> None:
    detector = ZScoreDetector(
        ZScoreConfig(
            window_size=20,
            min_samples=5,
            threshold=3.0,
            k=3,
            m=5,
        )
    )

    for index, value in enumerate([69.0, 70.0, 71.0, 70.0, 69.5]):
        detector.process(reading(value, timestamp=index))

    results = [
        detector.process(reading(value, timestamp=index))
        for index, value in enumerate(
            [100.0, 70.0, 100.0, 70.0, 100.0],
            start=5,
        )
    ]

    assert not results[0].is_confirmed
    assert not results[1].is_confirmed
    assert not results[2].is_confirmed
    assert not results[3].is_confirmed
    assert results[4].is_confirmed


def test_detector_keeps_measurement_points_independent() -> None:
    detector = ZScoreDetector(
        ZScoreConfig(window_size=10, min_samples=5)
    )

    for index in range(5):
        detector.process(reading(70.0, timestamp=index))

    result = detector.process(
        reading(100.0, sensor="vibration", timestamp=5)
    )

    assert result.reference_samples == 0
    assert result.z_score is None
    assert not result.is_anomaly


def test_detector_keeps_machines_independent() -> None:
    detector = ZScoreDetector(
        ZScoreConfig(window_size=10, min_samples=5)
    )

    for index in range(5):
        detector.process(reading(70.0, timestamp=index))

    result = detector.process(
        reading(100.0, machine="motor-02", timestamp=5)
    )

    assert result.reference_samples == 0
    assert result.z_score is None


def test_reset_clears_one_measurement_point() -> None:
    detector = ZScoreDetector(
        ZScoreConfig(window_size=10, min_samples=5)
    )

    for index in range(5):
        detector.process(reading(70.0, timestamp=index))

    detector.reset("motor-01", "temperature")

    result = detector.process(reading(100.0, timestamp=6))

    assert result.reference_samples == 0
    assert result.z_score is None


@pytest.mark.parametrize(
    "kwargs",
    [
        {"window_size": 1},
        {"window_size": 10, "min_samples": 11},
        {"threshold": 0},
        {"threshold": float("nan")},
        {"k": 0},
        {"m": 0},
        {"k": 6, "m": 5},
    ],
)
def test_invalid_configuration_is_rejected(kwargs: dict) -> None:
    with pytest.raises(ValueError):
        ZScoreConfig(**kwargs)


def test_detector_rejects_non_finite_reading() -> None:
    detector = ZScoreDetector()

    with pytest.raises(ValueError, match="finite"):
        detector.process(reading(float("nan")))
