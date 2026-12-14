"""REST API for the PredictMaint industrial monitoring platform."""

import os
import time
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field

from predictmaint.alarm.manager import AlarmManager
from predictmaint.alarm.model import Alarm, AlarmPriority, AlarmState
from predictmaint.application.runtime import run_demo
from predictmaint.common.asset_model import (
    Area,
    Asset,
    AssetClass,
    Site,
)
from predictmaint.common.catalog import EquipmentProfile, TagTemplate
from predictmaint.common.catalog_registry import CatalogRegistry
from predictmaint.common.provisioning import AssetProvisioner
from predictmaint.storer.alarm_store import SQLiteAlarmStore
from predictmaint.storer.asset_store import SQLiteAssetRegistry
from predictmaint.storer.catalog_store import SQLiteCatalogRegistry
from predictmaint.storer.reading_store import SQLiteReadingStore


DATABASE_PATH = Path(
    os.getenv("PREDICTMAINT_DATABASE", "data/predictmaint.db")
)

registry = SQLiteAssetRegistry(DATABASE_PATH)
alarm_store = SQLiteAlarmStore(DATABASE_PATH)
reading_store = SQLiteReadingStore(DATABASE_PATH)

# Equipment profiles and their tag templates persist in SQLite.
catalogs = SQLiteCatalogRegistry(DATABASE_PATH)
provisioner = AssetProvisioner(registry, catalogs)

alarm_manager = AlarmManager(
    id_factory=lambda: f"alarm-{uuid.uuid4().hex[:12]}",
    store=alarm_store,
)

app = FastAPI(
    title="PredictMaint API",
    description=(
        "REST API for industrial assets, sensor readings, "
        "anomaly alarms, equipment catalogs, and simulation."
    ),
    version="1.0.0",
)


# ---------------------------------------------------------------------
# Request schemas
# ---------------------------------------------------------------------

class SiteCreate(BaseModel):
    id: str = Field(min_length=1, max_length=100)
    name_en: str = Field(min_length=1, max_length=200)
    name_ar: str = Field(min_length=1, max_length=200)
    tz: str = Field(default="UTC", min_length=1, max_length=100)


class AreaCreate(BaseModel):
    id: str = Field(min_length=1, max_length=100)
    site_id: str = Field(min_length=1, max_length=100)
    name_en: str = Field(min_length=1, max_length=200)
    name_ar: str = Field(min_length=1, max_length=200)


class TagTemplateInput(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    quantity: str = Field(min_length=1, max_length=100)
    unit: str = Field(min_length=1, max_length=50)
    min_valid: float | None = None
    max_valid: float | None = None
    sample_hz: float | None = Field(default=None, gt=0)


class EquipmentProfileCreate(BaseModel):
    profile_id: str = Field(min_length=1, max_length=100)
    asset_class: str
    name_en: str = Field(min_length=1, max_length=200)
    name_ar: str = Field(min_length=1, max_length=200)
    tags: list[TagTemplateInput] = Field(min_length=1)


class AssetCreate(BaseModel):
    id: str = Field(min_length=1, max_length=100)
    area_id: str = Field(min_length=1, max_length=100)
    asset_class: str
    name_en: str = Field(min_length=1, max_length=200)
    name_ar: str = Field(min_length=1, max_length=200)
    criticality: int | None = Field(default=None, ge=1, le=4)
    status: str = Field(default="active", min_length=1, max_length=50)
    profile_id: str = Field(min_length=1, max_length=100)
    lifecycle_status: str = "active"
    manufacturer: str | None = Field(default=None, max_length=200)
    model_number: str | None = Field(default=None, max_length=100)
    serial_number: str | None = Field(default=None, max_length=100)
    purchase_date: str | None = None
    installation_date: str | None = None
    warranty_expiry: str | None = None
    notes: str | None = None


class AssetUpdate(BaseModel):
    area_id: str | None = Field(default=None, min_length=1, max_length=100)
    asset_class: str | None = None
    name_en: str | None = Field(default=None, min_length=1, max_length=200)
    name_ar: str | None = Field(default=None, min_length=1, max_length=200)
    criticality: int | None = Field(default=None, ge=1, le=4)
    status: str | None = Field(default=None, min_length=1, max_length=50)
    profile_id: str | None = Field(default=None, min_length=1, max_length=100)
    lifecycle_status: str | None = None
    manufacturer: str | None = None
    model_number: str | None = None
    serial_number: str | None = None
    purchase_date: str | None = None
    installation_date: str | None = None
    warranty_expiry: str | None = None
    notes: str | None = None


class ArchiveAssetRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=500)


