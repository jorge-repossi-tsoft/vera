import type { SectionKey } from "../../interfaces/navigation";
import type { Metric } from "../../interfaces/snapshot";

export function MetricCard({
  label,
  metric,
  tone,
  link,
  onSelect,
}: {
  label: string;
  metric?: Metric;
  tone: string;
  link: SectionKey;
  onSelect: (key: SectionKey) => void;
}) {
  return (
    <button className={`metric-card ${tone}`} onClick={() => onSelect(link)}>
      <span className="metric-label">{label}</span>
      <strong>
        {metric?.value ?? "—"}
        <small>{metric?.unit}</small>
      </strong>
      <span className="metric-source">
        {metric?.source ?? "sin datos"} <b>↗</b>
      </span>
    </button>
  );
}
