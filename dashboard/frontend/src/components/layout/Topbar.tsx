import { formatDate } from "../../utils/format";
import { ExportMenu } from "../history/ExportMenu";

export function Topbar({
  title,
  generatedAt,
  runId,
  onClear,
  onAnalyze,
}: {
  title: string;
  generatedAt: string;
  runId: string;
  onClear: () => void;
  onAnalyze: () => void;
}) {
  return (
    <header className="topbar">
      <div className="breadcrumbs">
        <span>VERA</span>
        <b>/</b>
        <strong>{title}</strong>
      </div>
      <div className="top-actions">
        <span className="freshness">
          <i /> datos actualizados {formatDate(generatedAt)}
        </span>
        <ExportMenu runId={runId} />
        <button className="danger-button" onClick={onClear}>
          Borrar análisis
        </button>
        <button className="primary-button" onClick={onAnalyze}>
          ＋ Analizar proyecto
        </button>
        <button
          className="ghost-button"
          onClick={() => window.location.reload()}
        >
          ↻ Actualizar
        </button>
      </div>
    </header>
  );
}
