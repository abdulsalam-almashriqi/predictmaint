"""Tests for the integrated PredictMaint runtime."""

import json

from predictmaint.application.runtime import run_demo


def test_demo_runs_detection_pipeline_and_writes_report(tmp_path) -> None:
    report = run_demo(output_dir=tmp_path)

    assert report["simulation"]["generated_readings"] == 100
    assert report["simulation"]["delivered_readings"] == 100
    assert report["detection"]["processed"] == 100
    assert report["detection"]["confirmed"] > 0
    assert report["alarm_count"] > 0

    report_path = tmp_path / "report.json"
    assert report_path.is_file()

    saved_report = json.loads(report_path.read_text(encoding="utf-8"))
    assert saved_report["project"] == "PredictMaint"
    assert saved_report["alarm_count"] == report["alarm_count"]


def test_demo_persists_alarms_in_sqlite(tmp_path) -> None:
    from predictmaint.storer.alarm_store import SQLiteAlarmStore

    database_path = tmp_path / "predictmaint.db"

    report = run_demo(
        output_dir=tmp_path / "demo",
        database_path=database_path,
    )

    restored_alarms = SQLiteAlarmStore(database_path).list_all()

    assert database_path.is_file()
    assert len(restored_alarms) == report["alarm_count"]
    assert len(restored_alarms) > 0


def test_demo_persists_sensor_readings_in_sqlite(tmp_path) -> None:
    from predictmaint.storer.reading_store import SQLiteReadingStore

    database_path = tmp_path / "predictmaint.db"

    report = run_demo(
        output_dir=tmp_path / "demo",
        database_path=database_path,
    )

    restored_readings = SQLiteReadingStore(database_path).list_for_point(
        machine_id="motor-01",
        sensor="temperature",
    )

    assert database_path.is_file()
    assert len(restored_readings) == report["simulation"]["delivered_readings"]
    assert len(restored_readings) == 100
    assert all(
        reading.machine_id == "motor-01"
        and reading.sensor == "temperature"
        for reading in restored_readings
    )

