import { useMemo, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  CircleCheck,
  Clock3,
  RefreshCw,
  ShieldCheck,
  XCircle
} from "lucide-react";
import { useDashboard } from "../hooks/useDashboard";
import {
  acknowledgeAlarm,
  clearAlarm
} from "../services/api/client";
import type {
  Alarm,
  AlarmPriority,
  AlarmState
} from "../types/telemetry";

type StateFilter = "all" | AlarmState;
type PriorityFilter = "all" | AlarmPriority;

function formatDate(timestamp: number): string {
  return new Date(timestamp).toLocaleString();
}

function priorityStyle(priority: AlarmPriority): string {
  const styles: Record<AlarmPriority, string> = {
    P1: "border-red-500/30 bg-red-500/10 text-red-300",
    P2: "border-orange-500/30 bg-orange-500/10 text-orange-300",
    P3: "border-amber-500/30 bg-amber-500/10 text-amber-300",
    P4: "border-slate-500/30 bg-slate-500/10 text-slate-300"
  };

  return styles[priority];
}

function stateStyle(state: AlarmState): string {
  const styles: Record<AlarmState, string> = {
    active: "border-red-500/30 bg-red-500/10 text-red-300",
    acknowledged: "border-blue-500/30 bg-blue-500/10 text-blue-300",
    cleared: "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
  };

  return styles[state];
}

function AlarmCard({
  alarm,
  assetName,
  busy,
  onAcknowledge,
  onClear
}: {
  alarm: Alarm;
  assetName: string;
  busy: boolean;
  onAcknowledge: (alarm: Alarm) => void;
  onClear: (alarm: Alarm) => void;
}) {
  return (
    <article className="panel p-5">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex min-w-0 items-start gap-3">
          <div className="rounded-lg border border-red-500/20 bg-red-500/10 p-2">
            <AlertTriangle className="h-5 w-5 text-red-400" />
          </div>

          <div className="min-w-0">
            <h3 className="break-all font-semibold text-white">
              {alarm.rule_id}
            </h3>
            <p className="mt-1 text-sm text-slate-400">
              {assetName} · Sensor: {alarm.sensor}
            </p>
            <p className="mt-1 break-all text-xs text-slate-500">
              Alarm ID: {alarm.alarm_id}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          <span
            className={`rounded-full border px-3 py-1 text-xs font-semibold ${priorityStyle(
              alarm.priority
            )}`}
          >
            {alarm.priority}
          </span>
          <span
            className={`rounded-full border px-3 py-1 text-xs font-medium capitalize ${stateStyle(
              alarm.state
            )}`}
          >
            {alarm.state}
          </span>
        </div>
      </div>

      <div className="mt-5 grid gap-3 border-t border-industrial-border pt-4 sm:grid-cols-2">
        <div>
          <p className="text-xs text-slate-500">Created</p>
          <p className="mt-1 flex items-center gap-2 text-sm text-slate-300">
            <Clock3 className="h-4 w-4 text-slate-500" />
            {formatDate(alarm.created_at_ms)}
          </p>
        </div>

        <div>
          <p className="text-xs text-slate-500">Last updated</p>
          <p className="mt-1 text-sm text-slate-300">
            {formatDate(alarm.updated_at_ms)}
          </p>
        </div>
      </div>

      {alarm.acknowledged_by && (
        <p className="mt-3 text-xs text-slate-400">
          Acknowledged by: {alarm.acknowledged_by}
        </p>
      )}

      <div className="mt-4 flex flex-wrap gap-2">
        {alarm.state === "active" && (
          <button
            type="button"
            disabled={busy}
            onClick={() => onAcknowledge(alarm)}
            className="inline-flex items-center gap-2 rounded-lg border border-blue-500/30 bg-blue-500/10 px-3 py-2 text-sm text-blue-300 transition hover:bg-blue-500/20 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <ShieldCheck className="h-4 w-4" />
            Acknowledge
          </button>
        )}

        {alarm.state !== "cleared" && (
          <button
            type="button"
            disabled={busy}
            onClick={() => onClear(alarm)}
            className="inline-flex items-center gap-2 rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-3 py-2 text-sm text-emerald-300 transition hover:bg-emerald-500/20 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <CheckCircle2 className="h-4 w-4" />
            Clear alarm
          </button>
        )}

        {busy && (
          <span className="inline-flex items-center gap-2 px-2 text-xs text-slate-400">
            <RefreshCw className="h-3.5 w-3.5 animate-spin" />
            Processing...
          </span>
        )}
      </div>
    </article>
  );
}

