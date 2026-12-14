import pytest

from predictmaint.common.asset_model import (
    Area,
    Asset,
    AssetClass,
    Site,
    Tag,
)


def test_site_accepts_valid_timezone() -> None:
    site = Site(
        id="site-001",
        name_en="Main Plant",
        name_ar="المصنع الرئيسي",
        tz="Asia/Aden",
    )

    assert site.id == "site-001"


def test_site_rejects_unknown_timezone() -> None:
    with pytest.raises(ValueError, match="Unknown timezone"):
        Site("site-001", "Plant", "المصنع", "Invalid/Timezone")


def test_area_requires_site_id() -> None:
    with pytest.raises(ValueError, match="site_id"):
        Area("area-001", "", "Production", "الإنتاج")


def test_asset_accepts_valid_criticality() -> None:
    asset = Asset(
        id="pump-001",
        area_id="area-001",
        asset_class=AssetClass.PUMP,
        name_en="Water Pump",
        name_ar="مضخة مياه",
        criticality=2,
    )

    assert asset.asset_class == AssetClass.PUMP
    assert asset.status == "active"


@pytest.mark.parametrize("criticality", [0, 5, -1, True, 1.5])
def test_asset_rejects_invalid_criticality(criticality: object) -> None:
    with pytest.raises(ValueError, match="criticality"):
        Asset(
            id="motor-001",
            area_id="area-001",
            asset_class=AssetClass.MOTOR,
            name_en="Motor",
            name_ar="محرك",
            criticality=criticality,  # type: ignore[arg-type]
        )


def test_tag_accepts_valid_sensor_definition() -> None:
    tag = Tag(
        id=1,
        asset_id="pump-001",
        name="bearing_temperature",
        quantity="temperature",
        unit="°C",
        min_valid=0,
        max_valid=120,
        sample_hz=10,
        source="simulator",
    )

    assert tag.sample_hz == 10


def test_tag_rejects_invalid_validity_range() -> None:
    with pytest.raises(ValueError, match="min_valid"):
        Tag(
            id=1,
            asset_id="pump-001",
            name="temperature",
            quantity="temperature",
            unit="°C",
            min_valid=120,
            max_valid=0,
        )


def test_tag_rejects_non_positive_sample_rate() -> None:
    with pytest.raises(ValueError, match="sample_hz"):
        Tag(
            id=1,
            asset_id="pump-001",
            name="temperature",
            quantity="temperature",
            unit="°C",
            sample_hz=0,
        )
