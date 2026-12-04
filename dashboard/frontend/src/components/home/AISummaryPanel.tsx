import type { AISummary } from "../../interfaces/snapshot";

export function AISummaryPanel({ ai }: { ai?: AISummary }) {
  const mode = ai?.mode ?? "static";
  const modeLabel =
    mode === "llm"
      ? "IA completada"
      : mode === "llm-degraded"
        ? "IA degradada"
        : mode === "error"
          ? "IA con error"
          : "IA apagada";
  const files = ai?.files_sent ?? [];
  const warnings = ai?.warnings ?? [];
  const calls = ai?.usage?.calls ?? 0;
  return (
    <section
      className={`panel ai-summary ${mode}`}
      aria-label="Estado de la interpretación IA"
    >
      <div className="ai-summary-main">
        <div>
          <p className="eyebrow">INTERPRETACIÓN EXPLICATIVA</p>
          <h2>{modeLabel}</h2>
          <p>
            {mode === "llm"
              ? `La IA revisó evidencia acotada y agregó ${ai?.proposals ?? 0} propuesta(s) para revisión humana.`
              : "El diagnóstico determinista sigue activo. La IA no se ejecuta ni envía código mientras esté apagada en el backend."}
          </p>
        </div>
        <span className="ai-mode">{mode}</span>
      </div>
      <div className="ai-summary-grid">
        <div>
          <span>Proveedor</span>
          <strong>{ai?.provider ?? "ninguno"}</strong>
        </div>
        <div>
          <span>Llamadas</span>
          <strong>{calls}</strong>
        </div>
        <div>
          <span>Archivos enviados</span>
          <strong>{files.length}</strong>
        </div>
        <div>
          <span>Propuestas IA</span>
          <strong>{ai?.proposals ?? 0}</strong>
        </div>
      </div>
      {files.length > 0 && (
        <div className="ai-files">
          <span>Archivos incluidos en el dossier</span>
          <p>
            {files.slice(0, 8).join(" · ")}
            {files.length > 8 ? ` · +${files.length - 8} más` : ""}
          </p>
        </div>
      )}
      {warnings.length > 0 && (
        <ul className="ai-warnings">
          {warnings.slice(0, 3).map((warning) => (
            <li key={warning}>{warning}</li>
          ))}
        </ul>
      )}
    </section>
  );
}
