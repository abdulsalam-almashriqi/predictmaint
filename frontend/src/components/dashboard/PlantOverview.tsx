import {
  Activity,
  AlertTriangle,
  Bell,
  CheckCircle2,
  ChevronDown,
  CircleHelp,
  Clock3,
  Cpu,
  Gauge,
  LayoutDashboard,
  Menu,
  RefreshCw,
  Settings2,
  ShieldCheck,
  Wifi,
  WifiOff,
  Wrench,
  X
} from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis
} from "recharts";
import { useState } from "react";
import { useDashboard } from "../../hooks/useDashboard";
import type { Alarm, Asset } from "../../types/telemetry";

function formatTime(timestamp: number) {
  return new Intl.DateTimeFormat("en", {
    hour: "2-digit",
    minute: "2-digit"
  }).format(timestamp);
}

function statusOf(status: string) {
  const value = status.toLowerCase();

  if (["healthy", "normal", "running", "operational"].includes(value)) {
    return "healthy";
  }
  if (["warning", "degraded"].includes(value)) return "warning";
  if (["critical", "fault", "failed"].includes(value)) return "critical";
  if (["offline", "disconnected"].includes(value)) return "offline";

  return "unknown";
}

const statusStyles: Record<string, string> = {
  healthy: "text-emerald-400 bg-emerald-400/10 border-emerald-400/20",
  warning: "text-amber-400 bg-amber-400/10 border-amber-400/20",
  critical: "text-rose-400 bg-rose-400/10 border-rose-400/20",
  offline: "text-slate-400 bg-slate-400/10 border-slate-400/20",
  unknown: "text-slate-300 bg-slate-500/10 border-slate-500/20"
};

function Panel({
  title,
  subtitle,
  action,
  children,
  className = ""
}: {
  title: string;
  subtitle?: string;
  action?: React.ReactNode;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <section className={`panel ${className}`}>
      <div className="mb-5 flex items-start justify-between gap-3">
        <div>
          <h2 className="text-sm font-semibold text-slate-100">{title}</h2>
          {subtitle && <p className="mt-1 text-xs text-slate-500">{subtitle}</p>}
        </div>
        {action}
      </div>
      {children}
    </section>
  );
}

function MetricCard({
  label,
  value,
  detail,
  icon: Icon,
  tone
}: {
  label: string;
  value: string | number;
  detail: string;
  icon: typeof Cpu;
  tone: "blue" | "green" | "amber" | "red";
}) {
  const tones = {
    blue: "bg-sky-400/10 text-sky-400",
    green: "bg-emerald-400/10 text-emerald-400",
    amber: "bg-amber-400/10 text-amber-400",
    red: "bg-rose-400/10 text-rose-400"
  };

  return (
    <div className="panel min-w-0">
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-slate-400">{label}</span>
        <span className={`rounded-lg p-2 ${tones[tone]}`}>
          <Icon size={17} />
        </span>
      </div>
      <div className="mt-4 flex items-end gap-2">
        <span className="metric-value text-3xl font-semibold text-white">
          {value}
        </span>
      </div>
      <p className="mt-2 text-xs text-slate-500">{detail}</p>
    </div>
  );
}

function AssetCard({ asset }: { asset: Asset }) {
  const status = statusOf(asset.status);
  const style = statusStyles[status];

  return (
    <div className="rounded-xl border border-industrial-border bg-industrial-elevated/60 p-4 transition hover:border-slate-600">
      <div className="flex items-start justify-between gap-2">
        <div className="flex min-w-0 items-center gap-3">
          <div className="rounded-lg bg-slate-700/50 p-2.5 text-slate-300">
            <Cpu size={19} />
          </div>
          <div className="min-w-0">
            <p className="truncate text-sm font-medium text-slate-100">
              {asset.name_en}
            </p>
            <p className="mt-1 text-xs text-slate-500">{asset.id}</p>
          </div>
        </div>
        <span className={`status-pill ${style}`}>
          {status === "unknown" ? "Unknown" : status}
        </span>
      </div>
      <div className="mt-4 flex items-center justify-between border-t border-industrial-border pt-3 text-xs text-slate-500">
        <span className="capitalize">{asset.asset_class}</span>
        <span>Area {asset.area_id}</span>
      </div>
    </div>
  );
}

