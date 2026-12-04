import { nav } from "../../constants/navigation";
import type { SectionKey } from "../../interfaces/navigation";
import type { Snapshot } from "../../interfaces/snapshot";

export function Sidebar({
  run,
  section,
  bugCount,
  onSelect,
}: {
  run: Snapshot["run"];
  section: SectionKey;
  bugCount: number;
  onSelect: (key: SectionKey) => void;
}) {
  return (
    <aside className="sidebar">
      <div className="brand">
        <span className="brand-mark">V</span>
        <div>
          <strong>VERA</strong>
          <small>control de evidencia</small>
        </div>
      </div>
      <div className="run-card">
        <span className="live-dot" /> <span>RUN ACTUAL</span>
        <strong>{run.run_id.replace("analysis-", "")}</strong>
        <small>completada · {run.duration_ms} ms</small>
      </div>
      <nav aria-label="Secciones del dashboard">
        <p className="nav-label">INVESTIGAR</p>
        {nav.map((item) => (
          <button
            key={item.key}
            className={`nav-item ${section === item.key ? "active" : ""}`}
            onClick={() => onSelect(item.key)}
            aria-current={section === item.key ? "page" : undefined}
          >
            <span className="nav-icon">{item.icon}</span>
            {item.label}
            {item.key === "bugs" && <em>{bugCount}</em>}
          </button>
        ))}
      </nav>
      <div className="sidebar-footer">
        <span className="status-square" /> Local · solo lectura
        <br />
        <small>sin conexión externa</small>
      </div>
    </aside>
  );
}
