/**
 * Frontend contracts matching the current PredictMaint FastAPI schemas.
 */

export type AssetClass =
  | "motor"
  | "pump"
  | "fan"
  | "compressor"
  | "gearbox";

export type AlarmPriority = "P1" | "P2" | "P3" | "P4";

export type AlarmState = "active" | "acknowledged" | "cleared";

export interface Asset {
  id: string;
  area_id: string;
  asset_class: AssetClass;
  name_en: string;
  name_ar: string;
  criticality: number | null;
  status: string;
  profile_id: string | null;
}

export interface SensorTag {
  id: number;
  asset_id: string;
  name: string;
  quantity: string;
  unit: string;
  min_valid: number | null;
  max_valid: number | null;
  sample_hz: number | null;
  source: string | null;
}

export interface SensorReading {
  machine_id: string;
  sensor: string;
  timestamp_ms: number;
  value: number;
  unit: string;
  quantity: string | null;
}

export interface Alarm {
  alarm_id: string;
  machine_id: string;
  sensor: string;
  rule_id: string;
  priority: AlarmPriority;
  sources: string[];
  created_at_ms: number;
  updated_at_ms: number;
  state: AlarmState;
  acknowledged_by: string | null;
  acknowledged_at_ms: number | null;
  cleared_at_ms: number | null;
  shelved_until_ms: number | null;
}

export type DataSource = "api" | "demo";

export interface DashboardSnapshot {
  assets: Asset[];
  alarms: Alarm[];
  readings: SensorReading[];
  selectedSensor: string | null;
  source: DataSource;
  lastUpdated: number;
}
