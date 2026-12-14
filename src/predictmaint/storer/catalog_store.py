"""SQLite persistence for reusable equipment catalog profiles."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from predictmaint.common.asset_model import AssetClass
from predictmaint.common.catalog import EquipmentProfile, TagTemplate
from predictmaint.common.catalog_registry import CatalogRegistry


class SQLiteCatalogRegistry(CatalogRegistry):
    """Persist equipment profiles and their tag templates in SQLite."""

    def __init__(self, database_path: str | Path) -> None:
        self._database_path = str(database_path)

        if self._database_path != ":memory:":
            Path(self._database_path).parent.mkdir(
                parents=True, exist_ok=True
            )

        super().__init__()
        self._initialize_database()
        self._load_existing_profiles()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        """Open a connection and always close it after use."""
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
                CREATE TABLE IF NOT EXISTS equipment_profiles (
                    profile_id TEXT PRIMARY KEY,
                    asset_class TEXT NOT NULL,
                    name_en TEXT NOT NULL,
                    name_ar TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS equipment_profile_tags (
                    profile_id TEXT NOT NULL
                        REFERENCES equipment_profiles(profile_id)
                        ON DELETE CASCADE,
                    ordinal INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    quantity TEXT NOT NULL,
                    unit TEXT NOT NULL,
                    min_valid REAL,
                    max_valid REAL,
                    sample_hz REAL,
                    PRIMARY KEY (profile_id, ordinal),
                    UNIQUE (profile_id, name)
                );

                CREATE INDEX IF NOT EXISTS idx_profile_tags_profile
                ON equipment_profile_tags(profile_id);
                """
            )

    def _load_existing_profiles(self) -> None:
        with self._connect() as connection:
            profiles = connection.execute(
                """
                SELECT profile_id, asset_class, name_en, name_ar
                FROM equipment_profiles
                ORDER BY rowid
                """
            ).fetchall()

            tags = connection.execute(
                """
                SELECT profile_id, name, quantity, unit,
                       min_valid, max_valid, sample_hz
                FROM equipment_profile_tags
                ORDER BY profile_id, ordinal
                """
            ).fetchall()

        tags_by_profile: dict[str, list[TagTemplate]] = {}

        for row in tags:
            profile_id = row[0]
            tags_by_profile.setdefault(profile_id, []).append(
                TagTemplate(
                    name=row[1],
                    quantity=row[2],
                    unit=row[3],
                    min_valid=row[4],
                    max_valid=row[5],
                    sample_hz=row[6],
                )
            )

        for row in profiles:
            profile = EquipmentProfile(
                profile_id=row[0],
                asset_class=AssetClass(row[1]),
                name_en=row[2],
                name_ar=row[3],
                tags=tuple(tags_by_profile.get(row[0], [])),
            )
            super().add(profile)

    def add(self, profile: EquipmentProfile) -> None:
        """Persist a complete profile before exposing it in memory."""
        if not isinstance(profile, EquipmentProfile):
            raise TypeError("profile must be an EquipmentProfile instance")

        try:
            with self._connect() as connection:
                connection.execute(
                    """
                    INSERT INTO equipment_profiles
                    (profile_id, asset_class, name_en, name_ar)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        profile.profile_id,
                        profile.asset_class.value,
                        profile.name_en,
                        profile.name_ar,
                    ),
                )

                connection.executemany(
                    """
                    INSERT INTO equipment_profile_tags
                    (profile_id, ordinal, name, quantity, unit,
                     min_valid, max_valid, sample_hz)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            profile.profile_id,
                            index,
                            tag.name,
                            tag.quantity,
                            tag.unit,
                            tag.min_valid,
                            tag.max_valid,
                            tag.sample_hz,
                        )
                        for index, tag in enumerate(profile.tags)
                    ],
                )
        except sqlite3.IntegrityError as error:
            if "equipment_profiles.profile_id" in str(error):
                raise ValueError(
                    f"Equipment profile already exists: {profile.profile_id}"
                ) from error
            raise ValueError(
                f"Could not persist equipment profile: {error}"
            ) from error

        super().add(profile)
