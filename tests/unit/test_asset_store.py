"""Tests for persistent SQLite asset hierarchy storage."""

from predictmaint.common.asset_model import Area, Asset, AssetClass, Site, Tag
from predictmaint.storer.asset_store import SQLiteAssetRegistry


def populate(registry):
    registry.add_site(Site("site-01", "Factory", "المصنع", "Asia/Aden"))
    registry.add_area(Area("area-01", "site-01", "Production", "الإنتاج"))
    registry.add_asset(
        Asset(
            "motor-01", "area-01", AssetClass.MOTOR,
            "Main Motor", "المحرك الرئيسي",
            criticality=1, profile_id="motor-standard",
        )
    )
    registry.add_tag(
        Tag(
            1, "motor-01", "temperature", "temperature", "°C",
            min_valid=0.0, max_valid=150.0,
            sample_hz=1.0, source="simulator",
        )
    )


def test_hierarchy_survives_restart(tmp_path):
    path = tmp_path / "assets.db"
    first = SQLiteAssetRegistry(path)
    populate(first)

    restored = SQLiteAssetRegistry(path)

    assert restored.get_site("site-01") == first.get_site("site-01")
    assert restored.get_area("area-01") == first.get_area("area-01")
    assert restored.get_asset("motor-01") == first.get_asset("motor-01")
    assert restored.get_tag(1) == first.get_tag(1)
    assert restored.areas_for_site("site-01") == first.areas_for_site("site-01")
    assert restored.assets_for_area("area-01") == first.assets_for_area("area-01")
    assert restored.tags_for_asset("motor-01") == first.tags_for_asset("motor-01")


def test_duplicate_site_is_rejected(tmp_path):
    registry = SQLiteAssetRegistry(tmp_path / "assets.db")
    site = Site("site-01", "Factory", "المصنع", "Asia/Aden")
    registry.add_site(site)

    import pytest

    with pytest.raises(ValueError, match="Site already exists"):
        registry.add_site(site)


def test_unknown_parent_is_rejected(tmp_path):
    registry = SQLiteAssetRegistry(tmp_path / "assets.db")

    import pytest

    with pytest.raises(ValueError, match="Unknown site"):
        registry.add_area(Area("area-01", "missing", "Area", "منطقة"))

    assert registry.list_areas() == ()


def test_all_hierarchy_levels_are_restored(tmp_path):
    path = tmp_path / "assets.db"
    first = SQLiteAssetRegistry(path)
    populate(first)

    restored = SQLiteAssetRegistry(path)

    assert len(restored.list_sites()) == 1
    assert len(restored.list_areas()) == 1
    assert len(restored.list_assets()) == 1
    assert len(restored.list_tags()) == 1


def test_asset_and_tags_are_rolled_back_together_on_tag_failure(tmp_path):
    import sqlite3

    import pytest

    path = tmp_path / "atomic.db"
    registry = SQLiteAssetRegistry(path)

    registry.add_site(Site("site-01", "Factory", "المصنع", "Asia/Aden"))
    registry.add_area(Area("area-01", "site-01", "Production", "الإنتاج"))

    # Force SQLite to reject tag insertion after the asset insert.
    with sqlite3.connect(path) as connection:
        connection.execute(
            """
            CREATE TRIGGER reject_test_tag
            BEFORE INSERT ON tags
            BEGIN
                SELECT RAISE(ABORT, 'forced tag failure');
            END;
            """
        )

    asset = Asset(
        "pump-rollback",
        "area-01",
        AssetClass.PUMP,
        "Rollback Pump",
        "مضخة اختبار التراجع",
    )

    tag = Tag(
        100,
        "pump-rollback",
        "temperature",
        "temperature",
        "°C",
        0,
        120,
        1,
    )

    with pytest.raises(ValueError, match="Could not register"):
        registry.add_asset_with_tags(asset, (tag,))

    # No partial changes in memory.
    assert registry.list_assets() == ()
    assert registry.list_tags() == ()

    # No partial changes in SQLite.
    with sqlite3.connect(path) as connection:
        assert connection.execute(
            "SELECT COUNT(*) FROM assets WHERE id = ?",
            ("pump-rollback",),
        ).fetchone()[0] == 0

        assert connection.execute(
            "SELECT COUNT(*) FROM tags WHERE asset_id = ?",
            ("pump-rollback",),
        ).fetchone()[0] == 0


def test_individual_insert_failures_do_not_mutate_memory(tmp_path):
    import sqlite3

    import pytest

    cases = ("sites", "areas", "assets", "tags")

    for table in cases:
        path = tmp_path / f"{table}.db"
        registry = SQLiteAssetRegistry(path)

        registry.add_site(
            Site("site-01", "Factory", "المصنع", "Asia/Aden")
        )
        registry.add_area(
            Area("area-01", "site-01", "Production", "الإنتاج")
        )
        registry.add_asset(
            Asset(
                "motor-01",
                "area-01",
                AssetClass.MOTOR,
                "Main Motor",
                "المحرك الرئيسي",
            )
        )

        with sqlite3.connect(path) as connection:
            baseline_count = connection.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            connection.execute(
                f"""
                CREATE TRIGGER reject_insert
                BEFORE INSERT ON {table}
                BEGIN
                    SELECT RAISE(ABORT, 'forced insert failure');
                END;
                """
            )

        if table == "sites":
            operation = lambda: registry.add_site(
                Site("site-02", "Second", "الثاني", "Asia/Aden")
            )
            expected = registry.list_sites()
        elif table == "areas":
            operation = lambda: registry.add_area(
                Area("area-02", "site-01", "Second", "الثاني")
            )
            expected = registry.list_areas()
        elif table == "assets":
            operation = lambda: registry.add_asset(
                Asset(
                    "motor-02",
                    "area-01",
                    AssetClass.MOTOR,
                    "Second Motor",
                    "محرك ثان",
                )
            )
            expected = registry.list_assets()
        else:
            operation = lambda: registry.add_tag(
                Tag(
                    2,
                    "motor-01",
                    "pressure",
                    "pressure",
                    "bar",
                    0,
                    20,
                    1,
                )
            )
            expected = registry.list_tags()

        with pytest.raises(ValueError, match="Could not persist"):
            operation()

        if table == "sites":
            assert registry.list_sites() == expected
        elif table == "areas":
            assert registry.list_areas() == expected
        elif table == "assets":
            assert registry.list_assets() == expected
        else:
            assert registry.list_tags() == expected

        with sqlite3.connect(path) as connection:
            actual_count = connection.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

        assert actual_count == baseline_count, (
            f"Database table {table} changed after a failed insert"
        )