export default function AlarmsPage() {
  const { data, loading, error, refresh } = useDashboard();

  const [stateFilter, setStateFilter] = useState<StateFilter>("all");
  const [priorityFilter, setPriorityFilter] =
    useState<PriorityFilter>("all");
  const [busyAlarmId, setBusyAlarmId] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const alarms = data?.alarms ?? [];
  const assets = data?.assets ?? [];

  const filteredAlarms = useMemo(() => {
    return alarms.filter((alarm) => {
      const matchesState =
        stateFilter === "all" || alarm.state === stateFilter;
      const matchesPriority =
        priorityFilter === "all" || alarm.priority === priorityFilter;

      return matchesState && matchesPriority;
    });
  }, [alarms, stateFilter, priorityFilter]);

  const counts = {
    total: alarms.length,
    active: alarms.filter((alarm) => alarm.state === "active").length,
    acknowledged: alarms.filter(
      (alarm) => alarm.state === "acknowledged"
    ).length,
    cleared: alarms.filter((alarm) => alarm.state === "cleared").length
  };

  async function handleAcknowledge(alarm: Alarm) {
    setBusyAlarmId(alarm.alarm_id);
    setActionError(null);

    try {
      await acknowledgeAlarm(alarm.alarm_id, "Plant Operator");
      await refresh();
    } catch (err) {
      setActionError(
        err instanceof Error ? err.message : "Failed to acknowledge alarm."
      );
    } finally {
      setBusyAlarmId(null);
    }
  }

  async function handleClear(alarm: Alarm) {
    const confirmed = window.confirm(
      `Are you sure you want to clear alarm ${alarm.alarm_id}?`
    );

    if (!confirmed) return;

    setBusyAlarmId(alarm.alarm_id);
    setActionError(null);

    try {
      await clearAlarm(alarm.alarm_id);
      await refresh();
    } catch (err) {
      setActionError(
        err instanceof Error ? err.message : "Failed to clear alarm."
      );
    } finally {
      setBusyAlarmId(null);
    }
  }

  if (loading && !data) {
    return (
      <div className="panel flex min-h-64 items-center justify-center gap-3 text-slate-400">
        <RefreshCw className="h-5 w-5 animate-spin" />
        Loading alarm records...
      </div>
    );
  }

  if (error && !data) {
    return (
      <div className="panel p-6">
        <div className="flex items-center gap-3 text-red-300">
          <XCircle className="h-5 w-5" />
          <p>Unable to load alarm data: {error}</p>
        </div>
        <button
          type="button"
          onClick={() => void refresh()}
          className="mt-4 rounded-lg border border-industrial-border px-4 py-2 text-sm text-slate-300 hover:bg-white/5"
        >
          Try again
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold text-white">Alarm Center</h1>
          <p className="mt-1 text-sm text-slate-400">
            Review, acknowledge, and clear equipment alarms.
          </p>
        </div>

        <button
          type="button"
          onClick={() => void refresh()}
          className="inline-flex items-center gap-2 rounded-lg border border-industrial-border px-4 py-2 text-sm text-slate-300 transition hover:bg-white/5"
        >
          <RefreshCw className="h-4 w-4" />
          Refresh
        </button>
      </div>

      {data?.source === "demo" && (
        <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-sm text-amber-300">
          Demo mode: displayed alarms are sample data. Actions require a
          connection to the backend.
        </div>
      )}

      {actionError && (
        <div className="rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-300">
          {actionError}
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="panel p-4">
          <p className="text-sm text-slate-400">Total alarms</p>
          <p className="mt-2 text-3xl font-semibold tabular-nums text-white">
            {counts.total}
          </p>
        </div>

        <div className="panel p-4">
          <p className="text-sm text-slate-400">Active</p>
          <p className="mt-2 text-3xl font-semibold tabular-nums text-red-400">
            {counts.active}
          </p>
        </div>

        <div className="panel p-4">
          <p className="text-sm text-slate-400">Acknowledged</p>
          <p className="mt-2 text-3xl font-semibold tabular-nums text-blue-400">
            {counts.acknowledged}
          </p>
        </div>

        <div className="panel p-4">
          <p className="text-sm text-slate-400">Cleared</p>
          <p className="mt-2 text-3xl font-semibold tabular-nums text-emerald-400">
            {counts.cleared}
          </p>
        </div>
      </div>

      <section className="panel p-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="font-semibold text-white">Alarm records</h2>
            <p className="mt-1 text-xs text-slate-500">
              Showing {filteredAlarms.length} of {alarms.length} alarms
            </p>
          </div>

          <div className="flex flex-wrap gap-3">
            <label className="flex items-center gap-2 text-sm text-slate-400">
              State
              <select
                value={stateFilter}
                onChange={(event) =>
                  setStateFilter(event.target.value as StateFilter)
                }
                className="rounded-lg border border-industrial-border bg-industrial-panel px-3 py-2 text-sm text-slate-200 outline-none"
              >
                <option value="all">All states</option>
                <option value="active">Active</option>
                <option value="acknowledged">Acknowledged</option>
                <option value="cleared">Cleared</option>
              </select>
            </label>

            <label className="flex items-center gap-2 text-sm text-slate-400">
              Priority
              <select
                value={priorityFilter}
                onChange={(event) =>
                  setPriorityFilter(event.target.value as PriorityFilter)
                }
                className="rounded-lg border border-industrial-border bg-industrial-panel px-3 py-2 text-sm text-slate-200 outline-none"
              >
                <option value="all">All priorities</option>
                <option value="P1">P1</option>
                <option value="P2">P2</option>
                <option value="P3">P3</option>
                <option value="P4">P4</option>
              </select>
            </label>
          </div>
        </div>

        <div className="mt-5 space-y-4">
          {filteredAlarms.length > 0 ? (
            filteredAlarms.map((alarm) => {
              const asset = assets.find(
                (item) => item.id === alarm.machine_id
              );

              return (
                <AlarmCard
                  key={alarm.alarm_id}
                  alarm={alarm}
                  assetName={asset?.name_en ?? alarm.machine_id}
                  busy={busyAlarmId === alarm.alarm_id}
                  onAcknowledge={handleAcknowledge}
                  onClear={handleClear}
                />
              );
            })
          ) : (
            <div className="rounded-xl border border-dashed border-industrial-border px-6 py-12 text-center">
              <CircleCheck className="mx-auto h-8 w-8 text-slate-500" />
              <p className="mt-3 font-medium text-slate-300">
                No matching alarms
              </p>
              <p className="mt-1 text-sm text-slate-500">
                Change the filters or refresh the alarm records.
              </p>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
