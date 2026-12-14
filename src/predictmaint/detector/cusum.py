"""Block-based two-sided CUSUM detection for sensor measurements."""

from dataclasses import dataclass, field
from math import isfinite, sqrt
from statistics import fmean, pstdev

from predictmaint.simulator.generator import SensorReading


@dataclass(frozen=True, slots=True)
class CUSUMConfig:
    baseline_size: int = 100
    block_size: int = 100
    kappa: float = 0.5
    threshold: float = 5.0

    def __post_init__(self) -> None:
        for name in ("baseline_size", "block_size"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 2:
                raise ValueError(f"{name} must be an integer >= 2")

        for name in ("kappa", "threshold"):
            value = getattr(self, name)
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not isfinite(value)
                or value <= 0
            ):
                raise ValueError(f"{name} must be a finite positive number")


@dataclass(frozen=True, slots=True)
class CUSUMResult:
    machine_id: str
    sensor: str
    timestamp_ms: int
    evaluated: bool
    baseline_ready: bool
    block_samples: int
    block_mean: float | None
    standardized_deviation: float | None
    positive_sum: float
    negative_sum: float
    is_anomaly: bool


@dataclass(slots=True)
class _PointState:
    baseline_values: list[float] = field(default_factory=list)
    block_values: list[float] = field(default_factory=list)
    baseline_mean: float | None = None
    baseline_std: float | None = None
    positive_sum: float = 0.0
    negative_sum: float = 0.0


class CUSUMDetector:
    """Detect persistent shifts using non-overlapping blocks per sensor."""

    def __init__(self, config: CUSUMConfig = CUSUMConfig()) -> None:
        if not isinstance(config, CUSUMConfig):
            raise TypeError("config must be a CUSUMConfig")

        self._config = config
        self._states: dict[tuple[str, str], _PointState] = {}

    def process(self, reading: SensorReading) -> CUSUMResult:
        """Process one reading and evaluate CUSUM when a block is complete."""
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
            or not isfinite(reading.value)
        ):
            raise ValueError("reading value must be a finite number")

        key = (reading.machine_id, reading.sensor)
        state = self._states.setdefault(key, _PointState())
        value = float(reading.value)

        if state.baseline_mean is None:
            state.baseline_values.append(value)

            if len(state.baseline_values) == self._config.baseline_size:
                state.baseline_mean = fmean(state.baseline_values)
                state.baseline_std = pstdev(state.baseline_values)
                state.baseline_values.clear()

            return self._result(
                reading,
                state,
                evaluated=False,
                block_mean=None,
                standardized_deviation=None,
                block_samples=0,
                is_anomaly=False,
            )

        state.block_values.append(value)

        if len(state.block_values) < self._config.block_size:
            return self._result(
                reading,
                state,
                evaluated=False,
                block_mean=None,
                standardized_deviation=None,
                block_samples=len(state.block_values),
                is_anomaly=False,
            )

        block_mean = fmean(state.block_values)
        state.block_values.clear()

        baseline_mean = state.baseline_mean
        baseline_std = state.baseline_std
        if baseline_mean is None or baseline_std is None:
            raise RuntimeError("CUSUM baseline state is inconsistent")

        difference = block_mean - baseline_mean

        if baseline_std == 0:
            # A constant baseline has no estimable variance.
            # Treat any non-zero shift as a decisive change.
            if difference == 0:
                standardized_deviation = 0.0
            else:
                standardized_deviation = (
                    self._config.threshold + self._config.kappa
                ) * (1.0 if difference > 0 else -1.0)
        else:
            standard_error = baseline_std / sqrt(self._config.block_size)
            standardized_deviation = difference / standard_error

        state.positive_sum = max(
            0.0,
            state.positive_sum + standardized_deviation - self._config.kappa,
        )
        state.negative_sum = max(
            0.0,
            state.negative_sum - standardized_deviation - self._config.kappa,
        )

        is_anomaly = (
            state.positive_sum >= self._config.threshold
            or state.negative_sum >= self._config.threshold
        )

        return self._result(
            reading,
            state,
            evaluated=True,
            block_mean=block_mean,
            standardized_deviation=standardized_deviation,
            block_samples=self._config.block_size,
            is_anomaly=is_anomaly,
        )

    def reset(self, machine_id: str, sensor: str) -> None:
        """Reset one measurement point, including its baseline."""
        self._states.pop((machine_id, sensor), None)

    def reset_all(self) -> None:
        """Reset all measurement points."""
        self._states.clear()

    @staticmethod
    def _result(
        reading: SensorReading,
        state: _PointState,
        *,
        evaluated: bool,
        block_mean: float | None,
        standardized_deviation: float | None,
        block_samples: int,
        is_anomaly: bool,
    ) -> CUSUMResult:
        return CUSUMResult(
            machine_id=reading.machine_id,
            sensor=reading.sensor,
            timestamp_ms=reading.timestamp_ms,
            evaluated=evaluated,
            baseline_ready=state.baseline_mean is not None,
            block_samples=block_samples,
            block_mean=block_mean,
            standardized_deviation=standardized_deviation,
            positive_sum=state.positive_sum,
            negative_sum=state.negative_sum,
            is_anomaly=is_anomaly,
        )
