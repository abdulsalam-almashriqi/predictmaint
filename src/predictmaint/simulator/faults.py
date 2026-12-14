"""Deterministic industrial sensor fault injection."""

import hashlib
import math
import random
from dataclasses import dataclass
from enum import StrEnum

from predictmaint.simulator.generator import (
    DEFAULT_PROFILES,
    SensorProfile,
    SensorReading,
)


class FaultKind(StrEnum):
    SPIKE = "spike"
    DRIFT = "drift"
    BEARING_WEAR = "bearing_wear"
    STUCK = "stuck"
    DROPOUT = "dropout"
    INCREASED_NOISE = "increased_noise"


@dataclass(frozen=True, slots=True)
class FaultEvent:
    """A scheduled fault affecting one machine sensor."""

    machine_id: str
    sensor: str
    kind: FaultKind
    start_ms: int
    end_ms: int
    temperature_rise: float = 0.0

    def __post_init__(self) -> None:
        if not self.machine_id.strip():
            raise ValueError("machine_id must not be empty")
        if not self.sensor.strip():
            raise ValueError("sensor must not be empty")
        if not isinstance(self.kind, FaultKind):
            raise ValueError("kind must be a FaultKind")
        if (
            not isinstance(self.start_ms, int)
            or isinstance(self.start_ms, bool)
            or self.start_ms < 0
        ):
            raise ValueError("start_ms must be a non-negative integer")
        if (
            not isinstance(self.end_ms, int)
            or isinstance(self.end_ms, bool)
            or self.end_ms <= self.start_ms
        ):
            raise ValueError("end_ms must be greater than start_ms")
        if not math.isfinite(self.temperature_rise) or self.temperature_rise < 0:
            raise ValueError("temperature_rise must be finite and non-negative")


class FaultInjector:
    """Apply scheduled faults to generated sensor readings."""

    def __init__(
        self,
        events: tuple[FaultEvent, ...],
        seed: int = 0,
        profiles: tuple[SensorProfile, ...] = DEFAULT_PROFILES,
    ) -> None:
        if not isinstance(seed, int) or isinstance(seed, bool):
            raise ValueError("seed must be an integer")

        self._profiles = {profile.name: profile for profile in profiles}
        if not self._profiles:
            raise ValueError("at least one sensor profile is required")

        for event in events:
            if event.sensor not in self._profiles:
                raise ValueError(f"Unknown sensor profile: {event.sensor}")

        self._events = tuple(sorted(
            events,
            key=lambda event: (
                event.machine_id,
                event.sensor,
                event.start_ms,
                event.end_ms,
            ),
        ))
        self._last_values: dict[tuple[str, str], float] = {}
        self._rngs: dict[tuple[str, str, int], random.Random] = {}
        self._seed = seed

    def apply(self, reading: SensorReading) -> SensorReading | None:
        """Apply active faults; None represents a dropped sensor reading."""
        key = (reading.machine_id, reading.sensor)
        profile = self._profiles.get(reading.sensor)
        if profile is None:
            raise ValueError(f"Unknown sensor profile: {reading.sensor}")

        previous_value = self._last_values.get(key)
        self._last_values[key] = reading.value

        active = [
            event
            for event in self._events
            if event.machine_id == reading.machine_id
            and event.sensor == reading.sensor
            and event.start_ms <= reading.timestamp_ms < event.end_ms
        ]

        if not active:
            return reading

        if any(event.kind == FaultKind.DROPOUT for event in active):
            return None

        stuck_events = [
            event for event in active if event.kind == FaultKind.STUCK
        ]
        if stuck_events:
            value = previous_value if previous_value is not None else reading.value
            return self._replace_value(reading, value)

        value = reading.value

        for event in active:
            elapsed_ms = reading.timestamp_ms - event.start_ms

            if event.kind == FaultKind.SPIKE:
                value += 6.0 * profile.sigma

            elif event.kind == FaultKind.DRIFT:
                elapsed_minutes = elapsed_ms / 60_000.0
                drift_rate = (
                    0.05 if reading.sensor == "temperature"
                    else 0.033 * profile.sigma
                )
                value += drift_rate * elapsed_minutes

            elif event.kind == FaultKind.BEARING_WEAR:
                if reading.sensor == "vibration":
                    progress = elapsed_ms / 2_400_000.0
                    value *= math.exp(math.log(3.0) * progress)
                elif reading.sensor == "temperature":
                    progress = elapsed_ms / 2_400_000.0
                    value += event.temperature_rise * min(progress, 1.0)

            elif event.kind == FaultKind.INCREASED_NOISE:
                rng_key = (event.machine_id, event.sensor, event.start_ms)
                rng = self._rngs.get(rng_key)
                if rng is None:
                    material = (
                        f"{self._seed}:{event.machine_id}:"
                        f"{event.sensor}:{event.start_ms}"
                    ).encode()
                    event_seed = int.from_bytes(
                        hashlib.sha256(material).digest()[:8],
                        byteorder="big",
                    )
                    rng = random.Random(event_seed)
                    self._rngs[rng_key] = rng

                # Existing noise has variance sigma². Adding noise with
                # variance 8*sigma² produces total standard deviation 3*sigma.
                value += rng.gauss(0.0, profile.sigma * math.sqrt(8.0))

        return self._replace_value(reading, value)

    @staticmethod
    def _replace_value(
        reading: SensorReading,
        value: float,
    ) -> SensorReading:
        return SensorReading(
            machine_id=reading.machine_id,
            sensor=reading.sensor,
            timestamp_ms=reading.timestamp_ms,
            value=value,
            unit=reading.unit,
            quantity=reading.quantity,
        )