class AlarmAcknowledge(BaseModel):
    actor: str = Field(min_length=1, max_length=200)


class AlarmShelve(BaseModel):
    until_ms: int = Field(gt=0)


class SimulationRequest(BaseModel):
    duration_seconds: float = Field(default=10.0, gt=5.0, le=3600.0)
    sample_interval_ms: int = Field(default=100, gt=0, le=60000)
    seed: int = Field(default=42, ge=0)


# ---------------------------------------------------------------------
# Response schemas
# ---------------------------------------------------------------------

class SiteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name_en: str
    name_ar: str
    tz: str


class AreaResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    site_id: str
    name_en: str
    name_ar: str


class AssetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    area_id: str
    asset_class: str
    name_en: str
    name_ar: str
    criticality: int | None
    status: str
    profile_id: str | None
    lifecycle_status: str
    manufacturer: str | None
    model_number: str | None
    serial_number: str | None
    purchase_date: str | None
    installation_date: str | None
    warranty_expiry: str | None
    notes: str | None
    is_archived: bool
    created_at_ms: int | None
    updated_at_ms: int | None
    archived_at_ms: int | None
    archive_reason: str | None


class TagResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    asset_id: str
    name: str
    quantity: str
    unit: str
    min_valid: float | None
    max_valid: float | None
    sample_hz: float | None
    source: str | None


class AlarmResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    alarm_id: str
    machine_id: str
    sensor: str
    rule_id: str
    priority: AlarmPriority
    sources: tuple[str, ...]
    created_at_ms: int
    updated_at_ms: int
    state: AlarmState
    acknowledged_by: str | None
    acknowledged_at_ms: int | None
    cleared_at_ms: int | None
    shelved_until_ms: int | None


class ReadingResponse(BaseModel):
    machine_id: str
    sensor: str
    timestamp_ms: int
    value: float
    unit: str
    quantity: str | None


# ---------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------

def _asset_response(asset):
    return AssetResponse(**{
        field: getattr(asset, field)
        for field in AssetResponse.model_fields
    })


def _require_alarm(alarm_id: str) -> Alarm:
    alarm = alarm_manager.get(alarm_id)
    if alarm is None:
        raise HTTPException(status_code=404, detail="Alarm not found")
    return alarm


def _handle_domain_error(error: Exception) -> None:
    """Translate domain validation and lookup errors into HTTP errors."""
    if isinstance(error, KeyError):
        raise HTTPException(status_code=404, detail=str(error)) from None
    if isinstance(error, (ValueError, TypeError)):
        raise HTTPException(status_code=422, detail=str(error)) from None
    raise error


# ---------------------------------------------------------------------
# Health and system
# ---------------------------------------------------------------------

@app.get("/health", tags=["System"])
def health():
    return {
        "status": "ok",
        "service": "predictmaint-api",
        "version": app.version,
    }


@app.get("/api/v1/system", tags=["System"])
def system_info():
    return {
        "name": "PredictMaint",
        "version": app.version,
        "database": str(DATABASE_PATH),
        "storage": "SQLite",
        "api": "REST",
    }


# ---------------------------------------------------------------------
# Sites and areas
# ---------------------------------------------------------------------

