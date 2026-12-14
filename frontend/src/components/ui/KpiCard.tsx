import type { LucideIcon } from "lucide-react";

type KpiTone = "neutral" | "healthy" | "warning" | "critical" | "info";

interface KpiCardProps {
  label: string;
  value: number | string;
  context: string;
  icon: LucideIcon;
  tone?: KpiTone;
}

const tones: Record<KpiTone, string> = {
  neutral: "bg-slate-500/10 text-slate-300",
  healthy: "bg-emerald-500/10 text-emerald-400",
  warning: "bg-amber-500/10 text-amber-400",
  critical: "bg-red-500/10 text-red-400",
  info: "bg-blue-500/10 text-blue-400"
};

export default function KpiCard({
  label,
  value,
  context,
  icon: Icon,
  tone = "neutral"
}: KpiCardProps) {
  return (
    <article className={`pm-kpi pm-kpi-${tone} group`}>
      <div className="flex items-start justify-between gap-3">
        <p className="min-w-0 text-xs font-medium leading-5 text-slate-400">
          {label}
        </p>

        <span
          className={`shrink-0 rounded-xl border border-white/[0.04] p-2.5 transition-transform duration-200 group-hover:scale-105 ${tones[tone]}`}
        >
          <Icon size={18} strokeWidth={1.8} aria-hidden="true" />
        </span>
      </div>

      <div className="mt-4">
        <p className="metric-value text-3xl font-semibold tracking-tight text-white">
          {value}
        </p>

        <p className="mt-2 text-[11px] leading-5 text-slate-500">
          {context}
        </p>
      </div>
    </article>
  );
}
