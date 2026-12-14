"""SQLite persistence for alarm records."""

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Protocol

from predictmaint.alarm.model import Alarm, AlarmPriority, AlarmState


class AlarmStore(Protocol):
    """Persistence interface for alarm records."""

    def save(self, alarm: Alarm) -> None: ...

    def get(self, alarm_id: str) -> Alarm | None: ...

    def list_all(self) -> tuple[Alarm, ...]: ...


class SQLiteAlarmStore:
    """Store alarm records in a local SQLite database."""

    def __init__(self, database_path: str | Path) -> None:
        self._database_path = str(database_path)

        if self._database_path != ":memory:":
            Path(self._database_path).parent.mkdir(
                parents=True, exist_ok=True
            )

        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS alarms (
                    alarm_id TEXT PRIMARY KEY,
                    machine_id TEXT NOT NULL,
                    sensor TEXT NOT NULL,
                    rule_id TEXT NOT NULL,
                    priority TEXT NOT NULL,
                    sources TEXT NOT NULL,
                    created_at_ms INTEGER NOT NULL,
                    updated_at_ms INTEGER NOT NULL,
                    state TEXT NOT NULL,
                    acknowledged_by TEXT,
                    acknowledged_at_ms INTEGER,
                    cleared_at_ms INTEGER,
                    shelved_until_ms INTEGER
                )
                """
            )

            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_alarms_machine_sensor
                ON alarms(machine_id, sensor)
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

    def save(self, alarm: Alarm) -> None:
        """Insert or update an alarm."""
        values = (
            alarm.alarm_id,
            alarm.machine_id,
            alarm.sensor,
            alarm.rule_id,
            alarm.priority.value,
            json.dumps(alarm.sources),
            alarm.created_at_ms,
            alarm.updated_at_ms,
            alarm.state.value,
            alarm.acknowledged_by,
            alarm.acknowledged_at_ms,
            alarm.cleared_at_ms,
            alarm.shelved_until_ms,
        )

        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO alarms VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
                ON CONFLICT(alarm_id) DO UPDATE SET
                    machine_id = excluded.machine_id,
                    sensor = excluded.sensor,
                    rule_id = excluded.rule_id,
                    priority = excluded.priority,
                    sources = excluded.sources,
                    created_at_ms = excluded.created_at_ms,
                    updated_at_ms = excluded.updated_at_ms,
                    state = excluded.state,
                    acknowledged_by = excluded.acknowledged_by,
                    acknowledged_at_ms = excluded.acknowledged_at_ms,
                    cleared_at_ms = excluded.cleared_at_ms,
                    shelved_until_ms = excluded.shelved_until_ms
                """,
                values,
            )

    @staticmethod
    def _to_alarm(row: tuple) -> Alarm:
        return Alarm(
            alarm_id=row[0],
            machine_id=row[1],
            sensor=row[2],
            rule_id=row[3],
            priority=AlarmPriority(row[4]),
            sources=tuple(json.loads(row[5])),
            created_at_ms=row[6],
            updated_at_ms=row[7],
            state=AlarmState(row[8]),
            acknowledged_by=row[9],
            acknowledged_at_ms=row[10],
            cleared_at_ms=row[11],
            shelved_until_ms=row[12],
        )

    def get(self, alarm_id: str) -> Alarm | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM alarms WHERE alarm_id = ?",
                (alarm_id,),
            ).fetchone()

        return self._to_alarm(row) if row is not None else None

    def list_all(self) -> tuple[Alarm, ...]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM alarms ORDER BY created_at_ms, alarm_id"
            ).fetchall()

        return tuple(self._to_alarm(row) for row in rows)
