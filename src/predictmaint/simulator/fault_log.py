"""CSV serialization for scheduled simulation fault events."""

import csv
from pathlib import Path

from predictmaint.simulator.faults import FaultEvent

FAULT_CSV_FIELDS = (
    "machine",
    "sensor",
    "kind",
    "start_ms",
    "end_ms",
)


def write_faults_csv(
    events: tuple[FaultEvent, ...],
    destination: str | Path,
) -> Path:
    """Write scheduled fault events to a CSV file."""
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=FAULT_CSV_FIELDS)
        writer.writeheader()

        for event in sorted(
            events,
            key=lambda item: (
                item.machine_id,
                item.sensor,
                item.start_ms,
                item.end_ms,
            ),
        ):
            writer.writerow(
                {
                    "machine": event.machine_id,
                    "sensor": event.sensor,
                    "kind": event.kind.value,
                    "start_ms": event.start_ms,
                    "end_ms": event.end_ms,
                }
            )

    return path
