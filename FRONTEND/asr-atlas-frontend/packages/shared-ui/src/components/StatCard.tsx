import type { ReactNode } from "react";
import { Card } from "./Card";

export function StatCard({
  label,
  value,
  detail,
  icon,
  tone = "blue",
}: {
  label: string;
  value: string;
  detail?: string;
  icon?: ReactNode;
  tone?: "blue" | "green" | "amber" | "red";
}) {
  return (
    <Card className="ds-stat-card">
      <div className={`ds-stat-card__icon ds-stat-card__icon--${tone}`}>{icon}</div>
      <div>
        <p className="ds-stat-card__label">{label}</p>
        <strong className="ds-stat-card__value">{value}</strong>
        {detail ? <p className="ds-stat-card__detail">{detail}</p> : null}
      </div>
    </Card>
  );
}
