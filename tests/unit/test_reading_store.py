
"""Tests for persistent SQLite sensor reading storage."""

from predictmaint.simulator.generator import SensorReading
from predictmaint.storer.reading_store import SQLiteReadingStore


def test_reading_survives_store_restart(tmp_path):
    database_path = tmp_path / "readings.db"

    first_store = SQLiteReadingStore(database_path)

    reading = SensorReading(
        machine_id="motor-01",
        sensor="temperature",
        timestamp_ms=2_000,
        value=75.5,
        unit="°C",
        quantity="temperature",
    )

    reading_id = first_store.save(reading)

    second_store = SQLiteReadingStore(database_path)

    restored = second_store.get(reading_id)

    assert restored == reading


def test_readings_with_same_timestamp_are_preserved(tmp_path):
    store = SQLiteReadingStore(tmp_path / "readings.db")

    first = SensorReading(
        machine_id="motor-01",
        sensor="temperature",
        timestamp_ms=2_000,
        value=75.0,
        unit="°C",
        quantity="temperature",
    )

    second = SensorReading(
        machine_id="motor-01",
        sensor="temperature",
        timestamp_ms=2_000,
        value=80.0,
        unit="°C",
        quantity="temperature",
    )

    first_id = store.save(first)
    second_id = store.save(second)

    assert first_id != second_id
    assert store.get(first_id) == first
    assert store.get(second_id) == second


def test_list_for_point_filters_by_machine_and_sensor(tmp_path):
    store = SQLiteReadingStore(tmp_path / "readings.db")

    readings = (
        SensorReading("motor-01", "temperature", 1_000, 70.0, "°C"),
        SensorReading("motor-01", "temperature", 2_000, 75.0, "°C"),
        SensorReading("motor-01", "vibration", 2_000, 2.5, "mm/s"),
        SensorReading("motor-02", "temperature", 2_000, 80.0, "°C"),
    )

    for reading in readings:
        store.save(reading)

    result = store.list_for_point("motor-01", "temperature")

    assert result == readings[:2]


def test_list_for_point_filters_by_time_and_limit(tmp_path):
    store = SQLiteReadingStore(tmp_path / "readings.db")

    for timestamp, value in (
        (1_000, 70.0),
        (2_000, 75.0),
        (3_000, 80.0),
        (4_000, 85.0),
    ):
        store.save(
            SensorReading(
                machine_id="motor-01",
                sensor="temperature",
                timestamp_ms=timestamp,
                value=value,
                unit="°C",
            )
        )

    result = store.list_for_point(
        machine_id="motor-01",
        sensor="temperature",
        start_ms=2_000,
        end_ms=4_000,
        limit=2,
    )

    assert [reading.timestamp_ms for reading in result] == [
        2_000,
        3_000,
    ]