@app.get(
    "/api/v1/sites",
    response_model=list[SiteResponse],
    tags=["Assets"],
)
def list_sites():
    return registry.list_sites()


@app.post(
    "/api/v1/sites",
    response_model=SiteResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Assets"],
)
def create_site(payload: SiteCreate):
    try:
        site = Site(**payload.model_dump())
        registry.add_site(site)
        return site
    except (KeyError, ValueError, TypeError) as error:
        _handle_domain_error(error)


@app.get(
    "/api/v1/areas",
    response_model=list[AreaResponse],
    tags=["Assets"],
)
def list_areas(site_id: str | None = None):
    areas = registry.list_areas()
    if site_id is not None:
        try:
            registry.get_site(site_id)
        except KeyError:
            raise HTTPException(status_code=404, detail="Site not found") from None
        areas = tuple(area for area in areas if area.site_id == site_id)
    return areas


@app.post(
    "/api/v1/areas",
    response_model=AreaResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Assets"],
)
def create_area(payload: AreaCreate):
    try:
        area = Area(**payload.model_dump())
        registry.add_area(area)
        return area
    except (KeyError, ValueError, TypeError) as error:
        _handle_domain_error(error)


# ---------------------------------------------------------------------
# Equipment catalogs
# ---------------------------------------------------------------------

@app.get("/api/v1/catalogs", tags=["Catalogs"])
def list_catalogs():
    return [
        {
            "profile_id": profile.profile_id,
            "asset_class": profile.asset_class.value,
            "name_en": profile.name_en,
            "name_ar": profile.name_ar,
            "tags": [
                {
                    "name": tag.name,
                    "quantity": tag.quantity,
                    "unit": tag.unit,
                    "min_valid": tag.min_valid,
                    "max_valid": tag.max_valid,
                    "sample_hz": tag.sample_hz,
                }
                for tag in profile.tags
            ],
        }
        for profile in catalogs.list_all()
    ]


@app.post(
    "/api/v1/catalogs",
    status_code=status.HTTP_201_CREATED,
    tags=["Catalogs"],
)
def create_catalog(payload: EquipmentProfileCreate):
    try:
        profile = EquipmentProfile(
            profile_id=payload.profile_id,
            asset_class=AssetClass(payload.asset_class),
            name_en=payload.name_en,
            name_ar=payload.name_ar,
            tags=tuple(
                TagTemplate(**tag.model_dump())
                for tag in payload.tags
            ),
        )
        catalogs.add(profile)
        return {
            "message": "Equipment profile registered",
            "profile_id": profile.profile_id,
            "tag_count": len(profile.tags),
            "persistence": "sqlite",
        }
    except (KeyError, ValueError, TypeError) as error:
        _handle_domain_error(error)


# ---------------------------------------------------------------------
# Assets and tags
# ---------------------------------------------------------------------

@app.get(
    "/api/v1/assets",
    response_model=list[AssetResponse],
    tags=["Assets"],
)
def list_assets(
    area_id: str | None = None,
    asset_class: str | None = None,
):
    assets = tuple(asset for asset in registry.list_assets() if not asset.is_archived)

    if area_id is not None:
        try:
            registry.get_area(area_id)
        except KeyError:
            raise HTTPException(status_code=404, detail="Area not found") from None
        assets = tuple(asset for asset in assets if asset.area_id == area_id)

    if asset_class is not None:
        assets = tuple(
            asset for asset in assets
            if asset.asset_class.value == asset_class
        )

    return [_asset_response(asset) for asset in assets]


