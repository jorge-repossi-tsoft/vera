import type { SectionKey } from "../../interfaces/navigation";
import { Status } from "../common/Status";
import { Tag } from "../common/Tag";

export function SectionView({
  title,
  icon,
  rows,
  query,
  setQuery,
  section,
  onOpen,
}: {
  title: string;
  icon: string;
  rows: Record<string, unknown>[];
  query: string;
  setQuery: (value: string) => void;
  section: SectionKey;
  onOpen: (row: Record<string, unknown>) => void;
}) {
  const descriptions: Partial<Record<SectionKey, string>> = {
    bugs: "Bugs confirmados por una verificación reproducible. Si está vacío, no significa que el proyecto esté libre de bugs.",
    security:
      "Patrones de riesgo encontrados en el código fuente. Son sospechas y requieren revisión.",
    vulnerabilities:
      "Dependencias inventariadas. CVE significa vulnerabilidad publicada; esta corrida no consultó advisories.",
    quality:
      "Deuda técnica y posibles archivos huérfanos detectados estáticamente; son candidatos, no confirmaciones.",
    usability:
      "Señales estáticas de accesibilidad y experiencia de uso que requieren revisión humana.",
    improvements:
      "Cambios sugeridos a partir de evidencia del código; todavía no están aplicados ni verificados.",
    checks:
      "Comandos detectados en el proyecto. Se pueden ejecutar uno por uno, con confirmación, en una copia descartable.",
    runtime:
      "Servicios locales detectados. VERA puede iniciar uno en una copia descartable, esperar su health check y detenerlo automáticamente.",
    errors:
      "Errores observados durante checks, benchmark o runtime. Si está vacío, no hubo una ejecución que reportara errores.",
    broken_functionality:
      "Flujos que fallaron durante una verificación. La lectura estática no confirma por sí sola una funcionalidad rota.",
    skills:
      "Catálogo de capacidades instaladas en la máquina de VERA. No son hallazgos del proyecto y no se ejecutan todas automáticamente.",
    agents:
      "Roles disponibles para planificar, revisar y ejecutar acciones aprobadas. Esta sección registra su disponibilidad y uso.",
    evidence:
      "Trazas de origen, fórmula y ejecución que permiten auditar cada resultado del diagnóstico.",
  };
  return (
    <section className="section-view">
      <div className="section-intro">
        <div>
          <p className="eyebrow">EXPLORAR / {section.toUpperCase()}</p>
          <h1>
            <span className="section-icon">{icon}</span>
            {title}
          </h1>
          <p>
            {descriptions[section] ??
              "Cada registro conserva la referencia a su fuente y puede abrirse para ver el diagnóstico completo."}
          </p>
        </div>
        <div className="section-count">
          <strong>{rows.length}</strong>
          <span>registros visibles</span>
        </div>
      </div>
      <div className="toolbar">
        <label className="search">
          <span>⌕</span>
          <input
            aria-label={`Filtrar ${title}`}
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Filtrar por texto, archivo o estado…"
          />
        </label>
        <span className="filter-note">
          Fuente: snapshot local · sin datos simulados
        </span>
      </div>
      {rows.length ? (
        <div className="data-table">
          {rows.map((row, index) => (
            <article
              className="data-row interactive-row"
              key={String(row.id ?? row.finding_id ?? index)}
              onClick={() => onOpen(row)}
              tabIndex={0}
              onKeyDown={(event) => {
                if (event.key === "Enter" || event.key === " ") onOpen(row);
              }}
            >
              <div className="row-index">
                {String(index + 1).padStart(2, "0")}
              </div>
              <div className="row-main">
                <h2>
                  {String(
                    row.title ??
                      row.name ??
                      row.dependency ??
                      row.kind ??
                      row.id ??
                      row.finding_id ??
                      "Registro",
                  )}
                </h2>
                <p>
                  {String(
                    row.description ??
                      row.rationale ??
                      row.expected_benefit ??
                      row.impact ??
                      row.source ??
                      "Abrir para ver evidencia y acción sugerida.",
                  )}
                </p>
              </div>
              <div className="row-meta">
                {row.status ? <Status value={String(row.status)} /> : null}
                {row.category ? <Tag value={String(row.category)} /> : null}
                {row.file ? (
                  <code>
                    {String(row.file)}
                    {row.line ? `:${String(row.line)}` : ""}
                  </code>
                ) : null}
                {row.source ? <small>{String(row.source)}</small> : null}
              </div>
              <button
                className="row-arrow"
                aria-label={`Abrir detalle de ${String(row.id ?? row.finding_id ?? index)}`}
                onClick={(event) => {
                  event.stopPropagation();
                  onOpen(row);
                }}
              >
                ↗
              </button>
            </article>
          ))}
        </div>
      ) : (
        <div className="empty-state">
          <span>∅</span>
          <h2>
            {section === "bugs"
              ? "No hay bugs confirmados"
              : section === "broken_functionality"
                ? "No hay flujos rotos confirmados"
                : section === "errors"
                  ? "No hay errores observados"
                  : section === "skills"
                    ? "No hay capacidades registradas"
                    : section === "agents"
                      ? "No hay agentes registrados"
                      : "Sin datos para este filtro"}
          </h2>
          <p>
            {section === "bugs"
              ? "VERA necesita ejecutar un test o verificación que falle para confirmar un bug. Esto no significa que el proyecto esté libre de bugs."
              : section === "broken_functionality"
                ? "VERA necesita ejecutar un check o runtime que demuestre el flujo fallido."
                : section === "errors"
                  ? "No se registró un error durante las acciones ejecutadas en esta corrida."
                  : section === "skills"
                    ? "Las capacidades disponibles pertenecen a la instalación de VERA, no al proyecto analizado."
                    : section === "agents"
                      ? "Los agentes son roles de VERA. Solo aparecen como usados cuando participan en una acción."
                      : "La corrida no contiene registros que coincidan. La ausencia de datos no se convierte en cero."}
          </p>
        </div>
      )}
    </section>
  );
}
