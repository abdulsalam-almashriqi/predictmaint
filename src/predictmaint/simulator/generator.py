"""Deterministic healthy sensor signal generation."""

import hashlib
import math
import random
from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SensorProfile:
    """Nominal signal parameters for one sensor measurement."""

    name: str
    mean: float
    sigma: float
    unit: str
    amplitude: float = 0.0
    frequency_hz: float = 0.0
    quantity: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("name must be a non-empty string")
        if not isinstance(self.unit, str) or not self.unit.strip():
            raise ValueError("unit must be a non-empty string")
        if self.quantity is not None and (
            not isinstance(self.quantity, str) or not self.quantity.strip()
        ):
            raise ValueError("quantity must be None or a non-empty string")

        parameters = (
            self.mean,
            self.sigma,
            self.amplitude,
            self.frequency_hz,
        )
        if not all(math.isfinite(value) for value in parameters):
            raise ValueError("signal parameters must be finite")
        if self.sigma <= 0:
            raise ValueError("sigma must be greater than zero")
        if self.amplitude < 0:
            raise ValueError("amplitude cannot be negative")
        if self.frequency_hz < 0:
            raise ValueError("frequency_hz cannot be negative")


@dataclass(frozen=True, slots=True)
class SensorReading:
    """One generated sensor measurement."""

    machine_id: str
    sensor: str
    timestamp_ms: int
    value: float
    unit: str
    quantity: str | None = None


DEFAULT_PROFILES = (
    SensorProfile("temperature", 70.0, 1.5, "°C", quantity="temperature"),
    SensorProfile("vibration", 2.0, 0.2, "mm/s", quantity="velocity"),
    SensorProfile("current", 12.0, 0.4, "A", quantity="current"),
    SensorProfile("pressure", 5.0, 0.1, "bar", quantity="pressure"),
    SensorProfile("speed", 1480.0, 5.0, "rpm", quantity="rotational_speed"),
)


class HealthySignalGenerator:
    """Generate reproducible healthy readings for machine measurement points.

    Global profiles provide defaults by sensor name.
    Point-specific profiles override them for a particular
    (machine_id, sensor) pair.
    """

    def __init__(
        self,
        seed: int,
        profiles: tuple[SensorProfile, ...] = DEFAULT_PROFILES,
        point_profiles: Mapping[tuple[str, str], SensorProfile] | None = None,
    ) -> None:
        if not isinstance(seed, int) or isinstance(seed, bool):
            raise ValueError("seed must be an integer")
        if not isinstance(profiles, tuple) or not profiles:
            raise ValueError("profiles must be a non-empty tuple")
        if any(not isinstance(profile, SensorProfile) for profile in profiles):
            raise TypeError("profiles must contain only SensorProfile objects")

        names = [profile.name for profile in profiles]
        if len(names) != len(set(names)):
            raise ValueError("sensor profile names must be unique")

        if point_profiles is not None and not isinstance(point_profiles, Mapping):
            raise TypeError("point_profiles must be a mapping")

        validated_point_profiles: dict[tuple[str, str], SensorProfile] = {}
        for key, profile in (point_profiles or {}).items():
            if (
                not isinstance(key, tuple)
                or len(key) != 2
                or any(not isinstance(part, str) or not part.strip() for part in key)
            ):
                raise ValueError(
                    "point profile keys must be (machine_id, sensor) string pairs"
                )
            if not isinstance(profile, SensorProfile):
                raise TypeError("point profile values must be SensorProfile objects")
            if profile.name != key[1]:
                raise ValueError(
                    "point profile name must match the sensor in its mapping key"
                )
            validated_point_profiles[key] = profile

        self._seed = seed
        self._profiles = {profile.name: profile for profile in profiles}
        self._point_profiles = validated_point_profiles
        self._rngs: dict[tuple[str, str], random.Random] = {}
        self._machine_parameters: dict[
            tuple[str, str], tuple[float, float]
        ] = {}

    @property
    def sensor_names(self) -> tuple[str, ...]:
        """Return all globally configured and point-specific sensor names."""
        names = set(self._profiles)
        names.update(sensor for _, sensor in self._point_profiles)
        return tuple(sorted(names))

    def profile_for(self, machine_id: str, sensor: str) -> SensorProfile:
        """Resolve the profile for one machine measurement point."""
        point_profile = self._point_profiles.get((machine_id, sensor))
        if point_profile is not None:
            return point_profile

        profile = self._profiles.get(sensor)
        if profile is None:
            raise ValueError(
                f"Unknown sensor profile: {sensor} for machine {machine_id}"
            )
        return profile

    def _initialize_point(
        self,
        machine_id: str,
        sensor: str,
    ) -> None:
        """Create a deterministic random stream for one measurement point."""
        seed_material = f"{self._seed}:{machine_id}:{sensor}".encode()
        point_seed = int.from_bytes(
            hashlib.sha256(seed_material).digest()[:8],
            byteorder="big",
        )
        rng = random.Random(point_seed)

        mean_offset = rng.uniform(-0.03, 0.03)
        sigma_factor = rng.uniform(0.90, 1.10)

        self._rngs[(machine_id, sensor)] = rng
        self._machine_parameters[(machine_id, sensor)] = (
            mean_offset,
            sigma_factor,
        )

    def generate(
        self,
        machine_id: str,
        sensor: str,
        timestamp_ms: int,
        profile_override: SensorProfile | None = None,
    ) -> SensorReading:
        """Generate one healthy reading at the supplied simulation time."""
        if not isinstance(machine_id, str) or not machine_id.strip():
            raise ValueError("machine_id must be a non-empty string")
        if not isinstance(sensor, str) or not sensor.strip():
            raise ValueError("sensor must be a non-empty string")
        if not isinstance(timestamp_ms, int) or isinstance(timestamp_ms, bool):
            raise ValueError("timestamp_ms must be an integer")
        if timestamp_ms < 0:
            raise ValueError("timestamp_ms cannot be negative")

        profile = profile_override or self.profile_for(machine_id, sensor)
        if not isinstance(profile, SensorProfile) or profile.name != sensor:
            raise ValueError("profile_override must match the requested sensor")

        point_key = (machine_id, sensor)

        if point_key not in self._rngs:
            self._initialize_point(machine_id, sensor)

        mean_offset, sigma_factor = self._machine_parameters[point_key]
        rng = self._rngs[point_key]

        adjusted_mean = profile.mean * (1.0 + mean_offset)
        adjusted_sigma = profile.sigma * sigma_factor
        time_seconds = timestamp_ms / 1000.0

        periodic_component = profile.amplitude * math.sin(
            2.0 * math.pi * profile.frequency_hz * time_seconds
        )
        noise = rng.gauss(0.0, adjusted_sigma)
        value = adjusted_mean + periodic_component + noise

        return SensorReading(
            machine_id=machine_id,
            sensor=sensor,
            timestamp_ms=timestamp_ms,
            value=value,
            unit=profile.unit,
            quantity=profile.quantity,
        )
