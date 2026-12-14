"""Reusable equipment and tag specifications."""

from dataclasses import dataclass
from math import isfinite

from predictmaint.common.asset_model import AssetClass, _require_text


@dataclass(frozen=True, slots=True)
class TagTemplate:
    """Reusable specification for a measurement point."""

    name: str
    quantity: str
    unit: str
    min_valid: float | None = None
    max_valid: float | None = None
    sample_hz: float | None = None

    def __post_init__(self) -> None:
        _require_text(self.name, "name")
        _require_text(self.quantity, "quantity")
        _require_text(self.unit, "unit")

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


@dataclass(frozen=True, slots=True)
class EquipmentProfile:
    """Reusable equipment definition from which assets can be configured."""

    profile_id: str
    asset_class: AssetClass
    name_en: str
    name_ar: str
    tags: tuple[TagTemplate, ...]

    def __post_init__(self) -> None:
        _require_text(self.profile_id, "profile_id")
        _require_text(self.name_en, "name_en")
        _require_text(self.name_ar, "name_ar")

        if not isinstance(self.asset_class, AssetClass):
            raise ValueError("asset_class must be an AssetClass")

        if not isinstance(self.tags, tuple) or not self.tags:
            raise ValueError("tags must be a non-empty tuple")

        if not all(isinstance(tag, TagTemplate) for tag in self.tags):
            raise ValueError("every tag must be a TagTemplate")

        normalized_names = [tag.name.casefold() for tag in self.tags]

        if len(normalized_names) != len(set(normalized_names)):
            raise ValueError("tag names must be unique within an equipment profile")
