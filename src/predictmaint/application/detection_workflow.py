"""Coordinate anomaly detection and alarm creation."""

from dataclasses import dataclass

from predictmaint.alarm.manager import AlarmManager
from predictmaint.alarm.model import Alarm, AlarmPriority
from predictmaint.detector.engine import (
    DetectionEngine,
    DetectionEngineResult,
)
from predictmaint.simulator.generator import SensorReading


@dataclass(frozen=True, slots=True)
class DetectionWorkflowResult:
    """Detection result and any alarm created from it."""

    detection: DetectionEngineResult
    alarm: Alarm | None


class DetectionAlarmWorkflow:
    """Coordinate detection and alarm management for each reading."""

    def __init__(
        self,
        detector: DetectionEngine,
        alarm_manager: AlarmManager,
    ) -> None:
        self._detector = detector
        self._alarm_manager = alarm_manager

    def process(
        self,
        reading: SensorReading,
        rule_id: str,
        priority: AlarmPriority,
    ) -> DetectionWorkflowResult:
        """Process a reading and create an alarm when detection is confirmed."""
        detection = self._detector.process(reading)

        alarm = None
        if detection.is_confirmed:
            alarm = self._alarm_manager.create_alarm(
                machine_id=detection.machine_id,
                sensor=detection.sensor,
                rule_id=rule_id,
                priority=priority,
                sources=detection.sources,
                timestamp_ms=detection.timestamp_ms,
            )

        return DetectionWorkflowResult(
            detection=detection,
            alarm=alarm,
        )
