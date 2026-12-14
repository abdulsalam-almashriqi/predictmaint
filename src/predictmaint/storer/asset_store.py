"""SQLite persistence for the industrial asset hierarchy."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from predictmaint.common.asset_model import Area, Asset, AssetClass, Site, Tag
from predictmaint.common.registry import AssetRegistry


class SQLiteAssetRegistry(AssetRegistry):
    """Persist the complete site-area-asset-tag hierarchy in SQLite."""

    def __init__(self, database_path: str | Path) -> None:
        self._database_path = str(database_path)
        if self._database_path != ":memory:":
            Path(self._database_path).parent.mkdir(
                parents=True, exist_ok=True
            )

        super().__init__()
        self._initialize_database()
        self._load_existing_records()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self._database_path)
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def _initialize_database(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS sites (
                    id TEXT PRIMARY KEY,
                    name_en TEXT NOT NULL,
                    name_ar TEXT NOT NULL,
                    tz TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS areas (
                    id TEXT PRIMARY KEY,
                    site_id TEXT NOT NULL REFERENCES sites(id),
                    name_en TEXT NOT NULL,
                    name_ar TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS assets (
                    id TEXT PRIMARY KEY,
                    area_id TEXT NOT NULL REFERENCES areas(id),
                    asset_class TEXT NOT NULL,
                    name_en TEXT NOT NULL,
                    name_ar TEXT NOT NULL,
                    criticality INTEGER,
                    status TEXT NOT NULL,
                    profile_id TEXT
                );

                CREATE TABLE IF NOT EXISTS tags (
                    id INTEGER PRIMARY KEY,
                    asset_id TEXT NOT NULL REFERENCES assets(id),
                    name TEXT NOT NULL,
                    quantity TEXT NOT NULL,
                    unit TEXT NOT NULL,
                    min_valid REAL,
                    max_valid REAL,
                    sample_hz REAL,
                    source TEXT,
                    UNIQUE(asset_id, name)
                );

                CREATE INDEX IF NOT EXISTS idx_areas_site
                ON areas(site_id);

                CREATE INDEX IF NOT EXISTS idx_assets_area
                ON assets(area_id);

                CREATE INDEX IF NOT EXISTS idx_tags_asset
                ON tags(asset_id);
                """
            )

            existing_columns = {
                row[1]
                for row in connection.execute(
                    "PRAGMA table_info(assets)"
                ).fetchall()
            }

            migrations = {
                "lifecycle_status": (
                    "ALTER TABLE assets ADD COLUMN "
                    "lifecycle_status TEXT NOT NULL DEFAULT 'active'"
                ),
                "manufacturer": "ALTER TABLE assets ADD COLUMN manufacturer TEXT",
                "model_number": "ALTER TABLE assets ADD COLUMN model_number TEXT",
                "serial_number": "ALTER TABLE assets ADD COLUMN serial_number TEXT",
                "purchase_date": "ALTER TABLE assets ADD COLUMN purchase_date TEXT",
                "installation_date": "ALTER TABLE assets ADD COLUMN installation_date TEXT",
                "warranty_expiry": "ALTER TABLE assets ADD COLUMN warranty_expiry TEXT",
                "notes": "ALTER TABLE assets ADD COLUMN notes TEXT",
                "is_archived": (
                    "ALTER TABLE assets ADD COLUMN "
                    "is_archived INTEGER NOT NULL DEFAULT 0"
                ),
                "created_at_ms": "ALTER TABLE assets ADD COLUMN created_at_ms INTEGER",
                "updated_at_ms": "ALTER TABLE assets ADD COLUMN updated_at_ms INTEGER",
                "archived_at_ms": "ALTER TABLE assets ADD COLUMN archived_at_ms INTEGER",
                "archive_reason": "ALTER TABLE assets ADD COLUMN archive_reason TEXT",
            }

            for column, statement in migrations.items():
                if column not in existing_columns:
                    connection.execute(statement)


    def _load_existing_records(self) -> None:
        with self._connect() as connection:
            sites = connection.execute(
                "SELECT id, name_en, name_ar, tz FROM sites ORDER BY rowid"
            ).fetchall()
            areas = connection.execute(
                "SELECT id, site_id, name_en, name_ar FROM areas ORDER BY rowid"
            ).fetchall()
            assets = connection.execute(
                """SELECT id, area_id, asset_class, name_en, name_ar,
                          criticality, status, profile_id, lifecycle_status,
                          manufacturer, model_number, serial_number,
                          purchase_date, installation_date, warranty_expiry,
                          notes, is_archived, created_at_ms, updated_at_ms,
                          archived_at_ms, archive_reason
                   FROM assets ORDER BY rowid"""
            ).fetchall()
            tags = connection.execute(
                """SELECT id, asset_id, name, quantity, unit,
                          min_valid, max_valid, sample_hz, source
                   FROM tags ORDER BY id"""
            ).fetchall()

        for row in sites:
            super().add_site(Site(*row))

        for row in areas:
            super().add_area(Area(*row))

        for row in assets:
            super().add_asset(
                Asset(
                    id=row[0],
                    area_id=row[1],
                    asset_class=AssetClass(row[2]),
                    name_en=row[3],
                    name_ar=row[4],
                    criticality=row[5],
                    status=row[6],
                    profile_id=row[7],
                    lifecycle_status=row[8],
                    manufacturer=row[9],
                    model_number=row[10],
                    serial_number=row[11],
                    purchase_date=row[12],
                    installation_date=row[13],
                    warranty_expiry=row[14],
                    notes=row[15],
                    is_archived=bool(row[16]),
                    created_at_ms=row[17],
                    updated_at_ms=row[18],
                    archived_at_ms=row[19],
                    archive_reason=row[20],
                )
            )

        for row in tags:
            super().add_tag(Tag(*row))

    def add_asset_with_tags(
        self,
        asset: Asset,
        tags: tuple[Tag, ...],
    ) -> Asset:
        """Persist an asset and all its tags in one SQLite transaction."""
        self._validate_asset_with_tags(asset, tags)

        try:
            with self._connect() as connection:
                connection.execute(
                    """
                    INSERT INTO assets
                    (id, area_id, asset_class, name_en, name_ar,
                     criticality, status, profile_id, lifecycle_status,
                     manufacturer, model_number, serial_number,
                     purchase_date, installation_date, warranty_expiry,
                     notes, is_archived, created_at_ms, updated_at_ms,
                     archived_at_ms, archive_reason)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        asset.id,
                        asset.area_id,
                        asset.asset_class.value,
                        asset.name_en,
                        asset.name_ar,
                        asset.criticality,
                        asset.status,
                        asset.profile_id,
                        asset.lifecycle_status,
                        asset.manufacturer,
                        asset.model_number,
                        asset.serial_number,
                        asset.purchase_date,
                        asset.installation_date,
                        asset.warranty_expiry,
                        asset.notes,
                        int(asset.is_archived),
                        asset.created_at_ms,
                        asset.updated_at_ms,
                        asset.archived_at_ms,
                        asset.archive_reason,
                    ),
                )

                connection.executemany(
                    """
                    INSERT INTO tags
                    (id, asset_id, name, quantity, unit,
                     min_valid, max_valid, sample_hz, source)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            tag.id,
                            tag.asset_id,
                            tag.name,
                            tag.quantity,
                            tag.unit,
                            tag.min_valid,
                            tag.max_valid,
                            tag.sample_hz,
                            tag.source,
                        )
                        for tag in tags
                    ],
                )
        except sqlite3.IntegrityError as error:
            raise ValueError(
                f"Could not register asset and its tags: {error}"
            ) from error

        # Update memory only after SQLite has committed successfully.
        return super().add_asset_with_tags(asset, tags)

    def add_site(self, site: Site) -> Site:
        """Persist a site before exposing it in memory."""
        if not isinstance(site, Site):
            raise TypeError("site must be a Site instance")

        self._ensure_unique(site.id, self._sites, "Site")

        try:
            with self._connect() as connection:
                connection.execute(
                    """
                    INSERT INTO sites (id, name_en, name_ar, tz)
                    VALUES (?, ?, ?, ?)
                    """,
                    (site.id, site.name_en, site.name_ar, site.tz),
                )
        except sqlite3.IntegrityError as error:
            raise ValueError(f"Could not persist site: {error}") from error

        return super().add_site(site)

    def add_area(self, area: Area) -> Area:
        """Persist an area before exposing it in memory."""
        if not isinstance(area, Area):
            raise TypeError("area must be an Area instance")

        self._ensure_unique(area.id, self._areas, "Area")

        if area.site_id not in self._sites:
            raise ValueError(f"Unknown site: {area.site_id}")

        try:
            with self._connect() as connection:
                connection.execute(
                    """
                    INSERT INTO areas (id, site_id, name_en, name_ar)
                    VALUES (?, ?, ?, ?)
                    """,
                    (area.id, area.site_id, area.name_en, area.name_ar),
                )
        except sqlite3.IntegrityError as error:
            raise ValueError(f"Could not persist area: {error}") from error

        return super().add_area(area)

    def add_asset(self, asset: Asset) -> Asset:
        """Persist an asset before exposing it in memory."""
        if not isinstance(asset, Asset):
            raise TypeError("asset must be an Asset instance")

        self._ensure_unique(asset.id, self._assets, "Asset")

        if asset.area_id not in self._areas:
            raise ValueError(f"Unknown area: {asset.area_id}")

        try:
            with self._connect() as connection:
                connection.execute(
                    """
                    INSERT INTO assets
                    (id, area_id, asset_class, name_en, name_ar,
                     criticality, status, profile_id, lifecycle_status,
                     manufacturer, model_number, serial_number,
                     purchase_date, installation_date, warranty_expiry,
                     notes, is_archived, created_at_ms, updated_at_ms,
                     archived_at_ms, archive_reason)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        asset.id,
                        asset.area_id,
                        asset.asset_class.value,
                        asset.name_en,
                        asset.name_ar,
                        asset.criticality,
                        asset.status,
                        asset.profile_id,
                        asset.lifecycle_status,
                        asset.manufacturer,
                        asset.model_number,
                        asset.serial_number,
                        asset.purchase_date,
                        asset.installation_date,
                        asset.warranty_expiry,
                        asset.notes,
                        int(asset.is_archived),
                        asset.created_at_ms,
                        asset.updated_at_ms,
                        asset.archived_at_ms,
                        asset.archive_reason,
                    ),
                )
        except sqlite3.IntegrityError as error:
            raise ValueError(f"Could not persist asset: {error}") from error

        return super().add_asset(asset)

    def update_asset(self, asset: Asset) -> Asset:
        """Persist changes to an existing asset while preserving its tags."""
        if not isinstance(asset, Asset):
            raise TypeError("asset must be an Asset instance")

        if asset.id not in self._assets:
            raise KeyError(f"Unknown asset: {asset.id}")

        if asset.area_id not in self._areas:
            raise ValueError(f"Unknown area: {asset.area_id}")

        try:
            with self._connect() as connection:
                cursor = connection.execute(
                    """
                    UPDATE assets SET
                        area_id = ?, asset_class = ?, name_en = ?, name_ar = ?,
                        criticality = ?, status = ?, profile_id = ?,
                        lifecycle_status = ?, manufacturer = ?,
                        model_number = ?, serial_number = ?, purchase_date = ?,
                        installation_date = ?, warranty_expiry = ?, notes = ?,
                        is_archived = ?, created_at_ms = ?, updated_at_ms = ?,
                        archived_at_ms = ?, archive_reason = ?
                    WHERE id = ?
                    """,
                    (
                        asset.area_id, asset.asset_class.value,
                        asset.name_en, asset.name_ar, asset.criticality,
                        asset.status, asset.profile_id, asset.lifecycle_status,
                        asset.manufacturer, asset.model_number,
                        asset.serial_number, asset.purchase_date,
                        asset.installation_date, asset.warranty_expiry,
                        asset.notes, int(asset.is_archived),
                        asset.created_at_ms, asset.updated_at_ms,
                        asset.archived_at_ms, asset.archive_reason, asset.id,
                    ),
                )
                if cursor.rowcount != 1:
                    raise KeyError(f"Unknown asset: {asset.id}")
        except sqlite3.IntegrityError as error:
            raise ValueError(f"Could not update asset: {error}") from error

        return super().replace_asset(asset)

    def archive_asset(
        self,
        asset_id: str,
        archived_at_ms: int,
        reason: str | None = None,
    ) -> Asset:
        """Archive an asset without deleting its historical records."""
        from dataclasses import replace

        current = self.get_asset(asset_id)
        if current.is_archived:
            raise ValueError(f"Asset is already archived: {asset_id}")

        archived = replace(
            current,
            is_archived=True,
            archived_at_ms=archived_at_ms,
            updated_at_ms=archived_at_ms,
            archive_reason=reason,
        )
        return self.update_asset(archived)

    def restore_asset(
        self,
        asset_id: str,
        updated_at_ms: int,
    ) -> Asset:
        """Restore an archived asset to the active lifecycle."""
        from dataclasses import replace

        current = self.get_asset(asset_id)
        if not current.is_archived:
            raise ValueError(f"Asset is not archived: {asset_id}")

        restored = replace(
            current,
            is_archived=False,
            archived_at_ms=None,
            archive_reason=None,
            updated_at_ms=updated_at_ms,
        )
        return self.update_asset(restored)

    def add_tag(self, tag: Tag) -> Tag:
        """Persist a tag before exposing it in memory."""
        if not isinstance(tag, Tag):
            raise TypeError("tag must be a Tag instance")

        self._ensure_unique(tag.id, self._tags, "Tag")

        if tag.asset_id not in self._assets:
            raise ValueError(f"Unknown asset: {tag.asset_id}")

        name_key = (tag.asset_id, tag.name.casefold())
        if name_key in self._tag_names:
            raise ValueError(
                f"Tag name already exists for asset {tag.asset_id}: {tag.name}"
            )

        try:
            with self._connect() as connection:
                connection.execute(
                    """
                    INSERT INTO tags
                    (id, asset_id, name, quantity, unit,
                     min_valid, max_valid, sample_hz, source)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        tag.id,
                        tag.asset_id,
                        tag.name,
                        tag.quantity,
                        tag.unit,
                        tag.min_valid,
                        tag.max_valid,
                        tag.sample_hz,
                        tag.source,
                    ),
                )
        except sqlite3.IntegrityError as error:
            raise ValueError(f"Could not persist tag: {error}") from error

        return super().add_tag(tag)
