import pytest

from predictmaint.simulator.generator import (
    HealthySignalGenerator,
    SensorProfile,
)


def test_point_profile_overrides_global_profile() -> None:
    custom_profile = SensorProfile(
        name="temperature",
        mean=100.0,
        sigma=0.01,
        unit="°C",
        quantity="temperature",
    )

    generator = HealthySignalGenerator(
        seed=42,
        point_profiles={
            ("motor-001", "temperature"): custom_profile,
        },
    )

    reading = generator.generate("motor-001", "temperature", 0)

    assert generator.profile_for("motor-001", "temperature") is custom_profile
    assert reading.unit == "°C"
    assert reading.quantity == "temperature"
    assert 96.0 < reading.value < 104.0


def test_point_profile_only_affects_its_machine() -> None:
    custom_profile = SensorProfile(
        name="temperature",
        mean=100.0,
        sigma=0.01,
        unit="°C",
    )

    generator = HealthySignalGenerator(
        seed=42,
        point_profiles={
            ("motor-001", "temperature"): custom_profile,
        },
    )

    custom_reading = generator.generate("motor-001", "temperature", 0)
    default_reading = generator.generate("motor-002", "temperature", 0)

    assert 96.0 < custom_reading.value < 104.0
    assert 60.0 < default_reading.value < 80.0


def test_sensor_random_streams_are_independent() -> None:
    first_generator = HealthySignalGenerator(seed=42)
    second_generator = HealthySignalGenerator(seed=42)

    first_generator.generate("motor-001", "vibration", 0)
    first_temperature = first_generator.generate(
        "motor-001", "temperature", 0
    )

    second_temperature = second_generator.generate(
        "motor-001", "temperature", 0
    )

    assert first_temperature.value == second_temperature.value


def test_same_seed_produces_same_reading_sequence() -> None:
    first_generator = HealthySignalGenerator(seed=123)
    second_generator = HealthySignalGenerator(seed=123)

    first_readings = [
        first_generator.generate("motor-001", "temperature", timestamp)
        for timestamp in (0, 100, 200, 300)
    ]
    second_readings = [
        second_generator.generate("motor-001", "temperature", timestamp)
        for timestamp in (0, 100, 200, 300)
    ]

    assert first_readings == second_readings


def test_point_profile_requires_matching_sensor_name() -> None:
    profile = SensorProfile(
        name="pressure",
        mean=5.0,
        sigma=0.1,
        unit="bar",
    )

    with pytest.raises(ValueError, match="profile name must match"):
        HealthySignalGenerator(
            seed=42,
            point_profiles={
                ("pump-001", "temperature"): profile,
            },
        )


def test_unknown_sensor_is_rejected() -> None:
    generator = HealthySignalGenerator(seed=42)

    with pytest.raises(ValueError, match="Unknown sensor"):
        generator.generate("motor-001", "humidity", 0)
