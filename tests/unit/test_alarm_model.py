from dataclasses import FrozenInstanceError, replace

import pytest

from predictmaint.alarm.model import Alarm, AlarmPriority, AlarmState


def alarm() -> Alarm:
    return Alarm(
        alarm_id="alarm-001",
        machine_id="motor-01",
        sensor="temperature",
        rule_id="high-temperature",
        priority=AlarmPriority.P2,
        sources=("zscore", "cusum"),
        created_at_ms=1_000,
        updated_at_ms=1_000,
    )


def test_new_alarm_starts_active() -> None:
    item = alarm()

    assert item.state == AlarmState.ACTIVE
    assert item.acknowledged_by is None
    assert item.cleared_at_ms is None
    assert not item.is_shelved


def test_acknowledge_changes_state_and_records_actor() -> None:
    item = alarm().acknowledge("operator-01", 2_000)

    assert item.state == AlarmState.ACKNOWLEDGED
    assert item.acknowledged_by == "operator-01"
    assert item.acknowledged_at_ms == 2_000
    assert item.updated_at_ms == 2_000


def test_active_alarm_can_be_cleared() -> None:
    item = alarm().clear(2_000)

    assert item.state == AlarmState.CLEARED
    assert item.cleared_at_ms == 2_000


def test_acknowledged_alarm_can_be_cleared() -> None:
    item = alarm().acknowledge("operator-01", 2_000).clear(3_000)

    assert item.state == AlarmState.CLEARED
    assert item.acknowledged_by == "operator-01"
    assert item.cleared_at_ms == 3_000


def test_shelving_does_not_change_lifecycle_state() -> None:
    item = alarm().shelve(until_ms=10_000, now_ms=2_000)

    assert item.state == AlarmState.ACTIVE
    assert item.is_shelved
    assert item.is_shelved_at(9_999)
    assert not item.is_shelved_at(10_000)


def test_shelving_preserves_acknowledged_state() -> None:
    item = (
        alarm()
        .acknowledge("operator-01", 2_000)
        .shelve(until_ms=10_000, now_ms=3_000)
    )

    assert item.state == AlarmState.ACKNOWLEDGED
    assert item.is_shelved


def test_unshelve_preserves_lifecycle_state() -> None:
    item = alarm().shelve(10_000, 2_000).unshelve(3_000)

    assert item.state == AlarmState.ACTIVE
    assert not item.is_shelved


def test_clear_removes_shelving() -> None:
    item = alarm().shelve(10_000, 2_000).clear(3_000)

    assert item.state == AlarmState.CLEARED
    assert not item.is_shelved


def test_alarm_is_immutable() -> None:
    item = alarm()

    with pytest.raises(FrozenInstanceError):
        item.state = AlarmState.CLEARED  # type: ignore[misc]


def test_cannot_acknowledge_non_active_alarm() -> None:
    item = alarm().acknowledge("operator-01", 2_000)

    with pytest.raises(ValueError):
        item.acknowledge("operator-02", 3_000)


def test_cannot_clear_alarm_twice() -> None:
    item = alarm().clear(2_000)

    with pytest.raises(ValueError):
        item.clear(3_000)


def test_cannot_shelve_cleared_alarm() -> None:
    item = alarm().clear(2_000)

    with pytest.raises(ValueError):
        item.shelve(10_000, 3_000)


def test_cannot_shelve_until_past_or_current_time() -> None:
    with pytest.raises(ValueError):
        alarm().shelve(until_ms=2_000, now_ms=2_000)


def test_rejects_invalid_sources() -> None:
    with pytest.raises(ValueError):
        Alarm(
            alarm_id="alarm-001",
            machine_id="motor-01",
            sensor="temperature",
            rule_id="high-temperature",
            priority=AlarmPriority.P2,
            sources=(),
            created_at_ms=1_000,
            updated_at_ms=1_000,
        )


def test_rejects_acknowledged_state_without_actor() -> None:
    with pytest.raises(ValueError):
        Alarm(
            alarm_id="alarm-001",
            machine_id="motor-01",
            sensor="temperature",
            rule_id="high-temperature",
            priority=AlarmPriority.P2,
            sources=("zscore",),
            created_at_ms=1_000,
            updated_at_ms=2_000,
            state=AlarmState.ACKNOWLEDGED,
        )


def test_rejects_acknowledgement_actor_without_timestamp() -> None:
    with pytest.raises(ValueError, match="provided together"):
        replace(alarm(), acknowledged_by="operator-01")


def test_rejects_acknowledgement_timestamp_without_actor() -> None:
    with pytest.raises(ValueError, match="provided together"):
        replace(alarm(), acknowledged_at_ms=2_000)


def test_rejects_clearing_before_acknowledgement() -> None:
    acknowledged = alarm().acknowledge("operator-01", 2_000)

    with pytest.raises(ValueError, match="cannot precede acknowledgement"):
        replace(
            acknowledged,
            state=AlarmState.CLEARED,
            cleared_at_ms=1_500,
            updated_at_ms=2_000,
        )


def test_rejects_shelving_data_on_cleared_alarm() -> None:
    with pytest.raises(ValueError, match="cannot remain shelved"):
        replace(
            alarm(),
            state=AlarmState.CLEARED,
            cleared_at_ms=2_000,
            updated_at_ms=2_000,
            shelved_until_ms=10_000,
        )
