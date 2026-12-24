export type BadgeStatus = "verified" | "warning" | "not_found" | "error";

interface Props {
  status: BadgeStatus;
  label?: string;
}

const DEFAULT_LABELS: Record<BadgeStatus, string> = {
  verified: "Verified",
  warning: "Low Confidence",
  not_found: "not found",
  error: "Error",
};

export function StatusBadge({ status, label }: Props) {
  return (
    <span className={`status-badge status-${status}`} data-status={status}>
      <span className="status-dot" aria-hidden="true" />
      <span>{label ?? DEFAULT_LABELS[status]}</span>
    </span>
  );
}
