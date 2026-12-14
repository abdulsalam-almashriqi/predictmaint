import pytest

from predictmaint.common.asset_model import AssetClass
from predictmaint.common.catalog import EquipmentProfile, TagTemplate


@pytest.fixture
def pump_profile() -> EquipmentProfile:
    return EquipmentProfile(
        profile_id="centrifugal_pump_v1",
        asset_class=AssetClass.PUMP,
        name_en="Centrifugal Pump",
        name_ar="مضخة طرد مركزي",
        tags=(
            TagTemplate(
                name="bearing_temperature",
                quantity="temperature",
                unit="°C",
                min_valid=0,
                max_valid=120,
                sample_hz=10,
            ),
            TagTemplate(
                name="vibration",
                quantity="velocity",
                unit="mm/s",
                min_valid=0,
                max_valid=50,
                sample_hz=10,
            ),
            TagTemplate(
                name="discharge_pressure",
                quantity="pressure",
                unit="bar",
                min_valid=0,
                max_valid=20,
                sample_hz=5,
            ),
        ),
    )


def test_equipment_profile_accepts_valid_definition(
    pump_profile: EquipmentProfile,
) -> None:
    assert pump_profile.asset_class == AssetClass.PUMP
    assert len(pump_profile.tags) == 3


def test_tag_template_rejects_invalid_range() -> None:
    with pytest.raises(ValueError, match="min_valid"):
        TagTemplate(
            "temperature",
            "temperature",
            "°C",
            min_valid=120,
            max_valid=0,
        )


@pytest.mark.parametrize("sample_hz", [0, -1, float("inf"), float("nan")])
def test_tag_template_rejects_invalid_sample_rate(
    sample_hz: float,
) -> None:
    with pytest.raises(ValueError, match="sample_hz"):
        TagTemplate(
            "temperature",
            "temperature",
            "°C",
            sample_hz=sample_hz,
        )


def test_tag_template_rejects_empty_name() -> None:
    with pytest.raises(ValueError, match="name"):
        TagTemplate("", "temperature", "°C")


def test_equipment_profile_rejects_empty_tags() -> None:
    with pytest.raises(ValueError, match="non-empty tuple"):
        EquipmentProfile(
            "pump_v1",
            AssetClass.PUMP,
            "Pump",
            "مضخة",
            (),
        )


def test_equipment_profile_rejects_duplicate_tag_names() -> None:
    with pytest.raises(ValueError, match="unique"):
        EquipmentProfile(
            "pump_v1",
            AssetClass.PUMP,
            "Pump",
            "مضخة",
            (
                TagTemplate("temperature", "temperature", "°C"),
                TagTemplate("Temperature", "temperature", "°C"),
            ),
        )


def test_equipment_profile_allows_same_tag_name_in_different_profiles(
    pump_profile: EquipmentProfile,
) -> None:
    motor_profile = EquipmentProfile(
        profile_id="induction_motor_v1",
        asset_class=AssetClass.MOTOR,
        name_en="Induction Motor",
        name_ar="محرك حثي",
        tags=(
            TagTemplate("bearing_temperature", "temperature", "°C"),
        ),
    )

    assert pump_profile.tags[0].name == motor_profile.tags[0].name


def test_equipment_profile_rejects_wrong_tag_type() -> None:
    with pytest.raises(ValueError, match="TagTemplate"):
        EquipmentProfile(
            "pump_v1",
            AssetClass.PUMP,
            "Pump",
            "مضخة",
            ("temperature",),  # type: ignore[arg-type]
        )


def test_catalog_registry_adds_and_retrieves_profile(
    pump_profile: EquipmentProfile,
) -> None:
    from predictmaint.common.catalog_registry import CatalogRegistry

    registry = CatalogRegistry()
    registry.add(pump_profile)

    assert registry.get("centrifugal_pump_v1") == pump_profile


def test_catalog_registry_rejects_duplicate_profile_id(
    pump_profile: EquipmentProfile,
) -> None:
    from predictmaint.common.catalog_registry import CatalogRegistry

    registry = CatalogRegistry()
    registry.add(pump_profile)

    duplicate = EquipmentProfile(
        profile_id="centrifugal_pump_v1",
        asset_class=AssetClass.PUMP,
        name_en="Another Pump",
        name_ar="مضخة أخرى",
        tags=(TagTemplate("pressure", "pressure", "bar"),),
    )

    with pytest.raises(ValueError, match="already exists"):
        registry.add(duplicate)

    assert len(registry) == 1


def test_catalog_registry_lists_profiles_by_class(
    pump_profile: EquipmentProfile,
) -> None:
    from predictmaint.common.catalog_registry import CatalogRegistry

    registry = CatalogRegistry()
    registry.add(pump_profile)

    motor_profile = EquipmentProfile(
        profile_id="induction_motor_v1",
        asset_class=AssetClass.MOTOR,
        name_en="Induction Motor",
        name_ar="محرك حثي",
        tags=(TagTemplate("current", "current", "A"),),
    )
    registry.add(motor_profile)

    pumps = registry.profiles_for_class(AssetClass.PUMP)
    motors = registry.profiles_for_class(AssetClass.MOTOR)

    assert pumps == (pump_profile,)
    assert motors == (motor_profile,)


def test_catalog_registry_returns_empty_tuple_for_unknown_class() -> None:
    from predictmaint.common.catalog_registry import CatalogRegistry

    registry = CatalogRegistry()

    assert registry.profiles_for_class(AssetClass.PUMP) == ()


def test_catalog_registry_rejects_unknown_profile() -> None:
    from predictmaint.common.catalog_registry import CatalogRegistry

    registry = CatalogRegistry()

    with pytest.raises(KeyError, match="Unknown equipment profile"):
        registry.get("missing_profile")


def test_catalog_registry_rejects_wrong_profile_type() -> None:
    from predictmaint.common.catalog_registry import CatalogRegistry

    registry = CatalogRegistry()

    with pytest.raises(TypeError, match="EquipmentProfile"):
        registry.add("not-a-profile")  # type: ignore[arg-type]
