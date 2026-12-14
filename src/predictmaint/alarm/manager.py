"""In-memory alarm management and lifecycle coordination."""

from collections.abc import Callable

from predictmaint.alarm.model import Alarm, AlarmPriority, AlarmState
from predictmaint.storer.alarm_store import AlarmStore


class AlarmManager:
    """Manage alarm creation, deduplication, and lifecycle transitions.

    This implementation stores alarms in memory only.
    It does not provide persistence or thread safety.
    """

    def __init__(
        self,
        id_factory: Callable[[], str],
        store: AlarmStore | None = None,
    ) -> None:
        self._id_factory = id_factory
        self._store = store
        self._alarms: dict[str, Alarm] = {}
        if self._store is not None:
            self._alarms = {
                alarm.alarm_id: alarm
                for alarm in self._store.list_all()
            }

    @staticmethod
    def _deduplication_key(
        machine_id: str,
        sensor: str,
        rule_id: str,
    ) -> tuple[str, str, str]:
        return machine_id, sensor, rule_id

    def _find_open_alarm(
        self,
        machine_id: str,
        sensor: str,
        rule_id: str,
    ) -> Alarm | None:
        key = self._deduplication_key(machine_id, sensor, rule_id)

        for alarm in self._alarms.values():
            if alarm.state == AlarmState.CLEARED:
                continue

            alarm_key = self._deduplication_key(
                alarm.machine_id,
                alarm.sensor,
                alarm.rule_id,
            )

            if alarm_key == key:
                return alarm

        return None

    def create_alarm(
        self,
        machine_id: str,
        sensor: str,
        rule_id: str,
        priority: AlarmPriority,
        sources: tuple[str, ...],
        timestamp_ms: int,
    ) -> Alarm:
        """Create an alarm, returning an existing open duplicate if present."""
        if not isinstance(priority, AlarmPriority):
            raise ValueError("priority must be an AlarmPriority")

        existing = self._find_open_alarm(machine_id, sensor, rule_id)
        if existing is not None:
            return existing

        alarm_id = self._id_factory()

        if alarm_id in self._alarms:
            raise ValueError(f"duplicate alarm_id: {alarm_id}")

        alarm = Alarm(
            alarm_id=alarm_id,
            machine_id=machine_id,
            sensor=sensor,
            rule_id=rule_id,
            priority=priority,
            sources=sources,
            created_at_ms=timestamp_ms,
            updated_at_ms=timestamp_ms,
        )

        if self._store is not None:
            self._store.save(alarm)
        self._alarms[alarm_id] = alarm
        return alarm

    def get(self, alarm_id: str) -> Alarm | None:
        """Return an alarm by its identifier."""
        return self._alarms.get(alarm_id)

    def list_all(self) -> tuple[Alarm, ...]:
        """Return all alarms, including cleared historical alarms."""
        return tuple(self._alarms.values())

    def acknowledge(
        self,
        alarm_id: str,
        actor: str,
        timestamp_ms: int,
    ) -> Alarm:
        """Acknowledge an active alarm."""
        alarm = self._require_alarm(alarm_id)
        updated = alarm.acknowledge(actor, timestamp_ms)
        if self._store is not None:
            self._store.save(updated)
        self._alarms[alarm_id] = updated
        return updated

    def clear(self, alarm_id: str, timestamp_ms: int) -> Alarm:
        """Clear an alarm."""
        alarm = self._require_alarm(alarm_id)
        updated = alarm.clear(timestamp_ms)
        if self._store is not None:
            self._store.save(updated)
        self._alarms[alarm_id] = updated
        return updated

    def shelve(
        self,
        alarm_id: str,
        until_ms: int,
        now_ms: int,
    ) -> Alarm:
        """Temporarily shelve an alarm."""
        alarm = self._require_alarm(alarm_id)
        updated = alarm.shelve(until_ms, now_ms)
        if self._store is not None:
            self._store.save(updated)
        self._alarms[alarm_id] = updated
        return updated

    def unshelve(self, alarm_id: str, timestamp_ms: int) -> Alarm:
        """Remove shelving from an alarm."""
        alarm = self._require_alarm(alarm_id)
        updated = alarm.unshelve(timestamp_ms)
        if self._store is not None:
            self._store.save(updated)
        self._alarms[alarm_id] = updated
        return updated

    def _require_alarm(self, alarm_id: str) -> Alarm:
        alarm = self.get(alarm_id)

        if alarm is None:
            raise ValueError(f"unknown alarm_id: {alarm_id}")

        return alarm
