import { useEffect, useMemo, useState } from "react";

type Provider = {
  id: string;
  label: string;
  configured: boolean;
  read_only: boolean;
  token_env: string;
};
type Project = {
  project_id: string;
  name: string;
  full_name: string;
  default_branch: string;
  web_url: string;
  visibility: string;
  updated_at: string;
};
type Branch = { name: string; protected?: boolean };
type RemoteReviewMode = "branch" | "compare";
type RemoteLine = {
  kind: string;
  old_line: number | null;
  new_line: number | null;
  text: string;
};
type RemoteDiff = {
  old_path: string;
  new_path: string;
  status: string;
  additions: number;
  deletions: number;
  binary: boolean;
  hunks: { header: string; lines: RemoteLine[] }[];
};
type RemoteAnalysis = {
  run: {
    project_name: string;
    status: string;
    base: string;
    head: string;
    mode?: RemoteReviewMode;
    limitations: string[];
  };
  remote: {
    provider: string;
    project: string;
    base: string;
    head: string;
    mode?: RemoteReviewMode;
    comparison: Record<string, unknown>;
  };
  diff: RemoteDiff[];
  quality: Record<string, unknown>[];
  usability: Record<string, unknown>[];
  security: Record<string, unknown>[];
  improvements: Record<string, unknown>[];
  summary: Record<string, number>;
};

export default function RemoteView() {
  const [providers, setProviders] = useState<Provider[]>([]);
  const [provider, setProvider] = useState("github");
  const [projects, setProjects] = useState<Project[]>([]);
  const [project, setProject] = useState("");
  const [base, setBase] = useState("main");
  const [head, setHead] = useState("");
  const [reviewMode, setReviewMode] = useState<RemoteReviewMode>("branch");
  const [branches, setBranches] = useState<Branch[]>([]);
  const [loadingBranches, setLoadingBranches] = useState(false);
  const [branchesError, setBranchesError] = useState<string | null>(null);
  const [loadingProjects, setLoadingProjects] = useState(false);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [analysis, setAnalysis] = useState<RemoteAnalysis | null>(null);
  const [selectedFile, setSelectedFile] = useState("");
  const [filter, setFilter] = useState("");

  useEffect(() => {
    Promise.all([
      fetch("/api/integrations/providers").then((response) => response.json()),
      fetch("/api/remote-analysis").then((response) =>
        response.status === 404
          ? null
          : response.ok
            ? response.json()
            : Promise.reject(new Error("No se pudo leer el análisis remoto")),
      ),
    ])
      .then(([providerPayload, saved]) => {
        const available = (providerPayload.providers ?? []) as Provider[];
        setProviders(available);
        const configured = available.find((item) => item.configured);
        if (configured) setProvider(configured.id);
        if (saved) {
          setAnalysis(saved as RemoteAnalysis);
          setSelectedFile(
            String((saved as RemoteAnalysis).diff[0]?.new_path ?? ""),
          );
        }
      })
      .catch((reason) =>
        setError(
          reason instanceof Error
            ? reason.message
            : "No se pudo cargar la conexión remota",
        ),
      );
  }, []);

  useEffect(() => {
    const selectedProvider = providers.find((item) => item.id === provider);
    if (!selectedProvider?.configured) {
      setProjects([]);
      setBranches([]);
      return;
    }
    const controller = new AbortController();
    setLoadingProjects(true);
    setError(null);
    fetch(`/api/integrations/${provider}/projects`, {
      signal: controller.signal,
    })
      .then(async (response) => {
        const payload = await response.json();
        if (!response.ok)
          throw new Error(
            payload.error ?? "No se pudieron listar los repositorios",
          );
        return payload.projects as Project[];
      })
      .then((items) => {
        if (controller.signal.aborted) return;
        setProjects(items);
        if (items[0]) chooseProject(items[0].project_id, items);
      })
      .catch((reason) => {
        if (reason?.name !== "AbortError")
          setError(
            reason instanceof Error
              ? reason.message
              : "No se pudieron listar los repositorios",
          );
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoadingProjects(false);
      });
    return () => controller.abort();
  }, [provider, providers]);

  useEffect(() => {
    const selectedProvider = providers.find((item) => item.id === provider);
    if (!selectedProvider?.configured || !project) {
      setBranches([]);
      setBranchesError(null);
      return;
    }
    const controller = new AbortController();
    setLoadingBranches(true);
    setBranchesError(null);
    fetch(
      `/api/integrations/${provider}/branches?project=${encodeURIComponent(project)}`,
      { signal: controller.signal },
    )
      .then(async (response) => {
        const payload = await response.json();
        if (!response.ok)
          throw new Error(payload.error ?? "No se pudieron cargar las ramas");
        return payload.branches as Branch[];
      })
      .then((items) => {
        if (controller.signal.aborted) return;
        const defaultBranch =
          projects.find((item) => item.project_id === project)
            ?.default_branch ||
          items[0]?.name ||
          "main";
        setBranches(
          items.some((item) => item.name === defaultBranch)
            ? items
            : [{ name: defaultBranch }, ...items],
        );
        setBase(reviewMode === "compare" ? defaultBranch : "");
        setHead(defaultBranch);
      })
      .catch((reason) => {
        if (reason?.name !== "AbortError")
          setBranchesError(
            reason instanceof Error
              ? reason.message
              : "No se pudieron cargar las ramas",
          );
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoadingBranches(false);
      });
    return () => controller.abort();
  }, [provider, providers, project, projects, reviewMode]);

  const visibleDiff = useMemo(() => {
    const needle = filter.trim().toLowerCase();
    return (
      analysis?.diff.filter(
        (item) =>
          !needle ||
          `${item.new_path} ${item.status}`.toLowerCase().includes(needle),
      ) ?? []
    );
  }, [analysis, filter]);
  const currentDiff =
    visibleDiff.find((item) => item.new_path === selectedFile) ??
    visibleDiff[0];
  const currentFindings = currentDiff
    ? [
        ...(analysis?.quality ?? []),
        ...(analysis?.usability ?? []),
        ...(analysis?.security ?? []),
        ...(analysis?.improvements ?? []),
      ].filter(
        (item) =>
          String(item.file ?? item.source_file ?? "") === currentDiff.new_path,
      )
    : [];
  const selectedProvider = providers.find((item) => item.id === provider);

  function chooseProject(nextProject: string, availableProjects = projects) {
    setProject(nextProject);
    setBranches([]);
    setBranchesError(null);
    const selected = availableProjects.find(
      (item) => item.project_id === nextProject,
    );
    const branch = selected?.default_branch || "";
    setBase(reviewMode === "compare" ? branch : "");
    setHead(branch);
  }

  async function runAnalysis() {
    if (!project || !head || (reviewMode === "compare" && !base)) {
      setError(
        "Elegí un repositorio, una referencia base y una referencia objetivo.",
      );
      return;
    }
    setRunning(true);
    setError(null);
    try {
      const response = await fetch("/api/integrations/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          provider,
          project,
          base: reviewMode === "compare" ? base : "",
          head,
        }),
      });
      const payload = await response.json();
      if (!response.ok)
        throw new Error(
          payload.error ?? "No se pudo analizar el repositorio remoto",
        );
      setAnalysis(payload as RemoteAnalysis);
      setSelectedFile(String(payload.diff?.[0]?.new_path ?? ""));
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : "No se pudo analizar el repositorio remoto",
      );
    } finally {
      setRunning(false);
    }
  }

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
                  setBase(head || projects.find((item) => item.project_id === project)?.default_branch || "");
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

function RemoteResult({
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
