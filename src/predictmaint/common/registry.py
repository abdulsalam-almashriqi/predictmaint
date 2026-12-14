"""In-memory registry for the industrial asset hierarchy."""

from predictmaint.common.asset_model import Area, Asset, Site, Tag


class AssetRegistry:
    """Store assets and enforce hierarchy relationships.

    The registry is an in-memory domain component. It does not provide
    persistence, concurrency control, or database transactions.
    """

    def __init__(self) -> None:
        self._sites: dict[str, Site] = {}
        self._areas: dict[str, Area] = {}
        self._assets: dict[str, Asset] = {}
        self._tags: dict[int, Tag] = {}
        self._tag_names: set[tuple[str, str]] = set()

    @staticmethod
    def _ensure_unique(
        entity_id: str | int,
        collection: dict,
        entity_type: str,
    ) -> None:
        if entity_id in collection:
            raise ValueError(f"{entity_type} already exists: {entity_id}")

    def add_site(self, site: Site) -> Site:
        """Register a site."""
        if not isinstance(site, Site):
            raise TypeError("site must be a Site instance")

        self._ensure_unique(site.id, self._sites, "Site")
        self._sites[site.id] = site
        return site

    def add_area(self, area: Area) -> Area:
        """Register an area under an existing site."""
        if not isinstance(area, Area):
            raise TypeError("area must be an Area instance")

        self._ensure_unique(area.id, self._areas, "Area")

        if area.site_id not in self._sites:
            raise ValueError(f"Unknown site: {area.site_id}")

        self._areas[area.id] = area
        return area

    def add_asset(self, asset: Asset) -> Asset:
        """Register an asset under an existing area."""
        if not isinstance(asset, Asset):
            raise TypeError("asset must be an Asset instance")

        self._ensure_unique(asset.id, self._assets, "Asset")

        if asset.area_id not in self._areas:
            raise ValueError(f"Unknown area: {asset.area_id}")

        self._assets[asset.id] = asset
        return asset

    def add_tag(self, tag: Tag) -> Tag:
        """Register a measurement tag under an existing asset."""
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

        self._tags[tag.id] = tag
        self._tag_names.add(name_key)
        return tag

    def _validate_asset_with_tags(
        self,
        asset: Asset,
        tags: tuple[Tag, ...],
    ) -> None:
        """Validate an asset and all its tags before mutating the registry."""
        if not isinstance(asset, Asset):
            raise TypeError("asset must be an Asset instance")

        if not isinstance(tags, tuple):
            raise TypeError("tags must be a tuple")

        self._ensure_unique(asset.id, self._assets, "Asset")

        if asset.area_id not in self._areas:
            raise ValueError(f"Unknown area: {asset.area_id}")

        tag_ids = set(self._tags)
        tag_names = {
            (tag.asset_id, tag.name.casefold())
            for tag in self._tags.values()
        }

        for tag in tags:
            if not isinstance(tag, Tag):
                raise TypeError("every item must be a Tag instance")

            if tag.asset_id != asset.id:
                raise ValueError("All tags must belong to the new asset")

            if tag.id in tag_ids:
                raise ValueError(f"Tag already exists: {tag.id}")

            tag_ids.add(tag.id)

            name_key = (tag.asset_id, tag.name.casefold())
            if name_key in tag_names:
                raise ValueError(
                    f"Tag name already exists for asset {tag.asset_id}: "
                    f"{tag.name}"
                )
            tag_names.add(name_key)

    def add_asset_with_tags(
        self,
        asset: Asset,
        tags: tuple[Tag, ...],
    ) -> Asset:
        """Register an asset and all tags after complete validation."""
        self._validate_asset_with_tags(asset, tags)
        self.add_asset(asset)

        for tag in tags:
            self.add_tag(tag)

        return asset

    def replace_asset(self, asset: Asset) -> Asset:
        """Replace an existing asset without changing its identity."""
        if not isinstance(asset, Asset):
            raise TypeError("asset must be an Asset instance")
        if asset.id not in self._assets:
            raise KeyError(f"Unknown asset: {asset.id}")
        if asset.area_id not in self._areas:
            raise ValueError(f"Unknown area: {asset.area_id}")
        self._assets[asset.id] = asset
        return asset

    def get_site(self, site_id: str) -> Site:
        """Return a site by its identifier."""
        try:
            return self._sites[site_id]
        except KeyError:
            raise KeyError(f"Unknown site: {site_id}") from None

    def get_area(self, area_id: str) -> Area:
        """Return an area by its identifier."""
        try:
            return self._areas[area_id]
        except KeyError:
            raise KeyError(f"Unknown area: {area_id}") from None

    def get_asset(self, asset_id: str) -> Asset:
        """Return an asset by its identifier."""
        try:
            return self._assets[asset_id]
        except KeyError:
            raise KeyError(f"Unknown asset: {asset_id}") from None

    def get_tag(self, tag_id: int) -> Tag:
        """Return a tag by its identifier."""
        try:
            return self._tags[tag_id]
        except KeyError:
            raise KeyError(f"Unknown tag: {tag_id}") from None

    def list_sites(self) -> tuple[Site, ...]:
        """Return all registered sites in insertion order."""
        return tuple(self._sites.values())

    def list_areas(self) -> tuple[Area, ...]:
        """Return all registered areas in insertion order."""
        return tuple(self._areas.values())

    def list_assets(self) -> tuple[Asset, ...]:
        """Return all registered assets in insertion order."""
        return tuple(self._assets.values())

    def list_tags(self) -> tuple[Tag, ...]:
        """Return all registered tags in insertion order."""
        return tuple(self._tags.values())

    def areas_for_site(self, site_id: str) -> tuple[Area, ...]:
        """Return all areas belonging to a site."""
        self.get_site(site_id)
        return tuple(
            area for area in self._areas.values() if area.site_id == site_id
        )

    def assets_for_area(self, area_id: str) -> tuple[Asset, ...]:
        """Return all assets belonging to an area."""
        self.get_area(area_id)
        return tuple(
            asset for asset in self._assets.values() if asset.area_id == area_id
        )

    def tags_for_asset(self, asset_id: str) -> tuple[Tag, ...]:
        """Return all measurement tags belonging to an asset."""
        self.get_asset(asset_id)
        return tuple(
            tag for tag in self._tags.values() if tag.asset_id == asset_id
        )
