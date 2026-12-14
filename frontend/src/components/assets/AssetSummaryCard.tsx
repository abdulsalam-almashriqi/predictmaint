import { Cpu } from "lucide-react";
import type { Asset } from "../../types/telemetry";
import { getEquipmentStatus } from "../../design-system/status";
import { useLocale } from "../../providers/LocaleProvider";
import StatusBadge from "../ui/StatusBadge";

export default function AssetSummaryCard({ asset }: { asset: Asset }) {
  const { t, locale } = useLocale();
  const status = getEquipmentStatus(asset.status);

  return (
    <article className="flex h-full min-h-[190px] min-w-0 flex-col rounded-xl border border-industrial-border bg-industrial-elevated/60 p-4 transition-colors hover:border-slate-600">
      <div className="flex min-w-0 items-start justify-between gap-3">
        <div className="flex min-w-0 items-start gap-3">
          <span className="shrink-0 rounded-lg bg-slate-700/50 p-2.5 text-slate-300">
            <Cpu size={19} aria-hidden="true" />
          </span>

          <div className="min-w-0">
            <h3 className="break-words text-sm font-semibold text-slate-100">
              {locale === "ar" && asset.name_ar
                ? asset.name_ar
                : asset.name_en}
            </h3>

            <p className="pm-id mt-1 text-[11px] text-slate-500">
              {asset.id}
            </p>
          </div>
        </div>

        <StatusBadge status={status} />
      </div>

      <div className="mt-4 grid grid-cols-2 gap-3 border-t border-industrial-border pt-3">
        <div className="min-w-0">
          <p className="text-[10px] text-slate-500">{t("class")}</p>
          <p className="mt-1 truncate text-xs capitalize text-slate-300">
            {asset.asset_class}
          </p>
        </div>

        <div className="min-w-0">
          <p className="text-[10px] text-slate-500">{t("area")}</p>
          <p className="pm-id mt-1 text-xs text-slate-300">
            {asset.area_id}
          </p>
        </div>

        <div className="col-span-2">
          <p className="text-[10px] text-slate-500">{t("criticality")}</p>
          <p className="metric-value mt-1 text-xs text-slate-300">
            {asset.criticality ?? t("notSpecified")}
          </p>
        </div>
      </div>
    </article>
  );
}
