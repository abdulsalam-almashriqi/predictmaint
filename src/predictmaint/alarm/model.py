"""Core alarm model and lifecycle transitions."""

from dataclasses import dataclass, replace
from enum import StrEnum


class AlarmPriority(StrEnum):
    """Operational alarm priority."""

    P1 = "P1"
    P2 = "P2"
    P3 = "P3"
    P4 = "P4"


class AlarmState(StrEnum):
    """Lifecycle state of an alarm."""

    ACTIVE = "active"
    ACKNOWLEDGED = "acknowledged"
    CLEARED = "cleared"


def _validate_timestamp(name: str, value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer")


def _validate_text(name: str, value: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")


@dataclass(frozen=True, slots=True)
class Alarm:
    """Immutable alarm record with explicit lifecycle transitions."""

    alarm_id: str
    machine_id: str
    sensor: str
    rule_id: str
    priority: AlarmPriority
    sources: tuple[str, ...]
    created_at_ms: int
    updated_at_ms: int
    state: AlarmState = AlarmState.ACTIVE
    acknowledged_by: str | None = None
    acknowledged_at_ms: int | None = None
    cleared_at_ms: int | None = None
    shelved_until_ms: int | None = None

    def __post_init__(self) -> None:
        for name in ("alarm_id", "machine_id", "sensor", "rule_id"):
            _validate_text(name, getattr(self, name))

        if not isinstance(self.priority, AlarmPriority):
            raise ValueError("priority must be an AlarmPriority")

        if not isinstance(self.state, AlarmState):
            raise ValueError("state must be an AlarmState")

        if not isinstance(self.sources, tuple) or not self.sources:
            raise ValueError("sources must be a non-empty tuple")

        for source in self.sources:
            _validate_text("source", source)

        _validate_timestamp("created_at_ms", self.created_at_ms)
        _validate_timestamp("updated_at_ms", self.updated_at_ms)

        if self.updated_at_ms < self.created_at_ms:
            raise ValueError("updated_at_ms cannot precede created_at_ms")

        if (self.acknowledged_by is None) != (
            self.acknowledged_at_ms is None
        ):
            raise ValueError(
                "acknowledged_by and acknowledged_at_ms must be provided together"
            )

        if self.acknowledged_by is not None:
            _validate_text("acknowledged_by", self.acknowledged_by)
            _validate_timestamp(
                "acknowledged_at_ms", self.acknowledged_at_ms
            )

            if self.acknowledged_at_ms < self.created_at_ms:
                raise ValueError("acknowledgement cannot precede alarm creation")

            if self.acknowledged_at_ms > self.updated_at_ms:
                raise ValueError("acknowledgement cannot follow updated_at_ms")

        if self.cleared_at_ms is not None:
            _validate_timestamp("cleared_at_ms", self.cleared_at_ms)

            if self.cleared_at_ms < self.created_at_ms:
                raise ValueError("clearing cannot precede alarm creation")

            if self.cleared_at_ms > self.updated_at_ms:
                raise ValueError("clearing cannot follow updated_at_ms")

            if (
                self.acknowledged_at_ms is not None
                and self.cleared_at_ms < self.acknowledged_at_ms
            ):
                raise ValueError("clearing cannot precede acknowledgement")

        if self.shelved_until_ms is not None:
            _validate_timestamp("shelved_until_ms", self.shelved_until_ms)

        if self.state == AlarmState.ACTIVE:
            if self.acknowledged_at_ms is not None:
                raise ValueError("active alarms cannot have acknowledgement data")

            if self.cleared_at_ms is not None:
                raise ValueError("active alarms cannot have a cleared timestamp")

        elif self.state == AlarmState.ACKNOWLEDGED:
            if self.acknowledged_at_ms is None:
                raise ValueError("acknowledged alarms require acknowledgement data")

            if self.cleared_at_ms is not None:
                raise ValueError("acknowledged alarms cannot have a cleared timestamp")

        elif self.state == AlarmState.CLEARED:
            if self.cleared_at_ms is None:
                raise ValueError("cleared alarms require cleared_at_ms")

            if self.shelved_until_ms is not None:
                raise ValueError("cleared alarms cannot remain shelved")

    @property
    def is_shelved(self) -> bool:
        """Whether a shelving deadline is currently configured."""
        return self.shelved_until_ms is not None

    def is_shelved_at(self, timestamp_ms: int) -> bool:
        """Check whether shelving is active at a given timestamp."""
        _validate_timestamp("timestamp_ms", timestamp_ms)
        return (
            self.state != AlarmState.CLEARED
            and self.shelved_until_ms is not None
            and timestamp_ms < self.shelved_until_ms
        )

    def acknowledge(self, actor: str, timestamp_ms: int) -> "Alarm":
        """Acknowledge an active alarm."""
        _validate_text("actor", actor)
        _validate_timestamp("timestamp_ms", timestamp_ms)

        if self.state != AlarmState.ACTIVE:
            raise ValueError("only active alarms can be acknowledged")

        if timestamp_ms < self.updated_at_ms:
            raise ValueError("timestamp_ms cannot precede updated_at_ms")

        return replace(
            self,
            state=AlarmState.ACKNOWLEDGED,
            acknowledged_by=actor,
            acknowledged_at_ms=timestamp_ms,
            updated_at_ms=timestamp_ms,
        )

    def clear(self, timestamp_ms: int) -> "Alarm":
        """Clear an active or acknowledged alarm."""
        _validate_timestamp("timestamp_ms", timestamp_ms)

        if self.state == AlarmState.CLEARED:
            raise ValueError("alarm is already cleared")

        if timestamp_ms < self.updated_at_ms:
            raise ValueError("timestamp_ms cannot precede updated_at_ms")

        return replace(
            self,
            state=AlarmState.CLEARED,
            cleared_at_ms=timestamp_ms,
            shelved_until_ms=None,
            updated_at_ms=timestamp_ms,
        )

    def shelve(self, until_ms: int, now_ms: int) -> "Alarm":
        """Temporarily suppress an uncleared alarm."""
        _validate_timestamp("until_ms", until_ms)
        _validate_timestamp("now_ms", now_ms)

        if self.state == AlarmState.CLEARED:
            raise ValueError("cleared alarms cannot be shelved")

        if now_ms < self.updated_at_ms:
            raise ValueError("now_ms cannot precede updated_at_ms")

        if until_ms <= now_ms:
            raise ValueError("until_ms must be later than now_ms")

        return replace(
            self,
            shelved_until_ms=until_ms,
            updated_at_ms=now_ms,
        )

    def unshelve(self, timestamp_ms: int) -> "Alarm":
        """Remove the shelving deadline without changing alarm state."""
        _validate_timestamp("timestamp_ms", timestamp_ms)

        if self.state == AlarmState.CLEARED:
            raise ValueError("cleared alarms cannot be unshelved")

        if self.shelved_until_ms is None:
            raise ValueError("alarm is not shelved")

        if timestamp_ms < self.updated_at_ms:
            raise ValueError("timestamp_ms cannot precede updated_at_ms")

        return replace(
            self,
            shelved_until_ms=None,
            updated_at_ms=timestamp_ms,
        )
