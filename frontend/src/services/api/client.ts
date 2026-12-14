import type {
  Alarm,
  Asset,
  DashboardSnapshot,
  SensorReading,
  SensorTag
} from "../../types/telemetry";
import { createDemoSnapshot } from "../../mocks/dashboard";

const API_BASE =
  import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000";

async function request<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      Accept: "application/json",
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...options.headers
    },
    signal: AbortSignal.timeout(10000)
  });

  if (!response.ok) {
    const details = await response.text().catch(() => "");
    throw new Error(
      `API request failed (${response.status})${details ? `: ${details}` : ""}`
    );
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}

export async function getDashboardSnapshot(): Promise<DashboardSnapshot> {
  try {
    const [assets, alarms] = await Promise.all([
      request<Asset[]>("/api/v1/assets"),
      request<Alarm[]>("/api/v1/alarms")
    ]);

    let readings: SensorReading[] = [];
    let selectedSensor: string | null = null;

    if (assets.length > 0) {
      try {
        const tags = await request<SensorTag[]>(
          `/api/v1/assets/${encodeURIComponent(assets[0].id)}/tags`
        );

        const preferred =
          tags.find((tag) =>
            /temperature|vibration|pressure|current/i.test(
              `${tag.name} ${tag.quantity}`
            )
          ) ?? tags[0];

        if (preferred) {
          selectedSensor = preferred.name;

          const params = new URLSearchParams({
            machine_id: assets[0].id,
            sensor: preferred.name,
            limit: "120"
          });

          readings = await request<SensorReading[]>(
            `/api/v1/readings?${params.toString()}`
          );
        }
      } catch {
        // Asset and alarm data remain available if telemetry is unavailable.
      }
    }

    return {
      assets,
      alarms,
      readings,
      selectedSensor,
      source: "api",
      lastUpdated: Date.now()
    };
  } catch {
    // Demo data is used only when the API cannot be reached.
    return createDemoSnapshot();
  }
}

export async function acknowledgeAlarm(
  alarmId: string,
  actor: string
): Promise<unknown> {
  return request<unknown>(
    `/api/v1/alarms/${encodeURIComponent(alarmId)}/acknowledge`,
    {
      method: "POST",
      body: JSON.stringify({ actor })
    }
  );
}

export async function clearAlarm(alarmId: string): Promise<unknown> {
  return request<unknown>(
    `/api/v1/alarms/${encodeURIComponent(alarmId)}/clear`,
    {
      method: "POST"
    }
  );
}
