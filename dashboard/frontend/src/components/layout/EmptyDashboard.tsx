import {
  AnalyzeProjectDialog,
  type AnalyzeProjectDialogProps,
} from "../analysis/AnalyzeProjectDialog";

/** Pantalla inicial cuando todavía no hay ningún análisis guardado. */
export function EmptyDashboard({
  showAnalyze,
  onAnalyze,
  ...dialog
}: AnalyzeProjectDialogProps & {
  showAnalyze: boolean;
  onAnalyze: () => void;
}) {
  return (
    <div className="boot-screen">
      <span className="boot-mark">V</span>
      <p className="eyebrow">DASHBOARD LIMPIO</p>
      <h1>Listo para analizar un proyecto</h1>
      <p>
        No hay ningún análisis almacenado todavía. Elegí una carpeta o indicá
        una ruta para comenzar.
      </p>
      <button className="primary-button" onClick={onAnalyze}>
        ＋ Analizar proyecto
      </button>
      {showAnalyze && <AnalyzeProjectDialog {...dialog} />}
    </div>
  );
}
