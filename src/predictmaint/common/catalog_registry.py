"""In-memory registry for reusable equipment profiles."""

from predictmaint.common.asset_model import AssetClass
from predictmaint.common.catalog import EquipmentProfile


class CatalogRegistry:
    """Register and retrieve equipment profiles by unique identifier."""

    def __init__(self) -> None:
        self._profiles: dict[str, EquipmentProfile] = {}

    def add(self, profile: EquipmentProfile) -> EquipmentProfile:
        """Register an equipment profile."""
        if not isinstance(profile, EquipmentProfile):
            raise TypeError("profile must be an EquipmentProfile instance")

        if profile.profile_id in self._profiles:
            raise ValueError(
                f"Equipment profile already exists: {profile.profile_id}"
            )

        self._profiles[profile.profile_id] = profile
        return profile

    def get(self, profile_id: str) -> EquipmentProfile:
        """Retrieve a profile by its identifier."""
        try:
            return self._profiles[profile_id]
        except KeyError:
            raise KeyError(
                f"Unknown equipment profile: {profile_id}"
            ) from None

    def list_all(self) -> tuple[EquipmentProfile, ...]:
        """Return all registered profiles in insertion order."""
        return tuple(self._profiles.values())

    def profiles_for_class(
        self,
        asset_class: AssetClass,
    ) -> tuple[EquipmentProfile, ...]:
        """Return profiles belonging to an equipment class."""
        if not isinstance(asset_class, AssetClass):
            raise ValueError("asset_class must be an AssetClass")

        return tuple(
            profile
            for profile in self._profiles.values()
            if profile.asset_class == asset_class
        )

    def __len__(self) -> int:
        """Return the number of registered profiles."""
        return len(self._profiles)
