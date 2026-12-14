import { useCallback, useEffect, useState } from "react";
import { getDashboardSnapshot } from "../services/api/client";
import type { DashboardSnapshot } from "../types/telemetry";

const refreshInterval = Number(
  import.meta.env.VITE_REFRESH_INTERVAL_MS ?? 15000
);

export function useDashboard() {
  const [data, setData] = useState<DashboardSnapshot | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    try {
      const snapshot = await getDashboardSnapshot();
      setData(snapshot);
      setError(null);
    } catch {
      setError("Unable to load dashboard data.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
    const timer = window.setInterval(() => void refresh(), refreshInterval);
    return () => window.clearInterval(timer);
  }, [refresh]);

  return { data, loading, error, refresh };
}