@app.post(
    "/api/v1/assets",
    response_model=AssetResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Assets"],
)
def create_asset(payload: AssetCreate):
    try:
        asset = Asset(
            id=payload.id,
            area_id=payload.area_id,
            asset_class=AssetClass(payload.asset_class),
            name_en=payload.name_en,
            name_ar=payload.name_ar,
            criticality=payload.criticality,
            status=payload.status,
            profile_id=payload.profile_id,
            lifecycle_status=payload.lifecycle_status,
            manufacturer=payload.manufacturer,
            model_number=payload.model_number,
            serial_number=payload.serial_number,
            purchase_date=payload.purchase_date,
            installation_date=payload.installation_date,
            warranty_expiry=payload.warranty_expiry,
            notes=payload.notes,
            created_at_ms=time.time_ns() // 1_000_000,
        )
        result = provisioner.provision(asset, payload.profile_id)
        return _asset_response(result.asset)
    except (KeyError, ValueError, TypeError) as error:
        _handle_domain_error(error)


@app.get(
    "/api/v1/assets/{asset_id}",
    response_model=AssetResponse,
    tags=["Assets"],
)
def get_asset(asset_id: str):
    try:
        return _asset_response(registry.get_asset(asset_id))
    except KeyError:
        raise HTTPException(status_code=404, detail="Asset not found") from None