function priorityStyle(priority: string) {
  if (priority === "P1") return "text-rose-400 bg-rose-400/10";
  if (priority === "P2") return "text-amber-400 bg-amber-400/10";
  if (priority === "P3") return "text-sky-400 bg-sky-400/10";
  return "text-slate-400 bg-slate-400/10";
}

function AlarmRow({ alarm }: { alarm: Alarm }) {
  return (
    <div className="grid grid-cols-[auto_1fr_auto] items-center gap-3 border-b border-industrial-border/70 py-3 last:border-0">
      <span className={`rounded-md px-2 py-1 text-[10px] font-bold ${priorityStyle(alarm.priority)}`}>
        {alarm.priority}
      </span>
      <div className="min-w-0">
        <p className="truncate text-xs font-medium text-slate-200">
          {alarm.machine_id} · {alarm.sensor}
        </p>
        <p className="mt-1 truncate text-[11px] text-slate-500">
          {alarm.rule_id}
        </p>
      </div>
      <span className="text-[10px] capitalize text-slate-500">
        {alarm.state}
      </span>
    </div>
  );
}

export default function PlantOverview() {
  const { data, loading, error, refresh } = useDashboard();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  if (loading && !data) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-industrial-bg">
        <div className="text-center">
          <RefreshCw className="mx-auto animate-spin text-emerald-400" />
          <p className="mt-3 text-sm text-slate-400">Loading plant overview…</p>
        </div>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-industrial-bg text-slate-300">
        {error ?? "Dashboard data is unavailable."}
      </div>
    );
  }

  const { assets, alarms, readings, source, lastUpdated } = data;
  const activeAlarms = alarms.filter((alarm) => alarm.state === "active");
  const healthyAssets = assets.filter(
    (asset) => statusOf(asset.status) === "healthy"
  ).length;
  const warningAssets = assets.filter(
    (asset) => statusOf(asset.status) === "warning"
  ).length;
  const criticalAssets = assets.filter(
    (asset) => statusOf(asset.status) === "critical"
  ).length;

  const chartData = readings.map((reading) => ({
    time: formatTime(reading.timestamp_ms),
    value: reading.value
  }));

  const latestReading = readings[readings.length - 1];

  return (
    <div className="min-h-screen bg-industrial-bg text-industrial-text">
      <aside className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-industrial-border bg-[#131F29] transition-transform lg:translate-x-0 ${mobileMenuOpen ? "translate-x-0" : "-translate-x-full"}`}>
        <div className="flex h-[76px] items-center justify-between border-b border-industrial-border px-6">
          <div className="flex items-center gap-3">
            <div className="rounded-xl bg-emerald-400/10 p-2 text-emerald-400">
              <Activity size={22} />
            </div>
            <div>
              <p className="text-base font-bold tracking-wide text-white">PredictMaint</p>
              <p className="text-[10px] tracking-[0.18em] text-slate-500">INDUSTRIAL PLATFORM</p>
            </div>
          </div>
          <button className="text-slate-400 lg:hidden" onClick={() => setMobileMenuOpen(false)} aria-label="Close menu">
            <X size={19} />
          </button>
        </div>

        <div className="px-4 py-6">
          <p className="mb-3 px-3 text-[10px] font-semibold uppercase tracking-[0.18em] text-slate-600">Workspace</p>
          <nav className="space-y-1">
            <div className="nav-active"><LayoutDashboard size={17} /> Plant Overview</div>
            <div className="nav-item"><Cpu size={17} /> Asset Monitoring</div>
            <div className="nav-item"><Bell size={17} /> Alarm Center <span className="ml-auto rounded-md bg-rose-400/10 px-2 py-0.5 text-[10px] text-rose-400">{activeAlarms.length}</span></div>
            <div className="nav-item"><Wrench size={17} /> Maintenance</div>
          </nav>

          <p className="mb-3 mt-9 px-3 text-[10px] font-semibold uppercase tracking-[0.18em] text-slate-600">System</p>
          <nav className="space-y-1">
            <div className="nav-item"><Settings2 size={17} /> Settings</div>
          </nav>
        </div>

        <div className="mt-auto border-t border-industrial-border p-4">
          <div className="flex items-center gap-3 rounded-xl bg-industrial-elevated p-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-full bg-sky-400/10 text-xs font-semibold text-sky-400">OP</div>
            <div>
              <p className="text-xs font-medium text-slate-200">Plant Operator</p>
              <p className="mt-1 text-[10px] text-slate-500">Control room</p>
            </div>
            <ChevronDown className="ml-auto text-slate-500" size={15} />
          </div>
        </div>
      </aside>

      {mobileMenuOpen && (
        <button className="fixed inset-0 z-30 bg-black/60 lg:hidden" onClick={() => setMobileMenuOpen(false)} aria-label="Close navigation overlay" />
      )}

      <main className="min-h-screen lg:pl-64">
        <header className="sticky top-0 z-20 flex h-[76px] items-center justify-between border-b border-industrial-border bg-[#101820]/95 px-4 backdrop-blur-xl sm:px-7">
          <div className="flex items-center gap-3">
            <button className="text-slate-400 lg:hidden" onClick={() => setMobileMenuOpen(true)} aria-label="Open menu">
              <Menu size={21} />
            </button>
            <div>
              <p className="text-sm font-semibold text-white">Plant Overview</p>
              <p className="mt-1 hidden text-[11px] text-slate-500 sm:block">Industrial operations / Fleet monitoring</p>
            </div>
          </div>
          <div className="flex items-center gap-3 sm:gap-5">
            <div className="hidden items-center gap-2 text-[11px] text-slate-500 sm:flex">
              {source === "api" ? <Wifi size={14} className="text-emerald-400" /> : <WifiOff size={14} className="text-amber-400" />}
              {source === "api" ? "API connected" : "Demo mode"}
            </div>
            <div className="hidden text-right sm:block">
              <p className="text-xs text-slate-300">Last update</p>
              <p className="mt-1 font-mono text-[10px] text-slate-500">{formatTime(lastUpdated)}</p>
            </div>
            <button onClick={() => void refresh()} className="rounded-lg border border-industrial-border p-2 text-slate-400 transition hover:bg-industrial-elevated hover:text-white" aria-label="Refresh dashboard">
              <RefreshCw size={16} />
            </button>
          </div>
        </header>

        <div className="mx-auto max-w-[1600px] space-y-6 p-4 sm:p-7">
          {source === "demo" && (
            <div className="flex items-center gap-2 rounded-lg border border-amber-400/20 bg-amber-400/[0.06] px-4 py-3 text-xs text-amber-300">
              <CircleHelp size={15} />
              Demo data is being displayed because the PredictMaint API is unreachable. No live plant data is shown.
            </div>
          )}

          {error && (
            <div className="rounded-lg border border-rose-400/20 bg-rose-400/5 px-4 py-3 text-xs text-rose-300">{error}</div>
          )}

          <div className="flex flex-wrap items-end justify-between gap-3">
            <div>
              <p className="text-xs text-slate-500">Sunday, November 29, 2026</p>
              <h1 className="mt-2 text-2xl font-semibold tracking-tight text-white sm:text-[28px]">Operations Overview</h1>
              <p className="mt-2 text-sm text-slate-500">Monitor equipment health and operational alarms across your plant.</p>
            </div>
            <div className="flex items-center gap-2 rounded-lg border border-industrial-border bg-industrial-panel px-3 py-2 text-xs text-slate-400">
              <span className={`h-2 w-2 rounded-full ${source === "api" ? "bg-emerald-400" : "bg-amber-400"}`} />
              {source === "api" ? "Connected to backend" : "Local demonstration"}
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <MetricCard label="Total Equipment" value={assets.length} detail="Registered assets" icon={Cpu} tone="blue" />
            <MetricCard label="Healthy Equipment" value={healthyAssets} detail={`${assets.length ? Math.round((healthyAssets / assets.length) * 100) : 0}% of registered equipment`} icon={ShieldCheck} tone="green" />
            <MetricCard label="Active Alarms" value={activeAlarms.length} detail={`${alarms.filter((alarm) => alarm.state === "acknowledged").length} acknowledged`} icon={AlertTriangle} tone="red" />
            <MetricCard label="Average RUL" value="N/A" detail="RUL model is not exposed by the current API" icon={Clock3} tone="amber" />
          </div>

          <div className="grid grid-cols-1 gap-5 xl:grid-cols-[1.55fr_1fr]">
            <Panel
              title="Equipment Health Distribution"
              subtitle="Operational status based on registered asset status"
              action={<span className="text-[10px] text-slate-500">{assets.length} assets</span>}
            >
              {assets.length === 0 ? (
                <div className="flex min-h-36 items-center justify-center text-sm text-slate-500">No equipment has been registered yet.</div>
              ) : (
                <>
                  <div className="mb-6 flex h-3 overflow-hidden rounded-full bg-slate-700/60">
                    {healthyAssets > 0 && <div className="bg-emerald-400" style={{ width: `${(healthyAssets / assets.length) * 100}%` }} />}
                    {warningAssets > 0 && <div className="bg-amber-400" style={{ width: `${(warningAssets / assets.length) * 100}%` }} />}
                    {criticalAssets > 0 && <div className="bg-rose-500" style={{ width: `${(criticalAssets / assets.length) * 100}%` }} />}
                    {assets.length - healthyAssets - warningAssets - criticalAssets > 0 && <div className="bg-slate-500" style={{ width: `${((assets.length - healthyAssets - warningAssets - criticalAssets) / assets.length) * 100}%` }} />}
                  </div>
                  <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
                    {[
                      { label: "Healthy", count: healthyAssets, color: "bg-emerald-400" },
                      { label: "Warning", count: warningAssets, color: "bg-amber-400" },
                      { label: "Critical", count: criticalAssets, color: "bg-rose-500" },
                      { label: "Other / Unknown", count: assets.length - healthyAssets - warningAssets - criticalAssets, color: "bg-slate-500" }
                    ].map((item) => (
                      <div key={item.label} className="flex items-center gap-2">
                        <span className={`h-2.5 w-2.5 rounded-sm ${item.color}`} />
                        <div>
                          <p className="text-lg font-semibold text-white metric-value">{item.count}</p>
                          <p className="text-[10px] text-slate-500">{item.label}</p>
                        </div>
                      </div>
                    ))}
                  </div>
                </>
              )}
            </Panel>

            <Panel title="Operational Summary" subtitle="Current equipment state">
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3"><CheckCircle2 size={17} className="text-emerald-400" /><span className="text-xs text-slate-300">Healthy assets</span></div>
                  <span className="metric-value text-sm text-white">{healthyAssets}</span>
                </div>
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3"><AlertTriangle size={17} className="text-amber-400" /><span className="text-xs text-slate-300">Degraded assets</span></div>
                  <span className="metric-value text-sm text-white">{warningAssets}</span>
                </div>
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3"><AlertTriangle size={17} className="text-rose-400" /><span className="text-xs text-slate-300">Critical assets</span></div>
                  <span className="metric-value text-sm text-white">{criticalAssets}</span>
                </div>
                <div className="border-t border-industrial-border pt-4">
                  <div className="flex items-center justify-between text-xs">
                    <span className="text-slate-500">Unacknowledged alarms</span>
                    <span className="font-semibold text-rose-400">{activeAlarms.length}</span>
                  </div>
                </div>
              </div>
            </Panel>
          </div>

          <div className="grid grid-cols-1 gap-5 xl:grid-cols-[1.55fr_1fr]">
            <Panel
              title="Sensor Telemetry"
              subtitle={
                latestReading
                  ? `${latestReading.machine_id} · ${data.selectedSensor ?? latestReading.sensor}`
                  : "Recent sensor readings"
              }
              action={latestReading ? <span className="font-mono text-xs text-emerald-400">{latestReading.value.toFixed(2)} {latestReading.unit}</span> : undefined}
            >
              {chartData.length > 0 ? (
                <div className="h-[240px] w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={chartData} margin={{ top: 8, right: 8, left: -20, bottom: 0 }}>
                      <defs>
                        <linearGradient id="telemetryFill" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="0%" stopColor="#10B981" stopOpacity={0.28} />
                          <stop offset="95%" stopColor="#10B981" stopOpacity={0} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid stroke="#293B4B" strokeDasharray="3 5" vertical={false} />
                      <XAxis dataKey="time" tick={{ fill: "#718096", fontSize: 10 }} axisLine={false} tickLine={false} minTickGap={28} />
                      <YAxis tick={{ fill: "#718096", fontSize: 10 }} axisLine={false} tickLine={false} />
                      <Tooltip contentStyle={{ background: "#17232E", border: "1px solid #293B4B", borderRadius: 10, fontSize: 12 }} labelStyle={{ color: "#CBD5E1" }} />
                      <Area type="monotone" dataKey="value" stroke="#10B981" strokeWidth={2} fill="url(#telemetryFill)" />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="flex h-[240px] flex-col items-center justify-center text-center">
                  <Activity size={26} className="text-slate-600" />
                  <p className="mt-3 text-sm text-slate-400">No sensor readings available</p>
                  <p className="mt-1 text-xs text-slate-600">Register equipment, configure tags and run a simulation.</p>
                </div>
              )}
              <div className="mt-3 flex items-center justify-between border-t border-industrial-border pt-3 text-[10px] text-slate-500">
                <span>{source === "demo" ? "Illustrative demo telemetry" : "Stored sensor readings from API"}</span>
                <span>{readings.length} samples</span>
              </div>
            </Panel>

            <Panel title="Recent Alarms" subtitle="Latest alarm records" action={<span className="text-[10px] text-slate-500">{alarms.length} total</span>}>
              {alarms.length > 0 ? (
                <div>
                  {alarms.slice(0, 5).map((alarm) => <AlarmRow key={alarm.alarm_id} alarm={alarm} />)}
                </div>
              ) : (
                <div className="flex h-40 flex-col items-center justify-center text-center">
                  <Bell size={25} className="text-slate-600" />
                  <p className="mt-3 text-sm text-slate-400">No alarms recorded</p>
                  <p className="mt-1 text-xs text-slate-600">New alarms will appear here.</p>
                </div>
              )}
            </Panel>
          </div>

          <Panel title="Equipment Fleet" subtitle="Registered industrial assets">
            {assets.length > 0 ? (
              <div className="grid grid-cols-1 gap-3 md:grid-cols-2 2xl:grid-cols-3">
                {assets.map((asset) => <AssetCard key={asset.id} asset={asset} />)}
              </div>
            ) : (
              <div className="rounded-lg border border-dashed border-industrial-border py-12 text-center">
                <Gauge size={26} className="mx-auto text-slate-600" />
                <p className="mt-3 text-sm text-slate-400">Your equipment fleet is empty</p>
                <p className="mt-1 text-xs text-slate-600">Add assets through the PredictMaint API to see them here.</p>
              </div>
            )}
          </Panel>

          <footer className="flex flex-wrap items-center justify-between gap-2 border-t border-industrial-border py-4 text-[10px] text-slate-600">
            <span>PredictMaint Industrial Predictive Maintenance · v1.0</span>
            <span>Dashboard refresh interval: 15 seconds</span>
          </footer>
        </div>
      </main>
    </div>
  );
}
