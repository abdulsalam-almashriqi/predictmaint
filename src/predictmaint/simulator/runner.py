"""Multi-machine simulation orchestration and throughput measurement."""

import math
import time
from collections.abc import Callable
from dataclasses import dataclass, replace

from predictmaint.common.registry import AssetRegistry
from predictmaint.simulator.faults import FaultInjector
from predictmaint.simulator.generator import (
    DEFAULT_PROFILES,
    HealthySignalGenerator,
    SensorProfile,
    SensorReading,
)


@dataclass(frozen=True, slots=True)
class SimulationConfig:
    """Configuration for one simulation run."""

    machine_ids: tuple[str, ...]
    duration_seconds: float
    sample_interval_ms: int = 10
    realtime: bool = False

    def __post_init__(self) -> None:
        if not self.machine_ids:
            raise ValueError("At least one machine is required")
        if any(
            not isinstance(item, str) or not item.strip()
            for item in self.machine_ids
        ):
            raise ValueError("Machine IDs must be non-empty strings")
        if len(set(self.machine_ids)) != len(self.machine_ids):
            raise ValueError("Machine IDs must be unique")
        if (
            not isinstance(self.duration_seconds, (int, float))
            or isinstance(self.duration_seconds, bool)
            or not math.isfinite(self.duration_seconds)
            or self.duration_seconds <= 0
        ):
            raise ValueError("duration_seconds must be finite and greater than zero")
        if (
            not isinstance(self.sample_interval_ms, int)
            or isinstance(self.sample_interval_ms, bool)
            or self.sample_interval_ms <= 0
        ):
            raise ValueError("sample_interval_ms must be a positive integer")
        if not isinstance(self.realtime, bool):
            raise ValueError("realtime must be a boolean")


@dataclass(frozen=True, slots=True)
class SimulationResult:
    """Measured outcome of a simulation run."""

    readings_count: int
    generated_readings_count: int
    dropped_readings_count: int
    simulated_duration_seconds: float
    wall_duration_seconds: float
    achieved_rate_per_second: float


class SimulationRunner:
    """Run simulations using configured sensors or registered asset tags."""

    def __init__(
        self,
        generator: HealthySignalGenerator,
        on_reading: Callable[[SensorReading], None] | None = None,
        sensor_names: tuple[str, ...] | None = None,
        fault_injector: FaultInjector | None = None,
        asset_registry: AssetRegistry | None = None,
    ) -> None:
        self._generator = generator
        self._on_reading = on_reading
        self._sensor_names = sensor_names or tuple(
            profile.name for profile in DEFAULT_PROFILES
        )
        self._fault_injector = fault_injector
        self._asset_registry = asset_registry

        if not self._sensor_names:
            raise ValueError("At least one sensor is required")
        if any(
            not isinstance(name, str) or not name.strip()
            for name in self._sensor_names
        ):
            raise ValueError("Sensor names must be non-empty strings")
        if len(set(self._sensor_names)) != len(self._sensor_names):
            raise ValueError("Sensor names must be unique")
        if asset_registry is not None and not isinstance(
            asset_registry, AssetRegistry
        ):
            raise TypeError("asset_registry must be an AssetRegistry instance")

    def _measurement_points(
        self,
        machine_ids: tuple[str, ...],
    ) -> dict[str, tuple[tuple[str, SensorProfile], ...]]:
        """Resolve each machine's registered tags and signal profiles."""
        if self._asset_registry is None:
            return {
                machine_id: tuple(
                    (name, self._generator.profile_for(machine_id, name))
                    for name in self._sensor_names
                )
                for machine_id in machine_ids
            }

        result = {}
        for machine_id in machine_ids:
            self._asset_registry.get_asset(machine_id)
            tags = self._asset_registry.tags_for_asset(machine_id)

            if not tags:
                raise ValueError(f"Asset has no measurement tags: {machine_id}")

            points = []
            for tag in tags:
                base_profile = self._generator.profile_for(
                    machine_id, tag.name
                )
                tag_profile = replace(
                    base_profile,
                    unit=tag.unit,
                    quantity=tag.quantity,
                )
                points.append((tag.name, tag_profile))

            result[machine_id] = tuple(points)

        return result

    def run(self, config: SimulationConfig) -> SimulationResult:
        """Generate readings and report measured throughput."""
        measurement_points = self._measurement_points(config.machine_ids)

        duration_ms = config.duration_seconds * 1000.0
        tick_count = math.ceil(duration_ms / config.sample_interval_ms)

        started_at = time.perf_counter()
        generated_count = 0
        delivered_count = 0
        dropped_count = 0

        for tick in range(tick_count):
            timestamp_ms = tick * config.sample_interval_ms
            if timestamp_ms >= duration_ms:
                break

            if config.realtime:
                deadline = started_at + timestamp_ms / 1000.0
                remaining = deadline - time.perf_counter()
                if remaining > 0:
                    time.sleep(remaining)

            for machine_id in config.machine_ids:
                for sensor_name, profile in measurement_points[machine_id]:
                    reading = self._generator.generate(
                        machine_id=machine_id,
                        sensor=sensor_name,
                        timestamp_ms=timestamp_ms,
                        profile_override=profile,
                    )
                    generated_count += 1

                    if self._fault_injector is not None:
                        reading = self._fault_injector.apply(reading)

                    if reading is None:
                        dropped_count += 1
                        continue

                    if self._on_reading is not None:
                        self._on_reading(reading)
                    delivered_count += 1

        wall_duration = time.perf_counter() - started_at
        achieved_rate = (
            generated_count / wall_duration if wall_duration > 0 else 0.0
        )

        return SimulationResult(
            readings_count=delivered_count,
            generated_readings_count=generated_count,
            dropped_readings_count=dropped_count,
            simulated_duration_seconds=config.duration_seconds,
            wall_duration_seconds=wall_duration,
            achieved_rate_per_second=achieved_rate,
        )
