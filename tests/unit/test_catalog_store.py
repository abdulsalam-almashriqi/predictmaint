import pytest

from predictmaint.common.asset_model import AssetClass
from predictmaint.common.catalog import EquipmentProfile, TagTemplate
from predictmaint.storer.catalog_store import SQLiteCatalogRegistry


@pytest.fixture
def profile():
    return EquipmentProfile(
        profile_id="pump_standard_v1",
        asset_class=AssetClass.PUMP,
        name_en="Standard Centrifugal Pump",
        name_ar="مضخة طرد مركزي قياسية",
        tags=(
            TagTemplate(
                "bearing_temperature",
                "temperature",
                "°C",
                0,
                120,
                10,
            ),
            TagTemplate(
                "vibration",
                "velocity",
                "mm/s",
                0,
                50,
                10,
            ),
        ),
    )


def test_catalog_survives_restart(tmp_path, profile):
    path = tmp_path / "catalog.db"

    first = SQLiteCatalogRegistry(path)
    first.add(profile)

    restored = SQLiteCatalogRegistry(path)

    assert restored.get(profile.profile_id) == profile
    assert restored.list_all() == (profile,)
    assert len(restored.get(profile.profile_id).tags) == 2


def test_catalog_rejects_duplicate_profile_id(tmp_path, profile):
    path = tmp_path / "catalog.db"

    first = SQLiteCatalogRegistry(path)
    first.add(profile)

    second = SQLiteCatalogRegistry(path)

    with pytest.raises(ValueError, match="already exists"):
        second.add(profile)

    assert len(second.list_all()) == 1


def test_catalog_preserves_tag_order(tmp_path, profile):
    path = tmp_path / "catalog.db"

    first = SQLiteCatalogRegistry(path)
    first.add(profile)

    restored = SQLiteCatalogRegistry(path)
    result = restored.get(profile.profile_id)

    assert [tag.name for tag in result.tags] == [
        "bearing_temperature",
        "vibration",
    ]


def test_invalid_profile_type_is_rejected(tmp_path):
    registry = SQLiteCatalogRegistry(tmp_path / "catalog.db")

    with pytest.raises(TypeError, match="EquipmentProfile"):
        registry.add("invalid")
