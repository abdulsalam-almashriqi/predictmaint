"""Tests for simulation using registered asset measurement points."""

from predictmaint.common.asset_model import (
    Area,
    Asset,
    AssetClass,
    Site,
    Tag,
)
from predictmaint.common.registry import AssetRegistry
from predictmaint.simulator.generator import HealthySignalGenerator
from predictmaint.simulator.runner import SimulationConfig, SimulationRunner


def build_registry() -> AssetRegistry:
    registry = AssetRegistry()
    registry.add_site(Site("site-1", "Factory", "مصنع", "Asia/Aden"))
    registry.add_area(Area("area-1", "site-1", "Production", "الإنتاج"))
    registry.add_asset(
        Asset(
            "motor-1",
            "area-1",
            AssetClass.MOTOR,
            "Motor 1",
            "محرك 1",
        )
    )
    registry.add_tag(
        Tag(
            id=1,
            asset_id="motor-1",
            name="temperature",
            quantity="temperature",
            unit="degC",
        )
    )
    registry.add_tag(
        Tag(
            id=2,
            asset_id="motor-1",
            name="vibration",
            quantity="velocity",
            unit="mm/s",
        )
    )
    return registry


def test_runner_generates_only_registered_asset_tags() -> None:
    received = []
    runner = SimulationRunner(
        generator=HealthySignalGenerator(seed=42),
        on_reading=received.append,
        asset_registry=build_registry(),
    )

    result = runner.run(
        SimulationConfig(
            machine_ids=("motor-1",),
            duration_seconds=0.2,
            sample_interval_ms=100,
        )
    )

    assert result.generated_readings_count == 4
    assert {reading.sensor for reading in received} == {
        "temperature",
        "vibration",
    }


def test_runner_uses_tag_quantity_and_unit() -> None:
    received = []
    runner = SimulationRunner(
        generator=HealthySignalGenerator(seed=42),
        on_reading=received.append,
        asset_registry=build_registry(),
    )

    runner.run(
        SimulationConfig(
            machine_ids=("motor-1",),
            duration_seconds=0.1,
            sample_interval_ms=100,
        )
    )

    readings = {reading.sensor: reading for reading in received}

    assert readings["temperature"].unit == "degC"
    assert readings["temperature"].quantity == "temperature"
    assert readings["vibration"].unit == "mm/s"
    assert readings["vibration"].quantity == "velocity"
