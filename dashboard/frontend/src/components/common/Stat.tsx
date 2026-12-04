export function Stat({ label, value }: { label: string; value: unknown }) {
  return (
    <div className="stat-item">
      <span>{label}</span>
      <strong>{value == null ? "—" : String(value)}</strong>
    </div>
  );
}
