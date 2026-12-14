"""Tests for the detection-to-alarm application workflow."""

from predictmaint.alarm.manager import AlarmManager
from predictmaint.alarm.model import AlarmPriority, AlarmState
from predictmaint.application.detection_workflow import (
    DetectionAlarmWorkflow,
)
from predictmaint.detector.cusum import CUSUMConfig
from predictmaint.detector.engine import (
    DetectionEngine,
    DetectionEngineResult,
)
from predictmaint.detector.zscore import ZScoreConfig
from predictmaint.simulator.generator import SensorReading


def reading(value: float, timestamp_ms: int) -> SensorReading:
    return SensorReading(
        machine_id="motor-01",
        sensor="temperature",
        timestamp_ms=timestamp_ms,
        value=value,
        unit="°C",
        quantity="temperature",
    )


def make_workflow() -> tuple[DetectionAlarmWorkflow, AlarmManager]:
    detector = DetectionEngine(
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

    identifiers = iter(("alarm-001", "alarm-002"))
    alarm_manager = AlarmManager(
        id_factory=lambda: next(identifiers)
    )

    workflow = DetectionAlarmWorkflow(
        detector=detector,
        alarm_manager=alarm_manager,
    )

    return workflow, alarm_manager


def test_calibration_does_not_create_alarm() -> None:
    workflow, alarm_manager = make_workflow()

    results = [
        workflow.process(
            reading(value, timestamp),
            rule_id="high-temperature",
            priority=AlarmPriority.P2,
        )
        for timestamp, value in enumerate([69.0, 70.0, 71.0, 70.0])
    ]

    assert all(not result.detection.is_confirmed for result in results)
    assert all(result.alarm is None for result in results)
    assert alarm_manager.list_all() == ()


def test_confirmed_detection_creates_alarm() -> None:
    workflow, alarm_manager = make_workflow()

    values = [9.0, 10.0, 11.0, 10.0] + [11.0] * 12

    results = [
        workflow.process(
            reading(value, timestamp),
            rule_id="high-temperature",
            priority=AlarmPriority.P2,
        )
        for timestamp, value in enumerate(values)
    ]

    confirmed_results = [
        result for result in results if result.detection.is_confirmed
    ]

    assert confirmed_results
    assert all(result.alarm is not None for result in confirmed_results)
    assert len(alarm_manager.list_all()) == 1

    alarm = alarm_manager.list_all()[0]
    assert alarm.alarm_id == "alarm-001"
    assert alarm.state == AlarmState.ACTIVE
    assert alarm.machine_id == "motor-01"
    assert alarm.sensor == "temperature"
    assert alarm.rule_id == "high-temperature"


class AlwaysConfirmedDetector:
    """Test double that confirms every reading."""

    def process(self, reading: SensorReading) -> DetectionEngineResult:
        return DetectionEngineResult(
            machine_id=reading.machine_id,
            sensor=reading.sensor,
            timestamp_ms=reading.timestamp_ms,
            zscore=None,
            cusum=None,
            is_suspected=True,
            is_confirmed=True,
            sources=("zscore",),
        )


def test_repeated_confirmed_detections_do_not_create_duplicate_alarms() -> None:
    identifiers = iter(("alarm-001", "alarm-002"))
    alarm_manager = AlarmManager(id_factory=lambda: next(identifiers))

    workflow = DetectionAlarmWorkflow(
        detector=AlwaysConfirmedDetector(),
        alarm_manager=alarm_manager,
    )

    results = [
        workflow.process(
            reading(100.0, timestamp),
            rule_id="high-temperature",
            priority=AlarmPriority.P2,
        )
        for timestamp in range(3)
    ]

    alarms = [result.alarm for result in results]

    assert len(alarms) == 3
    assert alarms[0] is not None
    assert all(alarm is alarms[0] for alarm in alarms)
    assert len(alarm_manager.list_all()) == 1
