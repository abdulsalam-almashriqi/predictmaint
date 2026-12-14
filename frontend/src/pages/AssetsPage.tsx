import { useMemo, useState } from "react";
import { Search, Cpu, RefreshCw, WifiOff, CircleHelp } from "lucide-react";
import { useDashboard } from "../hooks/useDashboard";
import type { Asset } from "../types/telemetry";

type AssetStatus =
  | "healthy"
  | "warning"
  | "critical"
  | "offline"
  | "unknown";

function getStatus(status: string): AssetStatus {
  const value = status.toLowerCase();

  if (["healthy", "normal", "running", "operational"].includes(value)) {
    return "healthy";
  }

  if (["warning", "degraded"].includes(value)) return "warning";
  if (["critical", "fault", "failed"].includes(value)) return "critical";
  if (["offline", "disconnected"].includes(value)) return "offline";

  return "unknown";
}

const statusStyles: Record<AssetStatus, string> = {
  healthy: "text-emerald-400 bg-emerald-400/10 border-emerald-400/20",
  warning: "text-amber-400 bg-amber-400/10 border-amber-400/20",
  critical: "text-rose-400 bg-rose-400/10 border-rose-400/20",
  offline: "text-slate-400 bg-slate-400/10 border-slate-400/20",
  unknown: "text-slate-300 bg-slate-500/10 border-slate-500/20"
};

function AssetCard({ asset }: { asset: Asset }) {
  const status = getStatus(asset.status);

  return (
    <article className="panel transition hover:border-slate-600">
      <div className="flex items-start justify-between gap-3">
        <div className="flex min-w-0 items-center gap-3">
          <div className="rounded-xl bg-sky-400/10 p-3 text-sky-400">
            <Cpu size={21} />
          </div>

          <div className="min-w-0">
            <h2 className="truncate text-sm font-semibold text-white">
              {asset.name_en}
            </h2>
            <p className="mt-1 truncate font-mono text-[11px] text-slate-500">
              {asset.id}
            </p>
          </div>
        </div>

        <span
          className={`status-pill shrink-0 border ${statusStyles[status]}`}
        >
          {status}
        </span>
      </div>

      <div className="mt-5 grid grid-cols-2 gap-4 border-t border-industrial-border pt-4">
        <div>
          <p className="text-[10px] uppercase tracking-wider text-slate-500">
            Equipment class
          </p>
          <p className="mt-1 text-xs font-medium capitalize text-slate-200">
            {asset.asset_class}
          </p>
        </div>

        <div>
          <p className="text-[10px] uppercase tracking-wider text-slate-500">
            Area
          </p>
          <p className="mt-1 text-xs font-medium text-slate-200">
            {asset.area_id}
          </p>
        </div>

        <div>
          <p className="text-[10px] uppercase tracking-wider text-slate-500">
            Criticality
          </p>
          <p className="mt-1 text-xs font-medium text-slate-200">
            {asset.criticality ?? "Not specified"}
          </p>
        </div>

        <div>
          <p className="text-[10px] uppercase tracking-wider text-slate-500">
            Raw status
          </p>
          <p className="mt-1 text-xs font-medium text-slate-200">
            {asset.status}
          </p>
        </div>
      </div>
    </article>
  );
}

