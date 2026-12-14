"""Per-measurement-point Z-score anomaly detection."""

import math
from collections import deque
from dataclasses import dataclass, field
from statistics import fmean, pstdev

from predictmaint.detector.window import RollingWindow
from predictmaint.simulator.generator import SensorReading


@dataclass(frozen=True, slots=True)
class ZScoreConfig:
    """Configuration for statistical anomaly detection."""

    window_size: int = 100
    min_samples: int = 20
    threshold: float = 3.0
    k: int = 3
    m: int = 5

    def __post_init__(self) -> None:
        if (
            isinstance(self.window_size, bool)
            or not isinstance(self.window_size, int)
            or self.window_size <= 1
        ):
            raise ValueError("window_size must be an integer greater than 1")

        if (
            isinstance(self.min_samples, bool)
            or not isinstance(self.min_samples, int)
            or not 2 <= self.min_samples <= self.window_size
        ):
            raise ValueError("min_samples must be between 2 and window_size")

        if (
            isinstance(self.threshold, bool)
            or not isinstance(self.threshold, (int, float))
            or not math.isfinite(self.threshold)
            or self.threshold <= 0
        ):
            raise ValueError("threshold must be finite and greater than zero")

        if (
            isinstance(self.k, bool)
            or not isinstance(self.k, int)
            or self.k <= 0
        ):
            raise ValueError("k must be a positive integer")

        if (
            isinstance(self.m, bool)
            or not isinstance(self.m, int)
            or self.m <= 0
        ):
            raise ValueError("m must be a positive integer")

        if self.k > self.m:
            raise ValueError("k cannot be greater than m")


@dataclass(frozen=True, slots=True)
class DetectionResult:
    """Statistical evaluation of one sensor reading."""

    machine_id: str
    sensor: str
    timestamp_ms: int
    value: float
    z_score: float | None
    is_anomaly: bool
    is_confirmed: bool
    reference_samples: int


@dataclass(slots=True)
class _PointState:
    """Independent detector state for one measurement point."""

    window: RollingWindow
    decisions: deque[bool] = field(default_factory=deque)


class ZScoreDetector:
    """Detect statistical deviations independently for each sensor point.

    Each new reading is evaluated against historical readings before it
    is added to the rolling reference window.
    """

    def __init__(self, config: ZScoreConfig = ZScoreConfig()) -> None:
        if not isinstance(config, ZScoreConfig):
            raise TypeError("config must be a ZScoreConfig")

        self._config = config
        self._states: dict[tuple[str, str], _PointState] = {}

    def process(self, reading: SensorReading) -> DetectionResult:
        """Evaluate one reading and update its measurement-point state."""
        if not isinstance(reading, SensorReading):
            raise TypeError("reading must be a SensorReading")

        if not isinstance(reading.machine_id, str) or not reading.machine_id.strip():
            raise ValueError("machine_id must be a non-empty string")

        if not isinstance(reading.sensor, str) or not reading.sensor.strip():
            raise ValueError("sensor must be a non-empty string")

        if (
            isinstance(reading.timestamp_ms, bool)
            or not isinstance(reading.timestamp_ms, int)
            or reading.timestamp_ms < 0
        ):
            raise ValueError("timestamp_ms must be a non-negative integer")

        if (
            isinstance(reading.value, bool)
            or not isinstance(reading.value, (int, float))
            or not math.isfinite(reading.value)
        ):
            raise ValueError("reading value must be finite")

        key = (reading.machine_id, reading.sensor)

        if key not in self._states:
            self._states[key] = _PointState(
                window=RollingWindow(self._config.window_size),
                decisions=deque(maxlen=self._config.m),
            )

        state = self._states[key]
        window = state.window
        reference_count = window.count

        z_score: float | None = None
        is_anomaly = False
        is_confirmed = False

        if reference_count >= self._config.min_samples:
            values = window.values
            mean = fmean(values)
            standard_deviation = pstdev(values)

            if standard_deviation == 0:
                z_score = (
                    0.0 if reading.value == mean else math.inf
                )
            else:
                z_score = abs(reading.value - mean) / standard_deviation

            is_anomaly = z_score >= self._config.threshold

            state.decisions.append(is_anomaly)

            is_confirmed = (
                len(state.decisions) == self._config.m
                and sum(state.decisions) >= self._config.k
            )

        # Prevent anomalous observations from contaminating the baseline.
        if not is_anomaly:
            window.add(reading.value)

        return DetectionResult(
            machine_id=reading.machine_id,
            sensor=reading.sensor,
            timestamp_ms=reading.timestamp_ms,
            value=reading.value,
            z_score=z_score,
            is_anomaly=is_anomaly,
            is_confirmed=is_confirmed,
            reference_samples=reference_count,
        )

    def reset(self, machine_id: str, sensor: str) -> None:
        """Reset historical state for one measurement point."""
        self._states.pop((machine_id, sensor), None)

    def reset_all(self) -> None:
        """Reset all measurement-point states."""
        self._states.clear()
