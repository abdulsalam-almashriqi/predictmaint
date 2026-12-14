import pytest

from predictmaint.common.asset_model import (
    Area,
    Asset,
    AssetClass,
    Site,
)
from predictmaint.common.catalog import EquipmentProfile, TagTemplate
from predictmaint.common.catalog_registry import CatalogRegistry
from predictmaint.common.provisioning import AssetProvisioner
from predictmaint.common.registry import AssetRegistry


@pytest.fixture
def setup_system() -> tuple[AssetRegistry, CatalogRegistry, EquipmentProfile]:
    assets = AssetRegistry()
    assets.add_site(
        Site("site-001", "Main Plant", "المصنع الرئيسي", "Asia/Aden")
    )
    assets.add_area(
        Area("area-001", "site-001", "Production", "الإنتاج")
    )

    profile = EquipmentProfile(
        profile_id="centrifugal_pump_v1",
        asset_class=AssetClass.PUMP,
        name_en="Centrifugal Pump",
        name_ar="مضخة طرد مركزي",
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
            TagTemplate(
                "pressure",
                "pressure",
                "bar",
                0,
                20,
                5,
            ),
        ),
    )

    catalogs = CatalogRegistry()
    catalogs.add(profile)

    return assets, catalogs, profile


def test_provisioner_creates_asset_and_tags(
    setup_system: tuple[AssetRegistry, CatalogRegistry, EquipmentProfile],
) -> None:
    assets, catalogs, profile = setup_system
    provisioner = AssetProvisioner(assets, catalogs)

    asset = Asset(
        "pump-001",
        "area-001",
        AssetClass.PUMP,
        "Water Pump",
        "مضخة مياه",
    )

    result = provisioner.provision(asset, profile.profile_id)

    assert result.asset.profile_id == profile.profile_id
    assert result.asset.id == "pump-001"
    assert len(result.tags) == 3
    assert len(assets.list_assets()) == 1
    assert len(assets.list_tags()) == 3


def test_provisioner_copies_tag_specifications(
    setup_system: tuple[AssetRegistry, CatalogRegistry, EquipmentProfile],
) -> None:
    assets, catalogs, profile = setup_system
    provisioner = AssetProvisioner(assets, catalogs)

    asset = Asset(
        "pump-001",
        "area-001",
        AssetClass.PUMP,
        "Water Pump",
        "مضخة مياه",
    )

    result = provisioner.provision(asset, profile.profile_id)

    temperature = result.tags[0]

    assert temperature.name == "bearing_temperature"
    assert temperature.quantity == "temperature"
    assert temperature.unit == "°C"
    assert temperature.min_valid == 0
    assert temperature.max_valid == 120
    assert temperature.sample_hz == 10


def test_provisioner_assigns_unique_tag_ids_across_assets(
    setup_system: tuple[AssetRegistry, CatalogRegistry, EquipmentProfile],
) -> None:
    assets, catalogs, profile = setup_system
    provisioner = AssetProvisioner(assets, catalogs)

    first = Asset(
        "pump-001", "area-001", AssetClass.PUMP, "Pump 1", "مضخة 1"
    )
    second = Asset(
        "pump-002", "area-001", AssetClass.PUMP, "Pump 2", "مضخة 2"
    )

    first_result = provisioner.provision(first, profile.profile_id)
    second_result = provisioner.provision(second, profile.profile_id)

    first_ids = {tag.id for tag in first_result.tags}
    second_ids = {tag.id for tag in second_result.tags}

    assert first_ids.isdisjoint(second_ids)


def test_provisioner_rejects_asset_class_mismatch(
    setup_system: tuple[AssetRegistry, CatalogRegistry, EquipmentProfile],
) -> None:
    assets, catalogs, profile = setup_system
    provisioner = AssetProvisioner(assets, catalogs)

    motor = Asset(
        "motor-001",
        "area-001",
        AssetClass.MOTOR,
        "Motor",
        "محرك",
    )

    with pytest.raises(ValueError, match="does not match"):
        provisioner.provision(motor, profile.profile_id)

    assert assets.list_assets() == ()
    assert assets.list_tags() == ()


def test_provisioner_rejects_unknown_area(
    setup_system: tuple[AssetRegistry, CatalogRegistry, EquipmentProfile],
) -> None:
    assets, catalogs, profile = setup_system
    provisioner = AssetProvisioner(assets, catalogs)

    asset = Asset(
        "pump-001",
        "missing-area",
        AssetClass.PUMP,
        "Pump",
        "مضخة",
    )

    with pytest.raises(KeyError, match="Unknown area"):
        provisioner.provision(asset, profile.profile_id)

    assert assets.list_assets() == ()
    assert assets.list_tags() == ()


def test_provisioner_rejects_duplicate_asset(
    setup_system: tuple[AssetRegistry, CatalogRegistry, EquipmentProfile],
) -> None:
    assets, catalogs, profile = setup_system
    provisioner = AssetProvisioner(assets, catalogs)

    asset = Asset(
        "pump-001",
        "area-001",
        AssetClass.PUMP,
        "Pump",
        "مضخة",
    )

    provisioner.provision(asset, profile.profile_id)

    with pytest.raises(ValueError, match="Asset already exists"):
        provisioner.provision(asset, profile.profile_id)

    assert len(assets.list_assets()) == 1
    assert len(assets.list_tags()) == 3


def test_provisioner_rejects_unknown_profile(
    setup_system: tuple[AssetRegistry, CatalogRegistry, EquipmentProfile],
) -> None:
    assets, catalogs, _ = setup_system
    provisioner = AssetProvisioner(assets, catalogs)

    asset = Asset(
        "pump-001",
        "area-001",
        AssetClass.PUMP,
        "Pump",
        "مضخة",
    )

    with pytest.raises(KeyError, match="Unknown equipment profile"):
        provisioner.provision(asset, "unknown_profile")

    assert assets.list_assets() == ()


def test_provisioner_rejects_conflicting_asset_profile(
    setup_system: tuple[AssetRegistry, CatalogRegistry, EquipmentProfile],
) -> None:
    assets, catalogs, profile = setup_system
    provisioner = AssetProvisioner(assets, catalogs)

    asset = Asset(
        "pump-001",
        "area-001",
        AssetClass.PUMP,
        "Pump",
        "مضخة",
        profile_id="another_profile",
    )

    with pytest.raises(ValueError, match="profile_id"):
        provisioner.provision(asset, profile.profile_id)

    assert assets.list_assets() == ()
