import type { EquipmentStatus } from "../../design-system/status";
import { useLocale } from "../../providers/LocaleProvider";

interface StatusBadgeProps {
  status: EquipmentStatus;
}

const styles: Record<EquipmentStatus, string> = {
  healthy: "pm-status-healthy",
  warning: "pm-status-warning",
  critical: "pm-status-critical",
  offline: "pm-status-offline",
  standby: "pm-status-standby",
  unknown: "pm-status-unknown"
};

export default function StatusBadge({ status }: StatusBadgeProps) {
  const { t } = useLocale();

  return (
    <span className={`pm-status ${styles[status]}`}>
      <span
        aria-hidden="true"
        className="h-1.5 w-1.5 shrink-0 rounded-full bg-current"
      />
      {t(status)}
    </span>
  );
}
