"""Domain models for the industrial asset hierarchy."""

from dataclasses import dataclass
from enum import StrEnum
from math import isfinite
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


class AssetClass(StrEnum):
    """Supported industrial asset classes."""

    MOTOR = "motor"
    PUMP = "pump"
    FAN = "fan"
    COMPRESSOR = "compressor"
    GEARBOX = "gearbox"


def _require_text(value: str, field: str) -> None:
    """Reject empty identifiers and labels at the domain boundary."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")


@dataclass(frozen=True, slots=True)
class Site:
    """A physical industrial site."""

    id: str
    name_en: str
    name_ar: str
    tz: str

    def __post_init__(self) -> None:
        _require_text(self.id, "id")
        _require_text(self.name_en, "name_en")
        _require_text(self.name_ar, "name_ar")
        _require_text(self.tz, "tz")

        try:
            ZoneInfo(self.tz)
        except ZoneInfoNotFoundError as exc:
            raise ValueError(f"Unknown timezone: {self.tz}") from exc


@dataclass(frozen=True, slots=True)
class Area:
    """An operational area belonging to a site."""

    id: str
    site_id: str
    name_en: str
    name_ar: str

    def __post_init__(self) -> None:
        _require_text(self.id, "id")
        _require_text(self.site_id, "site_id")
        _require_text(self.name_en, "name_en")
        _require_text(self.name_ar, "name_ar")


@dataclass(frozen=True, slots=True)
class Asset:
    """An industrial machine belonging to an area."""

    id: str
    area_id: str
    asset_class: AssetClass
    name_en: str
    name_ar: str
    criticality: int | None = None
    status: str = "active"
    profile_id: str | None = None

    # Administrative lifecycle and physical identity.
    lifecycle_status: str = "active"
    manufacturer: str | None = None
    model_number: str | None = None
    serial_number: str | None = None
    purchase_date: str | None = None
    installation_date: str | None = None
    warranty_expiry: str | None = None
    notes: str | None = None
    is_archived: bool = False
    created_at_ms: int | None = None
    updated_at_ms: int | None = None
    archived_at_ms: int | None = None
    archive_reason: str | None = None

    def __post_init__(self) -> None:
        _require_text(self.id, "id")
        _require_text(self.area_id, "area_id")
        _require_text(self.name_en, "name_en")
        _require_text(self.name_ar, "name_ar")
        _require_text(self.status, "status")

        if self.profile_id is not None:
            _require_text(self.profile_id, "profile_id")

        allowed_lifecycle = {
            "active", "inactive", "maintenance", "decommissioned"
        }
        if self.lifecycle_status not in allowed_lifecycle:
            raise ValueError(
                "lifecycle_status must be active, inactive, "
                "maintenance, or decommissioned"
            )

        for field_name in (
            "manufacturer", "model_number", "serial_number", "notes",
            "archive_reason",
        ):
            value = getattr(self, field_name)
            if value is not None and not isinstance(value, str):
                raise ValueError(f"{field_name} must be a string or None")

        from datetime import date
        for field_name in (
            "purchase_date", "installation_date", "warranty_expiry",
        ):
            value = getattr(self, field_name)
            if value is not None:
                if not isinstance(value, str):
                    raise ValueError(f"{field_name} must be an ISO date")
                try:
                    date.fromisoformat(value)
                except ValueError as exc:
                    raise ValueError(
                        f"{field_name} must use YYYY-MM-DD format"
                    ) from exc

        if not isinstance(self.is_archived, bool):
            raise ValueError("is_archived must be a boolean")

        for field_name in (
            "created_at_ms", "updated_at_ms", "archived_at_ms",
        ):
            value = getattr(self, field_name)
            if value is not None and (
                isinstance(value, bool) or not isinstance(value, int)
                or value < 0
            ):
                raise ValueError(f"{field_name} must be a non-negative integer")

        if not isinstance(self.asset_class, AssetClass):
            raise ValueError("asset_class must be an AssetClass")

        if self.criticality is not None and (
            isinstance(self.criticality, bool)
            or not isinstance(self.criticality, int)
            or not 1 <= self.criticality <= 4
        ):
            raise ValueError("criticality must be an integer from 1 to 4")


@dataclass(frozen=True, slots=True)
class Tag:
    """A measurable sensor or process variable attached to an asset."""

    id: int
    asset_id: str
    name: str
    quantity: str
    unit: str
    min_valid: float | None = None
    max_valid: float | None = None
    sample_hz: float | None = None
    source: str | None = None

    def __post_init__(self) -> None:
        if isinstance(self.id, bool) or not isinstance(self.id, int) or self.id <= 0:
            raise ValueError("id must be a positive integer")

        _require_text(self.asset_id, "asset_id")
        _require_text(self.name, "name")
        _require_text(self.quantity, "quantity")
        _require_text(self.unit, "unit")

        if self.source is not None:
            _require_text(self.source, "source")

        for field_name in ("min_valid", "max_valid", "sample_hz"):
            value = getattr(self, field_name)
            if value is not None and (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not isfinite(value)
            ):
                raise ValueError(f"{field_name} must be a finite number")

        if (
            self.min_valid is not None
            and self.max_valid is not None
            and self.min_valid >= self.max_valid
        ):
            raise ValueError("min_valid must be less than max_valid")

        if self.sample_hz is not None and self.sample_hz <= 0:
            raise ValueError("sample_hz must be greater than zero")
