import { Status } from "../common/Status";
import { Tag } from "../common/Tag";

export function SecurityView({
  coverage,
  findings,
  query,
  setQuery,
  onOpen,
}: {
  coverage: Record<string, unknown>[];
  findings: Record<string, unknown>[];
  query: string;
  setQuery: (value: string) => void;
  onOpen: (row: Record<string, unknown>) => void;
}) {
  const visible = query.trim()
    ? findings.filter((row) =>
        JSON.stringify(row).toLowerCase().includes(query.trim().toLowerCase()),
      )
    : findings;
  return (
    <section className="section-view">
      <div className="section-intro">
        <div>
          <p className="eyebrow">EXPLORAR / SEGURIDAD</p>
          <h1>
            <span className="section-icon">⌁</span>Seguridad con cobertura
          </h1>
          <p>
            VERA separa lo que revisó en código de lo que todavía no pudo
            probar. Un cero no representa seguridad completa.
          </p>
        </div>
        <div className="section-count">
          <strong>{visible.length}</strong>
          <span>hallazgos de código</span>
        </div>
      </div>
      <div className="coverage-grid">
        {coverage.map((item) => (
          <article className="coverage-card" key={String(item.id)}>
            <Status value={String(item.status)} />
            <h2>{String(item.title)}</h2>
            <strong>{item.value == null ? "—" : String(item.value)}</strong>
            <p>{String(item.description)}</p>
          </article>
        ))}
      </div>
      <div className="toolbar">
        <label className="search">
          <span>⌕</span>
          <input
            aria-label="Filtrar seguridad"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Filtrar hallazgos de código…"
          />
        </label>
        <span className="filter-note">
          Fuente: scanner local · sin red · sin runtime
        </span>
      </div>
      {visible.length ? (
        <div className="data-table">
          {visible.map((row, index) => (
            <article
              className="data-row interactive-row"
              key={String(row.finding_id ?? row.id ?? index)}
              onClick={() => onOpen(row)}
            >
              <div className="row-index">
                {String(index + 1).padStart(2, "0")}
              </div>
              <div className="row-main">
                <h2>
                  {String(row.title ?? row.category ?? "Hallazgo de seguridad")}
                </h2>
                <p>
                  {String(
                    row.description ??
                      row.recommendation ??
                      row.evidence ??
                      "Abrir para ver evidencia y recomendación.",
                  )}
                </p>
              </div>
              <div className="row-meta">
                <Status value={String(row.status ?? "suspected")} />
                <Tag value={String(row.severity ?? "unknown")} />
                {row.file ? (
                  <code>
                    {String(row.file)}
                    {row.line ? `:${String(row.line)}` : ""}
                  </code>
                ) : null}
              </div>
              <button
                className="row-arrow"
                aria-label="Abrir detalle de seguridad"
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
          <span>✓</span>
          <h2>Sin patrones de riesgo detectados</h2>
          <p>
            Esto solo cubre el scanner estático de código. Revisá arriba las
            áreas que quedaron no evaluadas.
          </p>
        </div>
      )}
    </section>
  );
}
