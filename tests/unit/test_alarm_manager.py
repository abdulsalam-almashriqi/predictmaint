"""Tests for the in-memory alarm manager."""

import pytest

from predictmaint.alarm.manager import AlarmManager
from predictmaint.alarm.model import AlarmPriority, AlarmState


def manager() -> AlarmManager:
    identifiers = iter(("alarm-001", "alarm-002", "alarm-003"))
    return AlarmManager(id_factory=lambda: next(identifiers))


def create_alarm(
    alarm_manager: AlarmManager,
    *,
    machine_id: str = "motor-01",
    sensor: str = "temperature",
    rule_id: str = "high-temperature",
    priority: AlarmPriority = AlarmPriority.P2,
    sources: tuple[str, ...] = ("zscore",),
    timestamp_ms: int = 2_000,
):
    return alarm_manager.create_alarm(
        machine_id=machine_id,
        sensor=sensor,
        rule_id=rule_id,
        priority=priority,
        sources=sources,
        timestamp_ms=timestamp_ms,
    )


def test_creates_alarm_from_alarm_data() -> None:
    alarm = create_alarm(manager())

    assert alarm.alarm_id == "alarm-001"
    assert alarm.machine_id == "motor-01"
    assert alarm.sensor == "temperature"
    assert alarm.state == AlarmState.ACTIVE
    assert alarm.sources == ("zscore",)
    assert alarm.created_at_ms == 2_000


def test_deduplicates_open_alarms() -> None:
    alarm_manager = manager()

    first = create_alarm(alarm_manager)
    second = create_alarm(
        alarm_manager,
        timestamp_ms=3_000,
        priority=AlarmPriority.P1,
    )

    assert second is first
    assert len(alarm_manager.list_all()) == 1


def test_acknowledged_alarm_is_not_duplicated() -> None:
    alarm_manager = manager()

    created = create_alarm(alarm_manager)
    acknowledged = alarm_manager.acknowledge(
        created.alarm_id,
        actor="operator-01",
        timestamp_ms=2_500,
    )

    repeated = create_alarm(alarm_manager, timestamp_ms=3_000)

    assert acknowledged.state == AlarmState.ACKNOWLEDGED
    assert repeated is acknowledged
    assert len(alarm_manager.list_all()) == 1


def test_new_alarm_can_be_created_after_previous_alarm_is_cleared() -> None:
    alarm_manager = manager()

    first = create_alarm(alarm_manager)
    alarm_manager.clear(first.alarm_id, timestamp_ms=2_500)

    second = create_alarm(alarm_manager, timestamp_ms=3_000)

    assert second.alarm_id == "alarm-002"
    assert len(alarm_manager.list_all()) == 2


def test_different_rules_create_separate_alarms() -> None:
    alarm_manager = manager()

    first = create_alarm(alarm_manager)
    second = create_alarm(
        alarm_manager,
        rule_id="critical-temperature",
        priority=AlarmPriority.P1,
    )

    assert first.alarm_id != second.alarm_id
    assert len(alarm_manager.list_all()) == 2


def test_different_machines_create_separate_alarms() -> None:
    alarm_manager = manager()

    first = create_alarm(alarm_manager)
    second = create_alarm(alarm_manager, machine_id="motor-02")

    assert first.alarm_id != second.alarm_id
    assert len(alarm_manager.list_all()) == 2


def test_lifecycle_updates_are_stored() -> None:
    alarm_manager = manager()

    created = create_alarm(alarm_manager)
    acknowledged = alarm_manager.acknowledge(
        created.alarm_id,
        actor="operator-01",
        timestamp_ms=2_500,
    )
    shelved = alarm_manager.shelve(
        acknowledged.alarm_id,
        until_ms=5_000,
        now_ms=3_000,
    )
    unshelved = alarm_manager.unshelve(
        shelved.alarm_id,
        timestamp_ms=3_500,
    )
    cleared = alarm_manager.clear(
        unshelved.alarm_id,
        timestamp_ms=4_000,
    )

    assert alarm_manager.get(created.alarm_id) == cleared
    assert cleared.state == AlarmState.CLEARED
    assert len(alarm_manager.list_all()) == 1


def test_unknown_alarm_raises_error() -> None:
    with pytest.raises(ValueError, match="unknown alarm_id"):
        manager().acknowledge(
            "missing-alarm",
            actor="operator-01",
            timestamp_ms=2_500,
        )


def test_rejects_duplicate_alarm_identifier() -> None:
    alarm_manager = AlarmManager(id_factory=lambda: "same-id")

    create_alarm(alarm_manager)

    with pytest.raises(ValueError, match="duplicate alarm_id"):
        create_alarm(alarm_manager, machine_id="motor-02")


def test_rejects_invalid_priority() -> None:
    with pytest.raises(ValueError, match="priority must be an AlarmPriority"):
        create_alarm(manager(), priority="P2")  # type: ignore[arg-type]


def test_rejects_empty_sources() -> None:
    with pytest.raises(ValueError, match="sources must be a non-empty tuple"):
        create_alarm(manager(), sources=())


def test_rejects_invalid_timestamp() -> None:
    with pytest.raises(ValueError, match="created_at_ms must be a non-negative integer"):
        create_alarm(manager(), timestamp_ms=-1)
