"""Integrated simulation, detection, and alarm runtime."""

import json
from itertools import count
from pathlib import Path
from typing import Any

from predictmaint.alarm.manager import AlarmManager
from predictmaint.alarm.model import AlarmPriority
from predictmaint.application.detection_workflow import DetectionAlarmWorkflow
from predictmaint.detector.cusum import CUSUMConfig
from predictmaint.detector.engine import DetectionEngine
from predictmaint.detector.zscore import ZScoreConfig
from predictmaint.simulator.faults import FaultEvent, FaultInjector, FaultKind
from predictmaint.simulator.generator import HealthySignalGenerator
from predictmaint.simulator.runner import SimulationConfig, SimulationRunner
from predictmaint.storer.alarm_store import SQLiteAlarmStore
from predictmaint.storer.reading_store import SQLiteReadingStore


def run_demo(
    output_dir: str | Path = "artifacts/demo",
    *,
    duration_seconds: float = 10.0,
    sample_interval_ms: int = 100,
    seed: int = 42,
    database_path: str | Path | None = None,
) -> dict[str, Any]:
    """Run a deterministic end-to-end predictive-maintenance demo."""
    if duration_seconds <= 5.0:
        raise ValueError("duration_seconds must be greater than 5 seconds")

    generator = HealthySignalGenerator(seed=seed)

    faults = (
        FaultEvent(
            machine_id="motor-01",
            sensor="temperature",
            kind=FaultKind.SPIKE,
            start_ms=3_000,
            end_ms=5_000,
        ),
    )
    fault_injector = FaultInjector(faults, seed=seed)

    detector = DetectionEngine(
        zscore_config=ZScoreConfig(
            window_size=100,
            min_samples=20,
            threshold=3.0,
            k=3,
            m=5,
        ),
        cusum_config=CUSUMConfig(
            baseline_size=20,
            block_size=10,
            kappa=0.5,
            threshold=5.0,
        ),
    )

    alarm_store = (
        SQLiteAlarmStore(database_path)
        if database_path is not None
        else None
    )

    reading_store = (
        SQLiteReadingStore(database_path)
        if database_path is not None
        else None
    )

    existing_alarms = alarm_store.list_all() if alarm_store else ()
    last_identifier = max(
        (
            int(alarm.alarm_id.removeprefix("alarm-"))
            for alarm in existing_alarms
            if alarm.alarm_id.startswith("alarm-")
            and alarm.alarm_id.removeprefix("alarm-").isdigit()
        ),
        default=0,
    )

    identifier = count(last_identifier + 1)
    alarm_manager = AlarmManager(
        id_factory=lambda: f"alarm-{next(identifier):06d}",
        store=alarm_store,
    )
    workflow = DetectionAlarmWorkflow(detector, alarm_manager)

    detection_counts = {
        "processed": 0,
        "suspected": 0,
        "confirmed": 0,
        "confirmed_by_zscore": 0,
        "confirmed_by_cusum": 0,
    }

    def process_reading(reading: Any) -> None:
        if reading_store is not None:
            reading_store.save(reading)

        result = workflow.process(
            reading,
            rule_id="statistical-anomaly",
            priority=AlarmPriority.P2,
        )
        detection = result.detection

        detection_counts["processed"] += 1
        detection_counts["suspected"] += int(detection.is_suspected)
        detection_counts["confirmed"] += int(detection.is_confirmed)
        detection_counts["confirmed_by_zscore"] += int(
            "zscore" in detection.sources
        )
        detection_counts["confirmed_by_cusum"] += int(
            "cusum" in detection.sources
        )

    runner = SimulationRunner(
        generator=generator,
        on_reading=process_reading,
        sensor_names=("temperature",),
        fault_injector=fault_injector,
    )

    simulation = runner.run(
        SimulationConfig(
            machine_ids=("motor-01",),
            duration_seconds=duration_seconds,
            sample_interval_ms=sample_interval_ms,
        )
    )

    alarms = [
        {
            "alarm_id": alarm.alarm_id,
            "machine_id": alarm.machine_id,
            "sensor": alarm.sensor,
            "rule_id": alarm.rule_id,
            "priority": alarm.priority.value,
            "state": alarm.state.value,
            "sources": list(alarm.sources),
            "created_at_ms": alarm.created_at_ms,
        }
        for alarm in alarm_manager.list_all()
    ]

    report: dict[str, Any] = {
        "project": "PredictMaint",
        "seed": seed,
        "configuration": {
            "duration_seconds": duration_seconds,
            "sample_interval_ms": sample_interval_ms,
            "machine_ids": ["motor-01"],
            "sensors": ["temperature"],
        },
        "simulation": {
            "generated_readings": simulation.generated_readings_count,
            "delivered_readings": simulation.readings_count,
            "dropped_readings": simulation.dropped_readings_count,
            "simulated_duration_seconds": simulation.simulated_duration_seconds,
            "wall_duration_seconds": simulation.wall_duration_seconds,
            "achieved_rate_per_second": simulation.achieved_rate_per_second,
        },
        "detection": detection_counts,
        "fault_events": [
            {
                "machine_id": event.machine_id,
                "sensor": event.sensor,
                "kind": event.kind.value,
                "start_ms": event.start_ms,
                "end_ms": event.end_ms,
            }
            for event in faults
        ],
        "alarms": alarms,
        "alarm_count": len(alarms),
    }

    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    report_path = destination / "report.json"
    report_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    report["report_path"] = str(report_path)

    return report
