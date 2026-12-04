export function RiskBar({
  label,
  value,
  max,
  color,
}: {
  label: string;
  value: number;
  max: number;
  color: string;
}) {
  return (
    <div className="risk-row">
      <div>
        <span>{label}</span>
        <strong>{value}</strong>
      </div>
      <div className="risk-track">
        <span
          className={`risk-fill ${color}`}
          style={{ width: `${Math.min(100, (value / max) * 100)}%` }}
        />
      </div>
    </div>
  );
}
