"""Unified orchestration for independent anomaly detectors."""

from dataclasses import dataclass

from predictmaint.detector.cusum import (
    CUSUMConfig,
    CUSUMDetector,
    CUSUMResult,
)
from predictmaint.detector.zscore import (
    DetectionResult,
    ZScoreConfig,
    ZScoreDetector,
)
from predictmaint.simulator.generator import SensorReading


@dataclass(frozen=True, slots=True)
class DetectionEngineResult:
    """Combined result from the configured detection algorithms."""

    machine_id: str
    sensor: str
    timestamp_ms: int
    zscore: DetectionResult
    cusum: CUSUMResult
    is_suspected: bool
    is_confirmed: bool
    sources: tuple[str, ...]


class DetectionEngine:
    """Coordinate Z-score and CUSUM without coupling their internal states."""

    def __init__(
        self,
        zscore_config: ZScoreConfig | None = None,
        cusum_config: CUSUMConfig | None = None,
    ) -> None:
        self._zscore = ZScoreDetector(
            zscore_config if zscore_config is not None else ZScoreConfig()
        )
        self._cusum = CUSUMDetector(
            cusum_config if cusum_config is not None else CUSUMConfig()
        )

    def process(self, reading: SensorReading) -> DetectionEngineResult:
        """Send one reading to both detectors and combine their decisions."""
        zscore_result = self._zscore.process(reading)
        cusum_result = self._cusum.process(reading)

        sources: list[str] = []

        if zscore_result.is_confirmed:
            sources.append("zscore")

        if cusum_result.is_anomaly:
            sources.append("cusum")

        is_suspected = (
            zscore_result.is_anomaly or cusum_result.is_anomaly
        )
        is_confirmed = bool(sources)

        return DetectionEngineResult(
            machine_id=reading.machine_id,
            sensor=reading.sensor,
            timestamp_ms=reading.timestamp_ms,
            zscore=zscore_result,
            cusum=cusum_result,
            is_suspected=is_suspected,
            is_confirmed=is_confirmed,
            sources=tuple(sources),
        )

    def reset(self, machine_id: str, sensor: str) -> None:
        """Reset both detectors for one measurement point."""
        self._zscore.reset(machine_id, sensor)
        self._cusum.reset(machine_id, sensor)

    def reset_all(self) -> None:
        """Reset all detector states."""
        self._zscore.reset_all()
        self._cusum.reset_all()
