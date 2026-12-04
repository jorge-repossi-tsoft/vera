import { nav } from "../../constants/navigation";
import type { AnalysisJob, ProjectFile } from "../../interfaces/analysis";
import { AnalyzeProjectDialog } from "../analysis/AnalyzeProjectDialog";
import { RemoteView } from "../remote/RemoteView";

export function RemoteOnlyShell({
  showAnalyze,
  status,
  job,
  onAnalyze,
  onClose,
  onSubmitPath,
  onSubmitFiles,
  onSubmitRemote,
}: {
  showAnalyze: boolean;
  status: string | null;
  job: AnalysisJob | null;
  onAnalyze: () => void;
  onClose: () => void;
  onSubmitPath: (path: string, name: string) => void;
  onSubmitFiles: (files: ProjectFile[], name: string) => void;
  onSubmitRemote: (
    provider: string,
    project: string,
    base: string,
    head: string,
    name: string,
  ) => void;
}) {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">V</span>
          <div>
            <strong>VERA</strong>
            <small>control de evidencia</small>
          </div>
        </div>
        <div className="run-card">
          <span className="live-dot" /> <span>RUN REMOTO</span>
          <strong>lectura Git</strong>
          <small>solo lectura · sin cambios</small>
        </div>
        <nav aria-label="Secciones del dashboard">
          <p className="nav-label">INVESTIGAR</p>
          {nav.map((item) => (
            <button
              key={item.key}
              className={"nav-item " + (item.key === "remote" ? "active" : "")}
              disabled={item.key !== "remote"}
            >
              <span className="nav-icon">{item.icon}</span>
              {item.label}
            </button>
          ))}
        </nav>
        <div className="sidebar-footer">
          <span className="status-square" /> Remoto · solo lectura
          <br />
          <small>sin push ni merge</small>
        </div>
      </aside>
      <main className="main-content">
        <header className="topbar">
          <div className="breadcrumbs">
            <span>VERA</span>
            <b>/</b>
            <strong>Repositorios remotos</strong>
          </div>
          <div className="top-actions">
            <button className="primary-button" onClick={onAnalyze}>
              ＋ Analizar otro proyecto
            </button>
            <button
              className="ghost-button"
              onClick={() => window.location.reload()}
            >
              ↻ Actualizar
            </button>
          </div>
        </header>
        <div className="content-wrap">
          <RemoteView />
        </div>
        {showAnalyze && (
          <AnalyzeProjectDialog
            status={status}
            job={job}
            onClose={onClose}
            onSubmitPath={onSubmitPath}
            onSubmitFiles={onSubmitFiles}
            onSubmitRemote={onSubmitRemote}
          />
        )}
      </main>
    </div>
  );
}
