
"""SQLite persistence for sensor readings."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Protocol

from predictmaint.simulator.generator import SensorReading


class ReadingStore(Protocol):
    """Persistence interface for sensor readings."""

    def save(self, reading: SensorReading) -> int: ...

    def get(self, reading_id: int) -> SensorReading | None: ...

    def list_for_point(
        self,
        machine_id: str,
        sensor: str,
        start_ms: int | None = None,
        end_ms: int | None = None,
        limit: int | None = None,
    ) -> tuple[SensorReading, ...]: ...


class SQLiteReadingStore:
    """Store sensor readings in a local SQLite database."""

    def __init__(self, database_path: str | Path) -> None:
        self._database_path = str(database_path)

        if self._database_path != ":memory:":
            Path(self._database_path).parent.mkdir(
                parents=True,
                exist_ok=True,
            )

        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS sensor_readings (
                    reading_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    machine_id TEXT NOT NULL,
                    sensor TEXT NOT NULL,
                    timestamp_ms INTEGER NOT NULL,
                    value REAL NOT NULL,
                    unit TEXT NOT NULL,
                    quantity TEXT
                )
                """
            )

            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_readings_machine_sensor_time
                ON sensor_readings(
                    machine_id,
                    sensor,
                    timestamp_ms
                )
                """
            )

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        """Open a connection and always close it after use."""
        connection = sqlite3.connect(self._database_path)
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def save(self, reading: SensorReading) -> int:
        """Insert a reading and return its database ID."""

        with self._connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO sensor_readings (
                    machine_id,
                    sensor,
                    timestamp_ms,
                    value,
                    unit,
                    quantity
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    reading.machine_id,
                    reading.sensor,
                    reading.timestamp_ms,
                    reading.value,
                    reading.unit,
                    reading.quantity,
                ),
            )

            return int(cursor.lastrowid)

    @staticmethod
    def _to_reading(row: tuple) -> SensorReading:
        return SensorReading(
            machine_id=row[0],
            sensor=row[1],
            timestamp_ms=row[2],
            value=row[3],
            unit=row[4],
            quantity=row[5],
        )

    def get(self, reading_id: int) -> SensorReading | None:
        """Retrieve one reading by its database ID."""

        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT machine_id, sensor, timestamp_ms,
                       value, unit, quantity
                FROM sensor_readings
                WHERE reading_id = ?
                """,
                (reading_id,),
            ).fetchone()

        return self._to_reading(row) if row is not None else None

    def list_for_point(
        self,
        machine_id: str,
        sensor: str,
        start_ms: int | None = None,
        end_ms: int | None = None,
        limit: int | None = None,
    ) -> tuple[SensorReading, ...]:
        """Retrieve readings for one machine and sensor."""

        if start_ms is not None and start_ms < 0:
            raise ValueError("start_ms cannot be negative")

        if end_ms is not None and end_ms < 0:
            raise ValueError("end_ms cannot be negative")

        if start_ms is not None and end_ms is not None:
            if start_ms > end_ms:
                raise ValueError("start_ms cannot exceed end_ms")

        if limit is not None and (
            not isinstance(limit, int)
            or isinstance(limit, bool)
            or limit <= 0
        ):
            raise ValueError("limit must be a positive integer")

        query = """
            SELECT machine_id, sensor, timestamp_ms,
                   value, unit, quantity
            FROM sensor_readings
            WHERE machine_id = ? AND sensor = ?
        """
        parameters: list = [machine_id, sensor]

        if start_ms is not None:
            query += " AND timestamp_ms >= ?"
            parameters.append(start_ms)

        if end_ms is not None:
            query += " AND timestamp_ms <= ?"
            parameters.append(end_ms)

        query += " ORDER BY timestamp_ms, reading_id"

        if limit is not None:
            query += " LIMIT ?"
            parameters.append(limit)

        with self._connect() as connection:
            rows = connection.execute(
                query,
                parameters,
            ).fetchall()

        return tuple(self._to_reading(row) for row in rows)