export default function AssetsPage() {
  const { data, loading, error } = useDashboard();
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");

  const assets = data?.assets ?? [];

  const filteredAssets = useMemo(() => {
    const query = search.trim().toLowerCase();

    return assets.filter((asset) => {
      const matchesSearch =
        !query ||
        asset.name_en.toLowerCase().includes(query) ||
        asset.name_ar.toLowerCase().includes(query) ||
        asset.id.toLowerCase().includes(query);

      const matchesStatus =
        statusFilter === "all" ||
        getStatus(asset.status) === statusFilter;

      return matchesSearch && matchesStatus;
    });
  }, [assets, search, statusFilter]);

  const counts = {
    healthy: assets.filter((a) => getStatus(a.status) === "healthy").length,
    warning: assets.filter((a) => getStatus(a.status) === "warning").length,
    critical: assets.filter((a) => getStatus(a.status) === "critical").length,
    offline: assets.filter((a) => getStatus(a.status) === "offline").length
  };

  if (loading && !data) {
    return (
      <div className="flex min-h-64 items-center justify-center text-slate-400">
        <RefreshCw className="ms-3 animate-spin text-emerald-400" size={19} />
        Loading equipment...
      </div>
    );
  }

  if (!data) {
    return (
      <div className="panel text-sm text-rose-300">
        {error ?? "Equipment data is unavailable."}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {data.source === "demo" && (
        <div className="flex items-center gap-2 rounded-lg border border-amber-400/20 bg-amber-400/[0.06] px-4 py-3 text-xs text-amber-300">
          <WifiOff size={15} />
          Demo data is displayed. No live plant data is available.
        </div>
      )}

      {error && (
        <div className="rounded-lg border border-rose-400/20 bg-rose-400/5 px-4 py-3 text-xs text-rose-300">
          {error}
        </div>
      )}

      <div>
        <p className="text-xs text-slate-500">Plant operations / Equipment</p>
        <h1 className="mt-2 text-2xl font-semibold text-white">
          Asset Monitoring
        </h1>
        <p className="mt-2 text-sm text-slate-500">
          Monitor registered equipment, classifications and operational status.
        </p>
      </div>

      <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
        {[
          { label: "Total equipment", value: assets.length, color: "text-white" },
          { label: "Healthy", value: counts.healthy, color: "text-emerald-400" },
          { label: "Warning", value: counts.warning, color: "text-amber-400" },
          { label: "Critical", value: counts.critical, color: "text-rose-400" }
        ].map((item) => (
          <div className="panel" key={item.label}>
            <p className="text-xs text-slate-500">{item.label}</p>
            <p className={`metric-value mt-3 text-2xl font-semibold ${item.color}`}>
              {item.value}
            </p>
          </div>
        ))}
      </div>

      <section className="panel space-y-4">
        <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
          <div>
            <h2 className="text-sm font-semibold text-white">
              Registered equipment
            </h2>
            <p className="mt-1 text-xs text-slate-500">
              {filteredAssets.length} of {assets.length} equipment records
            </p>
          </div>

          <div className="flex flex-col gap-2 sm:flex-row">
            <div className="flex items-center gap-2 rounded-lg border border-industrial-border bg-industrial-bg px-3">
              <Search size={16} className="text-slate-500" />
              <input
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Search equipment..."
                className="w-full bg-transparent py-2.5 text-xs text-white outline-none placeholder:text-slate-600 sm:w-52"
              />
            </div>

            <select
              value={statusFilter}
              onChange={(event) => setStatusFilter(event.target.value)}
              className="rounded-lg border border-industrial-border bg-industrial-bg px-3 py-2.5 text-xs text-slate-300 outline-none"
            >
              <option value="all">All statuses</option>
              <option value="healthy">Healthy</option>
              <option value="warning">Warning</option>
              <option value="critical">Critical</option>
              <option value="offline">Offline</option>
              <option value="unknown">Unknown</option>
            </select>
          </div>
        </div>

        {filteredAssets.length > 0 ? (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 2xl:grid-cols-3">
            {filteredAssets.map((asset) => (
              <AssetCard key={asset.id} asset={asset} />
            ))}
          </div>
        ) : (
          <div className="flex min-h-48 flex-col items-center justify-center text-center">
            <CircleHelp size={27} className="text-slate-600" />
            <p className="mt-3 text-sm text-slate-300">
              {assets.length === 0
                ? "No equipment registered"
                : "No equipment matches your filters"}
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Try changing the search term or status filter.
            </p>
          </div>
        )}
      </section>
    </div>
  );
}
