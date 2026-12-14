import type {
  Alarm,
  Asset,
  DashboardSnapshot,
  SensorReading
} from "../types/telemetry";

const demoAssets: Asset[] = [
  {
    id: "MTR-001",
    area_id: "AREA-A",
    asset_class: "motor",
    name_en: "Main Drive Motor",
    name_ar: "محرك التشغيل الرئيسي",
    criticality: 4,
    status: "healthy",
    profile_id: null
  },
  {
    id: "PMP-002",
    area_id: "AREA-A",
    asset_class: "pump",
    name_en: "Cooling Water Pump",
    name_ar: "مضخة مياه التبريد",
    criticality: 3,
    status: "warning",
    profile_id: null
  },
  {
    id: "FAN-003",
    area_id: "AREA-B",
    asset_class: "fan",
    name_en: "Exhaust Fan",
    name_ar: "مروحة العادم",
    criticality: 2,
    status: "healthy",
    profile_id: null
  },
  {
    id: "CMP-004",
    area_id: "AREA-B",
    asset_class: "compressor",
    name_en: "Air Compressor",
    name_ar: "ضاغط الهواء",
    criticality: 4,
    status: "critical",
    profile_id: null
  },
  {
    id: "GBX-005",
    area_id: "AREA-C",
    asset_class: "gearbox",
    name_en: "Conveyor Gearbox",
    name_ar: "علبة تروس الناقل",
    criticality: 2,
    status: "offline",
    profile_id: null
  }
];

function makeDemoReadings(): SensorReading[] {
  const now = Date.now();
  return Array.from({ length: 24 }, (_, index) => {
    const value =
      68 +
      Math.sin(index * 0.48) * 5 +
      index * 0.32 +
      (index > 17 ? (index - 17) * 1.3 : 0);

    return {
      machine_id: "MTR-001",
      sensor: "temperature",
      timestamp_ms: now - (23 - index) * 60_000,
      value: Number(value.toFixed(2)),
      unit: "°C",
      quantity: "temperature"
    };
  });
}

function makeDemoAlarms(): Alarm[] {
  const now = Date.now();

  return [
    {
      alarm_id: "DEMO-ALM-001",
      machine_id: "CMP-004",
      sensor: "temperature",
      rule_id: "TEMP_HIGH",
      priority: "P1",
      sources: ["zscore", "cusum"],
      created_at_ms: now - 4 * 60_000,
      updated_at_ms: now - 4 * 60_000,
      state: "active",
      acknowledged_by: null,
      acknowledged_at_ms: null,
      cleared_at_ms: null,
      shelved_until_ms: null
    },
    {
      alarm_id: "DEMO-ALM-002",
      machine_id: "PMP-002",
      sensor: "vibration",
      rule_id: "VIBRATION_WARNING",
      priority: "P2",
      sources: ["zscore"],
      created_at_ms: now - 18 * 60_000,
      updated_at_ms: now - 12 * 60_000,
      state: "acknowledged",
      acknowledged_by: "Operator",
      acknowledged_at_ms: now - 12 * 60_000,
      cleared_at_ms: null,
      shelved_until_ms: null
    },
    {
      alarm_id: "DEMO-ALM-003",
      machine_id: "MTR-001",
      sensor: "temperature",
      rule_id: "TEMP_DEVIATION",
      priority: "P3",
      sources: ["cusum"],
      created_at_ms: now - 55 * 60_000,
      updated_at_ms: now - 40 * 60_000,
      state: "cleared",
      acknowledged_by: "Operator",
      acknowledged_at_ms: now - 48 * 60_000,
      cleared_at_ms: now - 40 * 60_000,
      shelved_until_ms: null
    }
  ];
}

export function createDemoSnapshot(): DashboardSnapshot {
  return {
    assets: demoAssets,
    alarms: makeDemoAlarms(),
    readings: makeDemoReadings(),
    selectedSensor: "temperature",
    source: "demo",
    lastUpdated: Date.now()
  };
}
