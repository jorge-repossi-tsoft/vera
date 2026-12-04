import { Status } from "../common/Status";
import { Tag } from "../common/Tag";
import { RefactorAdvisor } from "./RefactorAdvisor";

export function DetailDrawer({
  row,
  onClose,
  onRunCheck,
  runningCheck,
  onPrepareCheck,
  preparingCheck,
  onRunRuntime,
  runningRuntime,
  onPrepareRuntime,
  preparingRuntime,
}: {
  row: Record<string, unknown>;
  onClose: () => void;
  onRunCheck?: (row: Record<string, unknown>) => void;
  runningCheck?: string | null;
  onPrepareCheck?: (row: Record<string, unknown>) => void;
  preparingCheck?: string | null;
  onRunRuntime?: (row: Record<string, unknown>) => void;
  runningRuntime?: string | null;
  onPrepareRuntime?: (row: Record<string, unknown>) => void;
  preparingRuntime?: string | null;
}) {
  const evidence =
    row.evidence ??
    row.reason ??
    row.impact ??
    "Sin evidencia textual adicional.";
  const verification = Array.isArray(row.verification)
    ? row.verification
    : row.verification
      ? [row.verification]
      : ["Repetir la corrida después de revisar el archivo."];
  const source = row.file
    ? `${String(row.file)}${row.line ? `:${String(row.line)}` : ""}`
    : String(row.source ?? "fuente no especificada");
  async function copySource() {
    await navigator.clipboard?.writeText(source);
  }
  return (
    <div className="drawer-backdrop" role="presentation" onClick={onClose}>
      <aside
        className="detail-drawer"
        role="dialog"
        aria-modal="true"
        aria-label="Detalle del hallazgo"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="drawer-top">
          <div>
            <p className="eyebrow">DETALLE DE EVIDENCIA</p>
            <h2>{String(row.title ?? row.name ?? row.id ?? "Hallazgo")}</h2>
          </div>
          <button
            className="close-button"
            onClick={onClose}
            aria-label="Cerrar detalle"
          >
            ×
          </button>
        </div>
        <div className="drawer-badges">
          {row.status ? <Status value={String(row.status)} /> : null}
          {row.category ? <Tag value={String(row.category)} /> : null}
          {row.confidence ? (
            <Tag value={`confianza ${String(row.confidence)}`} />
          ) : null}
        </div>
        <div className="detail-block">
          <span>Qué detectó VERA</span>
          <p>
            {String(
              row.description ?? "Hallazgo estático que requiere revisión.",
            )}
          </p>
        </div>
        <div className="detail-block">
          <span>Por qué importa</span>
          <p>
            {String(
              row.impact ??
                row.expected_benefit ??
                "El impacto todavía requiere validación en el contexto de la aplicación.",
            )}
          </p>
        </div>
        <div className="detail-block">
          <span>Evidencia</span>
          <pre>{String(evidence)}</pre>
        </div>
        <div className="detail-block">
          <span>Origen</span>
          <button className="source-copy" onClick={copySource}>
            {source} · copiar ruta
          </button>
        </div>
        <div className="detail-block">
          <span>Qué hacer ahora</span>
          <ul>
            {verification.map((item) => (
              <li key={String(item)}>{String(item)}</li>
            ))}
          </ul>
          {row.recommendation ? (
            <p className="recommendation">{String(row.recommendation)}</p>
          ) : null}
        </div>
        {row.command && row.status === "detected_not_executed" && onRunCheck ? (
          <div className="check-action">
            <p>Este comando fue detectado, pero todavía no se ejecutó.</p>
            <button
              className="primary-button"
              disabled={runningCheck === String(row.id)}
              onClick={() => onRunCheck(row)}
            >
              {runningCheck === String(row.id)
                ? "Ejecutando en copia…"
                : `Ejecutar ${String(row.name ?? row.command)}`}
            </button>
          </div>
        ) : null}
        {row.command &&
        onPrepareCheck &&
        row.result &&
        typeof row.result === "object" &&
        (row.result as Record<string, unknown>).preparation_required === true ? (
          <div className="check-action dependency-action">
            <p>
              El check quedó bloqueado por dependencias. VERA puede preparar el
              entorno en una copia temporal y volver a ejecutar este comando.
            </p>
            <small>
              No modifica el proyecto original. Se usa el lockfile detectado,
              se omiten scripts de instalación y se informa cualquier timeout.
            </small>
            <button
              className="primary-button"
              disabled={preparingCheck === String(row.id)}
              onClick={() => onPrepareCheck(row)}
            >
              {preparingCheck === String(row.id)
                ? "Preparando dependencias..."
                : "Preparar dependencias y volver a ejecutar"}
            </button>
          </div>
        ) : null}
        {row.runtime &&
        row.status === "detected_not_started" &&
        onRunRuntime ? (
          <div className="check-action">
            <p>Este servicio fue detectado, pero todavía no se inició.</p>
            <button
              className="primary-button"
              disabled={runningRuntime === String(row.id)}
              onClick={() => onRunRuntime(row)}
            >
              {runningRuntime === String(row.id)
                ? "Iniciando y probando…"
                : "Iniciar prueba de runtime"}
            </button>
          </div>
        ) : null}
        {row.runtime &&
        onPrepareRuntime &&
        row.result &&
        typeof row.result === "object" &&
        (row.result as Record<string, unknown>).preparation_required === true ? (
          <div className="check-action dependency-action">
            <p>
              Faltan dependencias en la copia de prueba. VERA puede ejecutar
              <code> npm ci </code> o <code> npm install </code> dentro de una
              copia temporal y volver a probar el servicio.
            </p>
            <small>
              No modifica tu proyecto original. Puede requerir red y tardar
              hasta unos minutos; los scripts de instalación se omiten por
              seguridad.
            </small>
            <button
              className="primary-button"
              disabled={preparingRuntime === String(row.id)}
              onClick={() => onPrepareRuntime(row)}
            >
              {preparingRuntime === String(row.id)
                ? "Preparando dependencias..."
                : "Preparar dependencias y volver a probar"}
            </button>
          </div>
        ) : null}
        {row.result ? (
          <div className="detail-block">
            <span>Resultado de ejecución</span>
            <pre>{JSON.stringify(row.result, null, 2)}</pre>
          </div>
        ) : null}
        {row.refactor_advisor && typeof row.refactor_advisor === "object" ? (
          <RefactorAdvisor
            advisor={row.refactor_advisor as Record<string, unknown>}
          />
        ) : null}
        <div className="drawer-actions">
          <button className="primary-button" onClick={copySource}>
            Copiar evidencia
          </button>
          <button className="ghost-button" onClick={onClose}>
            Cerrar
          </button>
        </div>
      </aside>
    </div>
  );
}
