"""Tests for persistent SQLite alarm storage."""

from predictmaint.alarm.manager import AlarmManager
from predictmaint.alarm.model import AlarmPriority, AlarmState
from predictmaint.storer.alarm_store import SQLiteAlarmStore


def create_manager(database_path, identifiers):
    store = SQLiteAlarmStore(database_path)
    return AlarmManager(
        id_factory=lambda: next(identifiers),
        store=store,
    )


def test_alarm_survives_manager_restart(tmp_path):
    database_path = tmp_path / "alarms.db"

    first_manager = create_manager(
        database_path,
        iter(("alarm-001",)),
    )

    created = first_manager.create_alarm(
        machine_id="motor-01",
        sensor="temperature",
        rule_id="high-temperature",
        priority=AlarmPriority.P2,
        sources=("zscore", "cusum"),
        timestamp_ms=2_000,
    )

    second_manager = create_manager(
        database_path,
        iter(("alarm-002",)),
    )

    restored = second_manager.get("alarm-001")

    assert restored == created
    assert restored.sources == ("zscore", "cusum")


def test_alarm_lifecycle_updates_survive_restart(tmp_path):
    database_path = tmp_path / "alarms.db"

    first_manager = create_manager(
        database_path,
        iter(("alarm-001",)),
    )

    created = first_manager.create_alarm(
        machine_id="motor-01",
        sensor="temperature",
        rule_id="high-temperature",
        priority=AlarmPriority.P2,
        sources=("zscore",),
        timestamp_ms=2_000,
    )

    first_manager.acknowledge(
        created.alarm_id,
        actor="operator-01",
        timestamp_ms=2_500,
    )

    first_manager.clear(
        created.alarm_id,
        timestamp_ms=3_000,
    )

    second_manager = create_manager(
        database_path,
        iter(("alarm-002",)),
    )

    restored = second_manager.get(created.alarm_id)

    assert restored is not None
    assert restored.state == AlarmState.CLEARED
    assert restored.acknowledged_by == "operator-01"
    assert restored.acknowledged_at_ms == 2_500
    assert restored.cleared_at_ms == 3_000


def test_list_all_restores_all_alarms(tmp_path):
    database_path = tmp_path / "alarms.db"

    alarm_manager = create_manager(
        database_path,
        iter(("alarm-001", "alarm-002")),
    )

    for machine_id in ("motor-01", "motor-02"):
        alarm_manager.create_alarm(
            machine_id=machine_id,
            sensor="temperature",
            rule_id="high-temperature",
            priority=AlarmPriority.P2,
            sources=("zscore",),
            timestamp_ms=2_000,
        )

    restored_manager = create_manager(
        database_path,
        iter(("alarm-003",)),
    )

    alarms = restored_manager.list_all()

    assert len(alarms) == 2
    assert {alarm.machine_id for alarm in alarms} == {
        "motor-01",
        "motor-02",
    }
