import pytest

from predictmaint.simulator.generator import (
    DEFAULT_PROFILES,
    HealthySignalGenerator,
    SensorProfile,
)


def test_default_profiles_match_project_specification() -> None:
    profiles = {profile.name: profile for profile in DEFAULT_PROFILES}

    assert profiles["temperature"].mean == 70.0
    assert profiles["vibration"].sigma == 0.2
    assert profiles["current"].unit == "A"
    assert profiles["pressure"].mean == 5.0
    assert profiles["speed"].mean == 1480.0


def test_same_seed_and_same_sequence_produce_same_readings() -> None:
    first = HealthySignalGenerator(seed=42)
    second = HealthySignalGenerator(seed=42)

    sequence = [
        ("machine-001", "temperature", 0),
        ("machine-001", "vibration", 100),
        ("machine-001", "temperature", 200),
    ]

    first_values = [first.generate(*item).value for item in sequence]
    second_values = [second.generate(*item).value for item in sequence]

    assert first_values == second_values


def test_different_seeds_produce_different_readings() -> None:
    first = HealthySignalGenerator(seed=42)
    second = HealthySignalGenerator(seed=43)

    first_value = first.generate("machine-001", "temperature", 0).value
    second_value = second.generate("machine-001", "temperature", 0).value

    assert first_value != second_value


def test_reading_contains_machine_sensor_time_and_unit() -> None:
    generator = HealthySignalGenerator(seed=42)

    reading = generator.generate("machine-001", "temperature", 1000)

    assert reading.machine_id == "machine-001"
    assert reading.sensor == "temperature"
    assert reading.timestamp_ms == 1000
    assert reading.unit == "°C"


def test_unknown_sensor_is_rejected() -> None:
    generator = HealthySignalGenerator(seed=42)

    with pytest.raises(ValueError, match="Unknown sensor"):
        generator.generate("machine-001", "humidity", 1000)


def test_negative_timestamp_is_rejected() -> None:
    generator = HealthySignalGenerator(seed=42)

    with pytest.raises(ValueError, match="timestamp_ms"):
        generator.generate("machine-001", "temperature", -1)


def test_profile_rejects_non_positive_sigma() -> None:
    with pytest.raises(ValueError, match="sigma"):
        SensorProfile("temperature", 70, 0, "°C")
