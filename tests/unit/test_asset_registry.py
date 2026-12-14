import pytest

from predictmaint.common.asset_model import Area, Asset, AssetClass, Site, Tag
from predictmaint.common.registry import AssetRegistry


@pytest.fixture
def registry() -> AssetRegistry:
    result = AssetRegistry()
    result.add_site(
        Site("site-001", "Main Plant", "المصنع الرئيسي", "Asia/Aden")
    )
    result.add_area(
        Area("area-001", "site-001", "Production", "الإنتاج")
    )
    result.add_asset(
        Asset(
            "pump-001",
            "area-001",
            AssetClass.PUMP,
            "Water Pump",
            "مضخة مياه",
        )
    )
    return result


def test_add_and_retrieve_site(registry: AssetRegistry) -> None:
    site = registry.get_site("site-001")

    assert site.name_en == "Main Plant"


def test_area_requires_existing_site() -> None:
    registry = AssetRegistry()
    area = Area("area-001", "missing-site", "Production", "الإنتاج")

    with pytest.raises(ValueError, match="Unknown site"):
        registry.add_area(area)

    assert registry.list_areas() == ()


def test_asset_requires_existing_area() -> None:
    registry = AssetRegistry()
    asset = Asset(
        "pump-001",
        "missing-area",
        AssetClass.PUMP,
        "Pump",
        "مضخة",
    )

    with pytest.raises(ValueError, match="Unknown area"):
        registry.add_asset(asset)

    assert registry.list_assets() == ()


def test_tag_requires_existing_asset() -> None:
    registry = AssetRegistry()
    tag = Tag(1, "missing-asset", "temperature", "temperature", "°C")

    with pytest.raises(ValueError, match="Unknown asset"):
        registry.add_tag(tag)

    assert registry.list_tags() == ()


def test_duplicate_site_is_rejected(registry: AssetRegistry) -> None:
    duplicate = Site(
        "site-001",
        "Another Plant",
        "مصنع آخر",
        "Asia/Aden",
    )

    with pytest.raises(ValueError, match="Site already exists"):
        registry.add_site(duplicate)

    assert len(registry.list_sites()) == 1


def test_duplicate_area_is_rejected(registry: AssetRegistry) -> None:
    duplicate = Area(
        "area-001",
        "site-001",
        "Another Area",
        "منطقة أخرى",
    )

    with pytest.raises(ValueError, match="Area already exists"):
        registry.add_area(duplicate)

    assert len(registry.list_areas()) == 1


def test_duplicate_asset_is_rejected(registry: AssetRegistry) -> None:
    duplicate = Asset(
        "pump-001",
        "area-001",
        AssetClass.PUMP,
        "Another Pump",
        "مضخة أخرى",
    )

    with pytest.raises(ValueError, match="Asset already exists"):
        registry.add_asset(duplicate)

    assert len(registry.list_assets()) == 1


def test_duplicate_tag_is_rejected(registry: AssetRegistry) -> None:
    registry.add_tag(
        Tag(1, "pump-001", "temperature", "temperature", "°C")
    )

    with pytest.raises(ValueError, match="Tag already exists"):
        registry.add_tag(
            Tag(1, "pump-001", "pressure", "pressure", "bar")
        )

    assert len(registry.list_tags()) == 1


def test_tag_can_be_retrieved(registry: AssetRegistry) -> None:
    tag = Tag(1, "pump-001", "temperature", "temperature", "°C")
    registry.add_tag(tag)

    assert registry.get_tag(1) == tag


def test_hierarchy_queries_return_correct_children(
    registry: AssetRegistry,
) -> None:
    registry.add_tag(
        Tag(1, "pump-001", "temperature", "temperature", "°C")
    )
    registry.add_tag(
        Tag(2, "pump-001", "pressure", "pressure", "bar")
    )

    assert len(registry.areas_for_site("site-001")) == 1
    assert len(registry.assets_for_area("area-001")) == 1
    assert len(registry.tags_for_asset("pump-001")) == 2


def test_hierarchy_queries_reject_unknown_parent() -> None:
    registry = AssetRegistry()

    with pytest.raises(KeyError, match="Unknown site"):
        registry.areas_for_site("missing-site")

    with pytest.raises(KeyError, match="Unknown area"):
        registry.assets_for_area("missing-area")

    with pytest.raises(KeyError, match="Unknown asset"):
        registry.tags_for_asset("missing-asset")


def test_registry_rejects_wrong_entity_type() -> None:
    registry = AssetRegistry()

    with pytest.raises(TypeError, match="Site instance"):
        registry.add_site("not-a-site")  # type: ignore[arg-type]


def test_duplicate_tag_name_for_same_asset_is_rejected(
    registry: AssetRegistry,
) -> None:
    registry.add_tag(
        Tag(1, "pump-001", "temperature", "temperature", "°C")
    )

    with pytest.raises(ValueError, match="Tag name already exists"):
        registry.add_tag(
            Tag(2, "pump-001", "Temperature", "temperature", "°C")
        )


def test_same_tag_name_is_allowed_for_different_assets(
    registry: AssetRegistry,
) -> None:
    registry.add_asset(
        Asset(
            "motor-001",
            "area-001",
            AssetClass.MOTOR,
            "Motor",
            "محرك",
        )
    )

    registry.add_tag(
        Tag(1, "pump-001", "temperature", "temperature", "°C")
    )
    registry.add_tag(
        Tag(2, "motor-001", "temperature", "temperature", "°C")
    )

    assert len(registry.list_tags()) == 2
