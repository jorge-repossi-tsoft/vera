import { useRemoteView } from "../../hooks/useRemoteView";
import { RemoteResult } from "./RemoteResult";

export function RemoteView() {
  const {
    remote,
    error,
    running,
    analysis,
    selectedFile,
    setSelectedFile,
    filter,
    setFilter,
    visibleDiff,
    currentDiff,
    currentFindings,
    runAnalysis,
  } = useRemoteView();
  const {
    providers,
    provider,
    setProvider,
    selectedProvider,
    projects,
    project,
    chooseProject,
    selectedRemoteProject,
    base,
    setBase,
    head,
    setHead,
    reviewMode,
    setReviewMode,
    branches,
    loadingProjects,
    loadingBranches,
    branchesError,
  } = remote;

  return (
    <section className="section-view remote-view">
      <div className="section-intro">
        <div>
          <p className="eyebrow">EXPLORAR / REPOSITORIOS REMOTOS</p>
          <h1>
            <span className="section-icon">⇄</span>GitHub y GitLab
          </h1>
          <p>
            Leé una referencia remota, compará dos commits y revisá mejoras
            vinculadas a las líneas modificadas. Esta fase es de solo lectura.
          </p>
        </div>
        <div className="section-count">
          <strong>
            {analysis ? String(analysis.summary.changed_files ?? 0) : "—"}
          </strong>
          <span>archivos modificados</span>
        </div>
      </div>
      <section className="panel remote-connect">
        <div className="panel-heading">
          <div>
            <p className="eyebrow">CONEXIÓN DE SOLO LECTURA</p>
            <h2>Elegir qué revisar</h2>
          </div>
          <span className="signal">sin push · sin merge</span>
        </div>
        <div className="remote-form">
          <label>
            Proveedor
            <select
              value={provider}
              onChange={(event) => setProvider(event.target.value)}
            >
              {providers.map((item) => (
                <option value={item.id} key={item.id}>
                  {item.label} · {item.configured ? "configurado" : "sin token"}
                </option>
              ))}
            </select>
          </label>
          <label>
            Repositorio
            <select
              value={project}
              onChange={(event) => chooseProject(event.target.value)}
              disabled={!projects.length || loadingProjects}
            >
              <option value="">
                {loadingProjects
                  ? "Cargando repositorios…"
                  : selectedProvider?.configured
                    ? "Seleccioná un repositorio"
                    : `Configurá ${selectedProvider?.token_env ?? "el token"} en el backend`}
              </option>
              {projects.map((item) => (
                <option value={item.project_id} key={item.project_id}>
                  {item.full_name || item.name}
                </option>
              ))}
            </select>
          </label>
          <div className="remote-mode-options" aria-label="Modo de análisis remoto">
            <label>
              <input
                type="radio"
                name="remote-review-mode-page"
                checked={reviewMode === "branch"}
                onChange={() => {
                  setReviewMode("branch");
                  setBase("");
                }}
              />
              Analizar una rama
            </label>
            <label>
              <input
                type="radio"
                name="remote-review-mode-page"
                checked={reviewMode === "compare"}
                onChange={() => {
                  setReviewMode("compare");
                  setBase(head || selectedRemoteProject?.default_branch || "");
                }}
              />
              Comparar dos ramas
            </label>
          </div>
          {reviewMode === "compare" && (
          <label>
            Rama base
            <select
              aria-label="Rama base"
              value={base}
              onChange={(event) => setBase(event.target.value)}
              disabled={loadingBranches || !branches.length}
            >
              <option value="">
                {loadingBranches ? "Cargando ramas…" : "Elegí una rama"}
              </option>
              {branches.map((item) => (
                <option value={item.name} key={`base-${item.name}`}>
                  {item.name}
                  {item.protected ? " · protegida" : ""}
                </option>
              ))}
            </select>
          </label>
          )}
          <label>
            {reviewMode === "compare" ? "Rama objetivo" : "Rama a analizar"}
            <select
              aria-label={reviewMode === "compare" ? "Rama objetivo" : "Rama a analizar"}
              value={head}
              onChange={(event) => setHead(event.target.value)}
              disabled={loadingBranches || !branches.length}
            >
              <option value="">
                {loadingBranches ? "Cargando ramas…" : "Elegí una rama"}
              </option>
              {branches.map((item) => (
                <option value={item.name} key={`head-${item.name}`}>
                  {item.name}
                  {item.protected ? " · protegida" : ""}
                </option>
              ))}
            </select>
          </label>
          <button
            className="primary-button remote-run"
            disabled={
              running ||
              !selectedProvider?.configured ||
              loadingBranches ||
              !branches.length
            }
            onClick={runAnalysis}
          >
            {running ? "Descargando y analizando…" : "Analizar diff"}
          </button>
        </div>
        {branchesError && (
          <p className="remote-error" role="alert">
            {branchesError}
          </p>
        )}
        <p className="small-note">
          VERA descarga una copia temporal, no ejecuta el código remoto y no
          envía el contenido a la IA automáticamente.
        </p>
        {error && (
          <p className="remote-error" role="alert">
            {error}
          </p>
        )}
      </section>
      {analysis ? (
        <RemoteResult
          analysis={analysis}
          visibleDiff={visibleDiff}
          currentDiff={currentDiff}
          currentFindings={currentFindings}
          selectedFile={selectedFile}
          setSelectedFile={setSelectedFile}
          filter={filter}
          setFilter={setFilter}
        />
      ) : (
        <div className="empty-state remote-empty">
          <span>⇄</span>
          <h2>Elegí un repositorio para empezar</h2>
          <p>
            El token se configura solo en el backend. VERA mostrará el diff y
            los hallazgos sin modificar GitHub ni GitLab.
          </p>
        </div>
      )}
    </section>
  );
}
