import {
  AlertCircle,
  CheckCircle2,
  Clock3,
  Info
} from "lucide-react";

import { useLocale } from "../../providers/LocaleProvider";
import type { Alarm, AlarmPriority, AlarmState } from "../../types/telemetry";

interface AlarmSummaryRowProps {
  alarm: Alarm;
  assetName: string;
}

const priorityStyles: Record<AlarmPriority, string> = {
  P1: "border-red-500/40 bg-red-500/15 text-red-300",
  P2: "border-orange-500/30 bg-orange-500/10 text-orange-300",
  P3: "border-amber-500/30 bg-amber-500/10 text-amber-300",
  P4: "border-slate-500/30 bg-slate-500/10 text-slate-400"
};

const stateStyles: Record<AlarmState, string> = {
  active: "border-red-500/25 bg-red-500/10 text-red-400",
  acknowledged: "border-amber-500/25 bg-amber-500/10 text-amber-400",
  cleared: "border-emerald-500/25 bg-emerald-500/10 text-emerald-400"
};

const stateIcons = {
  active: AlertCircle,
  acknowledged: Clock3,
  cleared: CheckCircle2
};

export default function AlarmSummaryRow({
  alarm,
  assetName
}: AlarmSummaryRowProps) {
  const { t, locale } = useLocale();

  const StateIcon = stateIcons[alarm.state] ?? Info;

  const timestamp =
    alarm.updated_at_ms || alarm.created_at_ms;

  const formattedTime = new Intl.DateTimeFormat(
    locale === "ar" ? "ar-YE" : "en-US",
    {
      day: "2-digit",
      month: "short",
      hour: "2-digit",
      minute: "2-digit"
    }
  ).format(timestamp);

  return (
    <div
      className={`flex min-w-0 items-start gap-3 rounded-lg border-b border-industrial-border px-3 py-4 last:border-b-0 ${
        alarm.state === "active" && alarm.priority === "P1"
          ? "bg-red-500/[0.045]"
          : ""
      }`}
    >
      <div className="mt-1 shrink-0">
        <StateIcon
          size={17}
          className={stateStyles[alarm.state]}
          aria-hidden="true"
        />
      </div>

      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <span className="truncate text-sm font-medium text-slate-200">
            {assetName}
          </span>

          <span
            className={`rounded-md border px-2 py-0.5 text-[10px] font-semibold ${priorityStyles[alarm.priority]}`}
          >
            {alarm.priority}
          </span>
        </div>

        <p className="mt-1 truncate text-xs text-slate-400">
          {alarm.sensor}
          <span className="mx-2 text-slate-600">·</span>
          {alarm.rule_id}
        </p>

        <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-[10px]">
          <span
            className={`inline-flex items-center rounded-full border px-2 py-0.5 font-medium ${stateStyles[alarm.state]}`}
          >
            {t(alarm.state)}
          </span>

          <span className="text-slate-500">
            {formattedTime}
          </span>
        </div>
      </div>
    </div>
  );
}