@app.get(
    "/api/v1/assets/{asset_id}/tags",
    response_model=list[TagResponse],
    tags=["Assets"],
)
def list_asset_tags(asset_id: str):
    try:
        return registry.tags_for_asset(asset_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Asset not found") from None


@app.patch(
    "/api/v1/assets/{asset_id}",
    response_model=AssetResponse,
    tags=["Assets"],
)
def update_asset(asset_id: str, payload: AssetUpdate):
    from dataclasses import replace

    try:
        current = registry.get_asset(asset_id)
        changes = payload.model_dump(exclude_unset=True)

        if "asset_class" in changes and changes["asset_class"] is not None:
            changes["asset_class"] = AssetClass(changes["asset_class"])

        changes["updated_at_ms"] = time.time_ns() // 1_000_000
        updated = replace(current, **changes)
        result = registry.update_asset(updated)
        return _asset_response(result)
    except KeyError:
        raise HTTPException(status_code=404, detail="Asset not found") from None
    except (ValueError, TypeError) as error:
        _handle_domain_error(error)


@app.post(
    "/api/v1/assets/{asset_id}/archive",
    response_model=AssetResponse,
    tags=["Assets"],
)
def archive_asset(asset_id: str, payload: ArchiveAssetRequest | None = None):
    try:
        result = registry.archive_asset(
            asset_id,
            time.time_ns() // 1_000_000,
            payload.reason if payload else None,
        )
        return _asset_response(result)
    except KeyError:
        raise HTTPException(status_code=404, detail="Asset not found") from None
    except (ValueError, TypeError) as error:
        _handle_domain_error(error)


@app.post(
    "/api/v1/assets/{asset_id}/restore",
    response_model=AssetResponse,
    tags=["Assets"],
)
def restore_asset(asset_id: str):
    try:
        result = registry.restore_asset(
            asset_id,
            time.time_ns() // 1_000_000,
        )
        return _asset_response(result)
    except KeyError:
        raise HTTPException(status_code=404, detail="Asset not found") from None
    except (ValueError, TypeError) as error:
        _handle_domain_error(error)


# ---------------------------------------------------------------------
# Sensor readings
# ---------------------------------------------------------------------

@app.get(
    "/api/v1/readings",
    response_model=list[ReadingResponse],
    tags=["Readings"],
)
def list_readings(
    machine_id: str = Query(min_length=1),
    sensor: str = Query(min_length=1),
    start_ms: int | None = Query(default=None, ge=0),
    end_ms: int | None = Query(default=None, ge=0),
    limit: int = Query(default=500, ge=1, le=10000),
):
    try:
        return reading_store.list_for_point(
            machine_id=machine_id,
            sensor=sensor,
            start_ms=start_ms,
            end_ms=end_ms,
            limit=limit,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from None


@app.get(
    "/api/v1/readings/{reading_id}",
    tags=["Readings"],
)
def get_reading(reading_id: int):
    if reading_id <= 0:
        raise HTTPException(status_code=422, detail="reading_id must be positive")

    reading = reading_store.get(reading_id)
    if reading is None:
        raise HTTPException(status_code=404, detail="Reading not found")

    return {
        "reading_id": reading_id,
        **ReadingResponse.model_validate(reading).model_dump(),
    }


# ---------------------------------------------------------------------
# Alarm lifecycle
# ---------------------------------------------------------------------

@app.get(
    "/api/v1/alarms",
    response_model=list[AlarmResponse],
    tags=["Alarms"],
)
def list_alarms(
    state: AlarmState | None = None,
    priority: AlarmPriority | None = None,
    machine_id: str | None = None,
):
    alarms = alarm_manager.list_all()

    if state is not None:
        alarms = tuple(alarm for alarm in alarms if alarm.state == state)

    if priority is not None:
        alarms = tuple(
            alarm for alarm in alarms if alarm.priority == priority
        )

    if machine_id is not None:
        alarms = tuple(
            alarm for alarm in alarms if alarm.machine_id == machine_id
        )

    return alarms


@app.get(
    "/api/v1/alarms/{alarm_id}",
    response_model=AlarmResponse,
    tags=["Alarms"],
)
def get_alarm(alarm_id: str):
    return _require_alarm(alarm_id)


@app.post(
    "/api/v1/alarms/{alarm_id}/acknowledge",
    response_model=AlarmResponse,
    tags=["Alarms"],
)
def acknowledge_alarm(alarm_id: str, payload: AlarmAcknowledge):
    _require_alarm(alarm_id)
    try:
        return alarm_manager.acknowledge(
            alarm_id,
            actor=payload.actor,
            timestamp_ms=time.time_ns() // 1_000_000,
        )
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from None


@app.post(
    "/api/v1/alarms/{alarm_id}/clear",
    response_model=AlarmResponse,
    tags=["Alarms"],
)
def clear_alarm(alarm_id: str):
    _require_alarm(alarm_id)
    try:
        return alarm_manager.clear(
            alarm_id,
            timestamp_ms=time.time_ns() // 1_000_000,
        )
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from None


@app.post(
    "/api/v1/alarms/{alarm_id}/shelve",
    response_model=AlarmResponse,
    tags=["Alarms"],
)
def shelve_alarm(alarm_id: str, payload: AlarmShelve):
    _require_alarm(alarm_id)
    try:
        return alarm_manager.shelve(
            alarm_id,
            until_ms=payload.until_ms,
            now_ms=time.time_ns() // 1_000_000,
        )
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from None


@app.post(
    "/api/v1/alarms/{alarm_id}/unshelve",
    response_model=AlarmResponse,
    tags=["Alarms"],
)
def unshelve_alarm(alarm_id: str):
    _require_alarm(alarm_id)
    try:
        return alarm_manager.unshelve(
            alarm_id,
            timestamp_ms=time.time_ns() // 1_000_000,
        )
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from None


# ---------------------------------------------------------------------
# Simulation
# ---------------------------------------------------------------------

@app.post("/api/v1/simulation/run", tags=["Simulation"])
def start_simulation(payload: SimulationRequest):
    try:
        global alarm_manager

        report = run_demo(
            output_dir="artifacts/api",
            duration_seconds=payload.duration_seconds,
            sample_interval_ms=payload.sample_interval_ms,
            seed=payload.seed,
            database_path=DATABASE_PATH,
        )

        # Reload alarms created by the simulation from persistent storage.
        alarm_manager = AlarmManager(
            id_factory=lambda: f"alarm-{uuid.uuid4().hex[:12]}",
            store=alarm_store,
        )
        return report
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from None


@app.get("/api/v1/simulation/report", tags=["Simulation"])
def get_simulation_report():
    report_path = Path("artifacts/api/report.json")
    if not report_path.exists():
        raise HTTPException(
            status_code=404,
            detail="No simulation report is available. Run a simulation first.",
        )

    import json

    return json.loads(report_path.read_text(encoding="utf-8"))
