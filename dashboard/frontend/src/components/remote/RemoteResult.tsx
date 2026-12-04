import type { RemoteAnalysis, RemoteDiff } from "../../interfaces/remote";

export function RemoteResult({
  analysis,
  visibleDiff,
  currentDiff,
  currentFindings,
  selectedFile,
  setSelectedFile,
  filter,
  setFilter,
}: {
  analysis: RemoteAnalysis;
  visibleDiff: RemoteDiff[];
  currentDiff?: RemoteDiff;
  currentFindings: Record<string, unknown>[];
  selectedFile: string;
  setSelectedFile: (value: string) => void;
  filter: string;
  setFilter: (value: string) => void;
}) {
  return (
    <>
      <section className="remote-summary">
        <div>
          <span>PROYECTO</span>
          <strong>{analysis.remote.project}</strong>
          <small>
            {analysis.remote.mode === "branch" || !analysis.remote.base
              ? `${analysis.remote.provider} · rama ${analysis.remote.head}`
              : `${analysis.remote.provider} · ${analysis.remote.base} → ${analysis.remote.head}`}
          </small>
        </div>
        <div>
          <strong>{analysis.summary.additions ?? 0}</strong>
          <small>líneas agregadas</small>
        </div>
        <div>
          <strong>{analysis.summary.deletions ?? 0}</strong>
          <small>líneas eliminadas</small>
        </div>
        <div>
          <strong>
            {(analysis.summary.quality_findings ?? 0) +
              (analysis.summary.security_findings ?? 0) +
              (analysis.summary.improvements ?? 0)}
          </strong>
          <small>señales vinculadas</small>
        </div>
      </section>
      <div className="remote-grid">
        <section className="panel remote-files">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">CAMBIOS DETECTADOS</p>
              <h2>Archivos del diff</h2>
            </div>
            <span className="signal">{visibleDiff.length} visibles</span>
          </div>
          <label className="search remote-search">
            <span>⌕</span>
            <input
              aria-label="Filtrar archivos modificados"
              value={filter}
              onChange={(event) => setFilter(event.target.value)}
              placeholder="Filtrar archivo…"
            />
          </label>
          <div className="remote-file-list">
            {visibleDiff.length ? (
              visibleDiff.map((item) => (
                <button
                  className={`remote-file ${selectedFile === item.new_path ? "active" : ""}`}
                  key={item.new_path}
                  onClick={() => setSelectedFile(item.new_path)}
                >
                  <span>
                    <strong>{item.new_path}</strong>
                    <small>
                      {item.status} · +{item.additions} −{item.deletions}
                    </small>
                  </span>
                  <b>›</b>
                </button>
              ))
            ) : (
              <p className="small-note">
                No hay archivos que coincidan con el filtro.
              </p>
            )}
          </div>
        </section>
        <section className="panel remote-diff">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">DIFERENCIA NORMALIZADA</p>
              <h2>{currentDiff?.new_path ?? "Sin cambios"}</h2>
            </div>
            {currentDiff && (
              <span className="signal">
                +{currentDiff.additions} · −{currentDiff.deletions}
              </span>
            )}
          </div>
          {currentDiff ? (
            <div className="diff-code">
              {currentDiff.binary ? (
                <p className="small-note">
                  Archivo binario o diff no disponible.
                </p>
              ) : (
                currentDiff.hunks
                  .flatMap((hunk) => hunk.lines)
                  .map((line, index) => (
                    <div
                      className={`diff-line ${line.kind}`}
                      key={`${line.old_line}-${line.new_line}-${index}`}
                    >
                      <span>{line.old_line ?? ""}</span>
                      <span>{line.new_line ?? ""}</span>
                      <code>
                        {line.kind === "add"
                          ? "+"
                          : line.kind === "remove"
                            ? "-"
                            : " "}
                        {line.text}
                      </code>
                    </div>
                  ))
              )}
            </div>
          ) : (
            <div className="empty-state compact">
              <span>—</span>
              <h2>Diff vacío</h2>
              <p>Las referencias no tienen cambios comparables.</p>
            </div>
          )}
          {currentFindings.length ? (
            <div className="remote-findings">
              <p className="eyebrow">HALLAZGOS VINCULADOS A ESTE ARCHIVO</p>
              {currentFindings.map((item, index) => (
                <article
                  key={String(item.finding_id ?? item.improvement_id ?? index)}
                >
                  <strong>
                    {String(item.title ?? item.category ?? "Señal")}
                  </strong>
                  <p>
                    {String(
                      item.description ??
                        item.recommendation ??
                        item.change ??
                        "",
                    )}
                  </p>
                  <small>
                    {String(
                      item.impact ??
                        item.expected_benefit ??
                        "Requiere revisión humana.",
                    )}
                  </small>
                </article>
              ))}
            </div>
          ) : (
            <p className="small-note remote-no-findings">
              No hay hallazgos estáticos vinculados a este archivo modificado.
            </p>
          )}
        </section>
      </div>
      <div className="remote-limitations">
        <strong>Qué hizo VERA</strong>
        <span>
          Comparó referencias, leyó{" "}
          {analysis.summary.source_files ?? analysis.summary.python_files ?? 0}{" "}
          archivos de la copia temporal y vinculó señales solo a archivos
          modificados.
        </span>
        {analysis.run.limitations.map((item) => (
          <span key={item}>· {item}</span>
        ))}
      </div>
    </>
  );
}
