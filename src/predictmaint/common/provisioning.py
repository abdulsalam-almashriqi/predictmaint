"""Provision physical assets from reusable equipment profiles."""

from dataclasses import dataclass, replace

from predictmaint.common.asset_model import Asset, Tag
from predictmaint.common.catalog_registry import CatalogRegistry
from predictmaint.common.registry import AssetRegistry


@dataclass(frozen=True, slots=True)
class ProvisionedAsset:
    """Result of provisioning an asset and its measurement tags."""

    asset: Asset
    tags: tuple[Tag, ...]


class AssetProvisioner:
    """Create physical assets from registered equipment profiles."""

    def __init__(
        self,
        assets: AssetRegistry,
        catalogs: CatalogRegistry,
    ) -> None:
        self._assets = assets
        self._catalogs = catalogs

    def provision(
        self,
        asset: Asset,
        profile_id: str,
    ) -> ProvisionedAsset:
        """Create an asset and its tags from an equipment profile."""

        if not isinstance(asset, Asset):
            raise TypeError("asset must be an Asset instance")

        profile = self._catalogs.get(profile_id)

        if asset.asset_class != profile.asset_class:
            raise ValueError(
                "Asset class does not match equipment profile: "
                f"{asset.asset_class} != {profile.asset_class}"
            )

        if asset.profile_id is not None and asset.profile_id != profile_id:
            raise ValueError(
                "Asset profile_id does not match requested profile"
            )

        self._assets.get_area(asset.area_id)

        if any(existing.id == asset.id for existing in self._assets.list_assets()):
            raise ValueError(f"Asset already exists: {asset.id}")

        existing_tag_ids = [tag.id for tag in self._assets.list_tags()]
        first_tag_id = max(existing_tag_ids, default=0) + 1

        configured_asset = replace(asset, profile_id=profile_id)

        configured_tags = tuple(
            Tag(
                id=first_tag_id + index,
                asset_id=configured_asset.id,
                name=template.name,
                quantity=template.quantity,
                unit=template.unit,
                min_valid=template.min_valid,
                max_valid=template.max_valid,
                sample_hz=template.sample_hz,
            )
            for index, template in enumerate(profile.tags)
        )

        # Register the asset and all its tags as one operation.
        self._assets.add_asset_with_tags(
            configured_asset,
            configured_tags,
        )

        return ProvisionedAsset(
            asset=configured_asset,
            tags=configured_tags,
        )
