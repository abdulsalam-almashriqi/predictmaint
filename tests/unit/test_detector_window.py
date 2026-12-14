import pytest

from predictmaint.detector.window import RollingWindow


def test_window_starts_empty() -> None:
    window = RollingWindow()

    assert window.count == 0
    assert window.values == ()
    assert not window.is_full


def test_window_stores_values_in_order() -> None:
    window = RollingWindow(capacity=3)
    window.extend([10, 20, 30])

    assert window.values == (10.0, 20.0, 30.0)
    assert window.count == 3
    assert window.is_full


def test_window_discards_oldest_value_when_full() -> None:
    window = RollingWindow(capacity=3)
    window.extend([10, 20, 30, 40])

    assert window.values == (20.0, 30.0, 40.0)


def test_window_accepts_integer_and_float_values() -> None:
    window = RollingWindow()
    window.extend([10, 2.5])

    assert window.values == (10.0, 2.5)


@pytest.mark.parametrize("capacity", [0, -1, True, 1.5])
def test_window_rejects_invalid_capacity(capacity: object) -> None:
    with pytest.raises(ValueError, match="capacity"):
        RollingWindow(capacity=capacity)


@pytest.mark.parametrize("value", [True, float("nan"), float("inf"), -float("inf"), "10"])
def test_window_rejects_invalid_values(value: object) -> None:
    window = RollingWindow()

    with pytest.raises(ValueError, match="finite"):
        window.add(value)


def test_clear_removes_all_values() -> None:
    window = RollingWindow(capacity=2)
    window.extend([10, 20])
    window.clear()

    assert window.count == 0
    assert window.values == ()
    assert not window.is_full
