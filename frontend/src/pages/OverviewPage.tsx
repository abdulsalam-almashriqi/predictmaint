import {
  Activity,
  AlertTriangle,
  Bell,
  CircleHelp,
  Clock3,
  Cpu,
  Gauge,
  RefreshCw,
  ShieldCheck,
  Wifi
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

import { Link } from "react-router-dom";

import { useDashboard } from "../hooks/useDashboard";
import { getEquipmentStatus } from "../design-system/status";
import { useLocale } from "../providers/LocaleProvider";

import Panel from "../components/ui/Panel";
import KpiCard from "../components/ui/KpiCard";
import AlarmSummaryRow from "../components/alarms/AlarmSummaryRow";

import type { EquipmentStatus } from "../design-system/status";

function formatTime(timestamp: number, locale: "en" | "ar") {
  return new Intl.DateTimeFormat(
    locale === "ar" ? "ar-YE" : "en-US",
    {
      hour: "2-digit",
      minute: "2-digit"
    }
  ).format(timestamp);
}

function formatDate(timestamp: number, locale: "en" | "ar") {
  return new Intl.DateTimeFormat(
    locale === "ar" ? "ar-YE" : "en-US",
    {
      weekday: "long",
      day: "numeric",
      month: "long",
      year: "numeric"
    }
  ).format(timestamp);
}

function formatLastUpdated(timestamp: number, locale: "en" | "ar") {
  return new Intl.DateTimeFormat(
    locale === "ar" ? "ar-YE" : "en-US",
    {
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit"
    }
  ).format(timestamp);
}

const statusColors: Record<EquipmentStatus, string> = {
  healthy: "#16A37A",
  warning: "#D99A28",
  critical: "#DC4545",
  offline: "#78879A",
  standby: "#64748B",
  unknown: "#475569"
};

export default function OverviewPage() {
  const { data, loading, error } = useDashboard();
  const { locale, t } = useLocale();

  if (loading && !data) {
    return (
      <div className="pm-panel flex min-h-72 flex-col items-center justify-center gap-3">
        <RefreshCw
          size={22}
          className="animate-spin text-emerald-400"
        />
        <p className="text-sm text-slate-400">{t("loading")}</p>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="pm-panel flex min-h-64 flex-col items-center justify-center gap-3 p-6 text-center">
        <CircleHelp size={28} className="text-slate-500" />
        <p className="text-sm text-slate-300">
          {error ?? t("dataUnavailable")}
        </p>
      </div>
    );
  }

  const { assets, alarms, readings, source, lastUpdated } = data;

  const statusCounts: Record<EquipmentStatus, number> = {
    healthy: 0,
    warning: 0,
    critical: 0,
    offline: 0,
    standby: 0,
    unknown: 0
  };

  for (const asset of assets) {
    const status = getEquipmentStatus(asset.status);
    statusCounts[status] += 1;
  }

  const activeAlarms = alarms.filter(
    (alarm) => alarm.state === "active"
  );

  const activeP1Alarms = activeAlarms.filter(
    (alarm) => alarm.priority === "P1"
  );

  const acknowledgedAlarms = alarms.filter(
    (alarm) => alarm.state === "acknowledged"
  );

  const distribution: {
    status: EquipmentStatus;
    label: string;
    count: number;
  }[] = [
    {
      status: "healthy",
      label: t("healthy"),
      count: statusCounts.healthy
    },
    {
      status: "warning",
      label: t("warning"),
      count: statusCounts.warning
    },
    {
      status: "critical",
      label: t("critical"),
      count: statusCounts.critical
    },
    {
      status: "offline",
      label: t("offline"),
      count: statusCounts.offline
    },
    {
      status: "standby",
      label: t("standby"),
      count: statusCounts.standby
    },
    {
      status: "unknown",
      label: t("unknown"),
      count: statusCounts.unknown
    }
  ];

  // Sort telemetry chronologically before rendering the trend.
  const sortedReadings = [...readings].sort(
    (a, b) => a.timestamp_ms - b.timestamp_ms
  );

  const chartData = sortedReadings.map((reading) => ({
    time: formatTime(reading.timestamp_ms, locale),
    value: reading.value
  }));

  // The latest reading is now guaranteed to be the newest timestamp.
  const latestReading =
    sortedReadings[sortedReadings.length - 1];

  const assetNames = new Map(
    assets.map((asset) => [
      asset.id,
      locale === "ar" && asset.name_ar
        ? asset.name_ar
        : asset.name_en
    ])
  );

  // Prioritize active and high-severity alarms for operators.
  const alarmStatePriority = {
    active: 0,
    acknowledged: 1,
    cleared: 2
  } as const;

  const alarmSeverityPriority = {
    P1: 0,
    P2: 1,
    P3: 2,
    P4: 3
  } as const;

  const recentAlarms = [...alarms]
    .sort(
      (a, b) =>
        alarmStatePriority[a.state] - alarmStatePriority[b.state] ||
        alarmSeverityPriority[a.priority] - alarmSeverityPriority[b.priority] ||
        b.created_at_ms - a.created_at_ms
    )
    .slice(0, 5);

  // Prioritize equipment that requires operator attention.
  const statusPriority: Record<EquipmentStatus, number> = {
    critical: 0,
    warning: 1,
    offline: 2,
    healthy: 3,
    standby: 4,
    unknown: 5
  };

  const assetsNeedingAttention = assets
    .filter((asset) => {
      const status = getEquipmentStatus(asset.status);
      return status === "critical" ||
        status === "warning" ||
        status === "offline" ||
        status === "unknown";
    })
    .sort(
      (a, b) =>
        statusPriority[getEquipmentStatus(a.status)] -
          statusPriority[getEquipmentStatus(b.status)] ||
        (b.criticality ?? 0) - (a.criticality ?? 0) ||
        a.id.localeCompare(b.id)
    )
    .slice(0, 5);

  const totalAssets = assets.length;

  const healthPercentage = totalAssets
    ? Math.round((statusCounts.healthy / totalAssets) * 100)
    : 0;

  return (
    <div className="space-y-5 sm:space-y-6">
      {source === "demo" && (
        <div className="flex items-start gap-3 rounded-lg border border-amber-500/25 bg-amber-500/[0.07] px-4 py-3">
          <CircleHelp
            size={17}
            className="mt-0.5 shrink-0 text-amber-400"
          />
          <div className="min-w-0">
            <p className="text-xs font-semibold text-amber-300">
              {t("demoMode")}
            </p>
            <p className="mt-1 text-xs leading-5 text-amber-200/70">
              {t("demoWarning")}
            </p>
          </div>
        </div>
      )}

      {error && source === "api" && (
        <div className="rounded-lg border border-red-500/25 bg-red-500/[0.06] px-4 py-3 text-xs text-red-300">
          {error}
        </div>
      )}

      {/* Page heading and data connection */}
      <section className="flex flex-wrap items-end justify-between gap-4">
        <div className="min-w-0">
          <p className="text-xs text-slate-500">
            {formatDate(Date.now(), locale)}
          </p>

          <h1 className="mt-2 text-2xl font-semibold tracking-tight text-white sm:text-[28px]">
            {t("operationsOverview")}
          </h1>

          <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-400">
            {t("overviewDescription")}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div className="flex items-center gap-2 rounded-lg border border-industrial-border bg-industrial-panel px-3 py-2">
            {source === "api" ? (
              <Wifi size={14} className="text-emerald-400" />
            ) : (
              <CircleHelp size={14} className="text-amber-400" />
            )}

            <span
              className={`text-xs ${
                source === "api"
                  ? "text-emerald-300"
                  : "text-amber-300"
              }`}
            >
              {source === "api"
                ? t("backendConnected")
                : t("backendUnavailable")}
            </span>
          </div>

          <div className="text-end">
            <p className="text-[10px] text-slate-500">
              {t("lastUpdated")}
            </p>
            <p className="pm-number mt-1 text-xs text-slate-300">
              {formatLastUpdated(lastUpdated, locale)}
            </p>
          </div>
        </div>
      </section>

      {/* KPI row */}
      <section
        aria-label="Plant key performance indicators"
        className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4"
      >
        <KpiCard
          label={t("totalAssets")}
          value={totalAssets}
          context={t("registeredEquipment")}
          icon={Cpu}
          tone="info"
        />

        <KpiCard
          label={t("healthyAssets")}
          value={statusCounts.healthy}
          context={`${healthPercentage}% · ${t("normalOperation")}`}
          icon={ShieldCheck}
          tone="healthy"
        />

        <KpiCard
          label={t("warningAssets")}
          value={statusCounts.warning}
          context={t("needAttention")}
          icon={AlertTriangle}
          tone="warning"
        />

        <KpiCard
          label={t("activeAlarms")}
          value={activeAlarms.length}
          context={`${activeP1Alarms.length} P1 · ${acknowledgedAlarms.length} ${t("acknowledged")}`}
          icon={Bell}
          tone="critical"
        />
      </section>

      {/* Operational equipment summary and recent alarms */}
      <section className="grid min-w-0 grid-cols-1 items-start gap-5 xl:grid-cols-[minmax(0,1.15fr)_minmax(340px,0.85fr)]">
        <Panel
          title={t("equipmentFleet")}
          subtitle={t("equipmentStatusSummary")}
          action={
            <Link
              to="/assets"
              className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-xs font-medium text-emerald-400 transition-colors hover:bg-emerald-500/10 hover:text-emerald-300 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-400"
            >
              {t("viewAllEquipment")}
              <span aria-hidden="true">{locale === "ar" ? "←" : "→"}</span>
            </Link>
          }
        >
          {totalAssets > 0 ? (
            <div className="space-y-5">
              <div>
                <div
                  className="flex h-3 w-full overflow-hidden rounded-full bg-slate-800"
                  role="img"
                  aria-label={distribution
                    .map((item) => `${item.label}: ${item.count}`)
                    .join(", ")}
                >
                  {distribution.map((item) =>
                    item.count > 0 ? (
                      <div
                        key={item.status}
                        className="transition-all duration-300"
                        style={{
                          width: `${(item.count / totalAssets) * 100}%`,
                          backgroundColor: statusColors[item.status]
                        }}
                        title={`${item.label}: ${item.count}`}
                      />
                    ) : null
                  )}
                </div>

                <div className="mt-4 grid grid-cols-2 gap-x-4 gap-y-4 sm:grid-cols-3">
                  {distribution.map((item) => (
                    <div
                      key={item.status}
                      className="flex min-w-0 items-center gap-2"
                    >
                      <span
                        className="h-2.5 w-2.5 shrink-0 rounded-sm"
                        style={{
                          backgroundColor: statusColors[item.status]
                        }}
                      />
                      <div className="min-w-0">
                        <p className="metric-value text-base font-semibold text-white">
                          {item.count}
                        </p>
                        <p className="truncate text-[11px] text-slate-500">
                          {item.label}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="border-t border-industrial-border pt-4">
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h3 className="text-sm font-semibold text-slate-100">
                      {t("equipmentRequiringAttention")}
                    </h3>
                    <p className="mt-1 text-[11px] text-slate-500">
                      {t("attentionListHint")}
                    </p>
                  </div>
                  <span className="metric-value rounded-md border border-amber-500/20 bg-amber-500/10 px-2 py-1 text-xs text-amber-300">
                    {assetsNeedingAttention.length} / {totalAssets}
                  </span>
                </div>

                {assetsNeedingAttention.length > 0 ? (
                  <div className="divide-y divide-industrial-border">
                    {assetsNeedingAttention.map((asset) => {
                      const status = getEquipmentStatus(asset.status);
                      const statusText = t(status);

                      return (
                        <div
                          key={asset.id}
                          className="flex min-w-0 items-center justify-between gap-3 py-3 first:pt-1 last:pb-1"
                        >
                          <div className="min-w-0">
                            <p className="break-words text-sm font-medium text-slate-200">
                              {locale === "ar" && asset.name_ar
                                ? asset.name_ar
                                : asset.name_en}
                            </p>
                            <p className="pm-id mt-1 text-[10px] text-slate-500">
                              {asset.id}
                              <span className="mx-1.5">·</span>
                              {asset.area_id}
                            </p>
                          </div>

                          <span
                            className={`shrink-0 rounded-md border px-2 py-1 text-[10px] font-semibold ${
                              status === "critical"
                                ? "border-red-500/30 bg-red-500/10 text-red-300"
                                : status === "warning"
                                  ? "border-amber-500/30 bg-amber-500/10 text-amber-300"
                                  : status === "offline"
                                    ? "border-slate-500/30 bg-slate-500/10 text-slate-300"
                                    : "border-slate-500/30 bg-slate-500/10 text-slate-400"
                            }`}
                          >
                            {statusText}
                          </span>
                        </div>
                      );
                    })}
                  </div>
                ) : (
                  <div className="rounded-lg border border-dashed border-industrial-border px-4 py-7 text-center">
                    <ShieldCheck
                      size={25}
                      className="mx-auto text-emerald-400"
                    />
                    <p className="mt-2 text-sm font-medium text-slate-300">
                      {t("noEquipmentNeedsAttention")}
                    </p>
                  </div>
                )}

                {assets.length > assetsNeedingAttention.length && (
                  <div className="mt-3 border-t border-industrial-border pt-3">
                    <Link
                      to="/assets"
                      className="text-xs font-medium text-emerald-400 transition-colors hover:text-emerald-300"
                    >
                      {t("viewAllEquipment")}
                      <span className="ms-1" aria-hidden="true">
                        {locale === "ar" ? "←" : "→"}
                      </span>
                    </Link>
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div className="flex min-h-44 flex-col items-center justify-center text-center">
              <Gauge size={27} className="text-slate-600" />
              <p className="mt-3 text-sm text-slate-400">
                {t("noEquipment")}
              </p>
              <p className="mt-1 text-xs text-slate-600">
                {t("noEquipmentHint")}
              </p>
            </div>
          )}
        </Panel>

        <Panel
          title={t("recentAlarms")}
          subtitle={t("latestAlarmRecords")}
          action={
            <Link
              to="/alarms"
              className="text-xs font-medium text-emerald-400 transition-colors hover:text-emerald-300"
            >
              {t("viewAllAlarms")}
            </Link>
          }
        >
          {recentAlarms.length > 0 ? (
            <div>
              {recentAlarms.map((alarm) => (
                <AlarmSummaryRow
                  key={alarm.alarm_id}
                  alarm={alarm}
                  assetName={
                    assetNames.get(alarm.machine_id) ?? alarm.machine_id
                  }
                />
              ))}
            </div>
          ) : (
            <div className="flex h-48 flex-col items-center justify-center text-center">
              <Bell size={26} className="text-slate-600" />
              <p className="mt-3 text-sm text-slate-400">
                {t("noAlarms")}
              </p>
              <p className="mt-1 text-xs text-slate-600">
                {t("newAlarmsHint")}
              </p>
            </div>
          )}
        </Panel>
      </section>

      {/* Telemetry and recent alarms */}
      <section className="grid min-w-0 grid-cols-1 gap-5">
        <Panel
          title={t("sensorTelemetry")}
          subtitle={
            latestReading
              ? `${latestReading.machine_id} · ${
                  data.selectedSensor ?? latestReading.sensor
                }`
              : t("recentReadings")
          }
          action={
            latestReading ? (
              <div className="text-end">
                <p className="metric-value text-sm font-semibold text-emerald-400">
                  {latestReading.value.toFixed(2)}
                </p>
                <p className="text-[10px] text-slate-500">
                  {latestReading.unit}
                </p>
              </div>
            ) : undefined
          }
        >
          {chartData.length > 0 ? (
            <>
              <div className="pm-chart h-[250px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart
                    data={chartData}
                    margin={{
                      top: 8,
                      right: 8,
                      left: -18,
                      bottom: 0
                    }}
                  >
                    <defs>
                      <linearGradient
                        id="predictMaintTelemetryFill"
                        x1="0"
                        y1="0"
                        x2="0"
                        y2="1"
                      >
                        <stop
                          offset="0%"
                          stopColor="#16A37A"
                          stopOpacity={0.28}
                        />
                        <stop
                          offset="95%"
                          stopColor="#16A37A"
                          stopOpacity={0}
                        />
                      </linearGradient>
                    </defs>

                    <CartesianGrid
                      stroke="#26364A"
                      strokeDasharray="3 5"
                      vertical={false}
                    />

                    <XAxis
                      dataKey="time"
                      tick={{
                        fill: "#718096",
                        fontSize: 10
                      }}
                      axisLine={false}
                      tickLine={false}
                      minTickGap={28}
                    />

                    <YAxis
                      tick={{
                        fill: "#718096",
                        fontSize: 10
                      }}
                      axisLine={false}
                      tickLine={false}
                      width={42}
                    />

                    <Tooltip
                      contentStyle={{
                        background: "#172438",
                        border: "1px solid #26364A",
                        borderRadius: 8,
                        fontSize: 12
                      }}
                      labelStyle={{ color: "#CBD5E1" }}
                      formatter={(value) => [
                        `${Number(value).toFixed(2)} ${latestReading?.unit ?? ""}`,
                        t("sensorTelemetry")
                      ]}
                    />

                    <Area
                      type="monotone"
                      dataKey="value"
                      stroke="#16A37A"
                      strokeWidth={2}
                      fill="url(#predictMaintTelemetryFill)"
                      activeDot={{
                        r: 4,
                        stroke: "#16A37A",
                        strokeWidth: 2
                      }}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>

              <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-industrial-border pt-3 text-[10px] text-slate-500">
                <span>
                  {source === "demo"
                    ? t("demoMode")
                    : t("recentReadings")}
                </span>
                <span className="metric-value">
                  {readings.length} {t("samples")}
                </span>
              </div>
            </>
          ) : (
            <div className="flex h-[250px] flex-col items-center justify-center text-center">
              <Activity size={27} className="text-slate-600" />
              <p className="mt-3 text-sm text-slate-400">
                {t("noReadings")}
              </p>
              <p className="mt-2 max-w-xs text-xs leading-5 text-slate-600">
                {t("noReadingsHint")}
              </p>
            </div>
          )}
        </Panel>


      </section>

      {/* Data refresh information */}
      <footer className="flex flex-wrap items-center justify-between gap-3 border-t border-industrial-border py-4 text-[10px] text-slate-500">
        <span>
          PredictMaint · {t("version")}
        </span>

        <span className="flex items-center gap-2">
          <Clock3 size={12} />
          {t("refreshingEvery")}: 15s
        </span>
      </footer>
    </div>
  );
}
