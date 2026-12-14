export type EquipmentStatus =
  | "healthy"
  | "warning"
  | "critical"
  | "offline"
  | "standby"
  | "unknown";

export type AlarmLifecycle =
  | "active"
  | "acknowledged"
  | "cleared";

export type StatusTone =
  | EquipmentStatus
  | "info"
  | "neutral";

export function getEquipmentStatus(rawStatus: string): EquipmentStatus {
  const value = rawStatus.trim().toLowerCase();

  if (
    ["healthy", "normal", "running", "operational"].includes(value)
  ) {
    return "healthy";
  }

  if (["warning", "degraded"].includes(value)) {
    return "warning";
  }

  if (["critical", "fault", "failed"].includes(value)) {
    return "critical";
  }

  if (["offline", "disconnected"].includes(value)) {
    return "offline";
  }

  if (["standby", "idle"].includes(value)) {
    return "standby";
  }

  return "unknown";
}

export function getStatusTone(status: EquipmentStatus): StatusTone {
  return status;
}
