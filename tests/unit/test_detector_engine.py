from predictmaint.detector.cusum import CUSUMConfig
from predictmaint.detector.engine import DetectionEngine
from predictmaint.detector.zscore import ZScoreConfig
from predictmaint.simulator.generator import SensorReading


def reading(value: float, timestamp: int) -> SensorReading:
    return SensorReading(
        machine_id="motor-01",
        sensor="temperature",
        timestamp_ms=timestamp,
        value=value,
        unit="°C",
        quantity="temperature",
    )


def make_engine() -> DetectionEngine:
    return DetectionEngine(
        zscore_config=ZScoreConfig(
            window_size=20,
            min_samples=5,
            threshold=3.0,
            k=3,
            m=5,
        ),
        cusum_config=CUSUMConfig(
            baseline_size=4,
            block_size=4,
            kappa=0.5,
            threshold=5.0,
        ),
    )


def test_engine_processes_reading_with_both_detectors() -> None:
    engine = make_engine()

    result = engine.process(reading(70.0, 0))

    assert result.machine_id == "motor-01"
    assert result.sensor == "temperature"
    assert result.timestamp_ms == 0
    assert result.zscore.value == 70.0
    assert result.cusum.machine_id == "motor-01"


def test_engine_does_not_confirm_anomaly_during_initial_calibration() -> None:
    engine = make_engine()

    results = [
        engine.process(reading(value, index))
        for index, value in enumerate([69.0, 70.0, 71.0, 70.0])
    ]

    assert all(not result.is_confirmed for result in results)
    assert results[-1].cusum.baseline_ready


def test_engine_confirms_persistent_cusum_shift() -> None:
    engine = make_engine()

    baseline = [9.0, 10.0, 11.0, 10.0]
    shifted = [11.0] * 12

    results = [
        engine.process(reading(value, index))
        for index, value in enumerate(baseline + shifted)
    ]

    assert results[-1].cusum.is_anomaly
    assert results[-1].is_confirmed
    assert "cusum" in results[-1].sources


def test_engine_reports_suspicion_without_confirmation() -> None:
    engine = make_engine()

    baseline = [69.0, 70.0, 71.0, 70.0, 69.5]
    [
        engine.process(reading(value, index))
        for index, value in enumerate(baseline)
    ]

    result = engine.process(reading(100.0, 5))

    assert result.zscore.is_anomaly
    assert result.is_suspected
    assert not result.is_confirmed


def test_engine_reset_clears_both_detectors() -> None:
    engine = make_engine()

    for index, value in enumerate([70.0, 71.0, 69.0, 70.0]):
        engine.process(reading(value, index))

    engine.reset("motor-01", "temperature")

    result = engine.process(reading(70.0, 10))

    assert result.zscore.reference_samples == 0
    assert not result.cusum.baseline_ready


def test_engine_reset_all_clears_all_states() -> None:
    engine = make_engine()

    for index, value in enumerate([70.0, 71.0, 69.0, 70.0]):
        engine.process(reading(value, index))

    engine.reset_all()

    result = engine.process(reading(70.0, 10))

    assert result.zscore.reference_samples == 0
    assert not result.cusum.baseline_ready
