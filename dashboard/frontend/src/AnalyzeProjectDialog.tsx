import { type ChangeEvent, useEffect, useState } from "react";

type ProjectFile = File & { webkitRelativePath?: string };
type AnalysisEvent = {
  at: string;
  phase: string;
  message: string;
  level?: string;
};
type AnalysisJob = {
  job_id: string;
  status: string;
  phase?: string;
  message?: string;
  progress?: number;
  completed?: number;
  total?: number;
  events?: AnalysisEvent[];
  error?: string;
};
type Origin = "local" | "path" | "remote";
type RemoteReviewMode = "branch" | "compare";
type ProviderOption = {
  id: string;
  label: string;
  configured: boolean;
  token_env: string;
};
type ProjectOption = {
  project_id: string;
  full_name: string;
  name: string;
  default_branch: string;
};
type BranchOption = { name: string; protected?: boolean };

type Props = {
  status: string | null;
  job: AnalysisJob | null;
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
};

export default function AnalyzeProjectDialog({
  status,
  job,
  onClose,
  onSubmitPath,
  onSubmitFiles,
  onSubmitRemote,
}: Props) {
  const [phase, setPhase] = useState<1 | 2 | 3>(1);
  const [origin, setOrigin] = useState<Origin | null>(null);
  const [path, setPath] = useState("");
  const [name, setName] = useState("");
  const [files, setFiles] = useState<ProjectFile[]>([]);
  const [selectedName, setSelectedName] = useState("");
  const [submitted, setSubmitted] = useState(false);
  const [providers, setProviders] = useState<ProviderOption[]>([]);
  const [provider, setProvider] = useState("github");
  const [projects, setProjects] = useState<ProjectOption[]>([]);
  const [project, setProject] = useState("");
  const [base, setBase] = useState("");
  const [head, setHead] = useState("");
  const [reviewMode, setReviewMode] = useState<RemoteReviewMode>("branch");
  const [remoteLoading, setRemoteLoading] = useState(false);
  const [branches, setBranches] = useState<BranchOption[]>([]);
  const [branchesLoading, setBranchesLoading] = useState(false);
  const [branchesError, setBranchesError] = useState<string | null>(null);
  const selectedProject = files.length > 0;
  const selectedProvider = providers.find((item) => item.id === provider);
  const selectedRemoteProject = projects.find(
    (item) => item.project_id === project,
  );

  useEffect(() => {
    if (origin !== "remote") return;
    fetch("/api/integrations/providers")
      .then((response) => response.json())
      .then((payload) => {
        const available = (payload.providers ?? []) as ProviderOption[];
        setProviders(available);
        const configured = available.find((item) => item.configured);
        if (configured) setProvider(configured.id);
      })
      .catch(() => setProviders([]));
  }, [origin]);

  useEffect(() => {
    if (origin !== "remote" || !selectedProvider?.configured) {
      setProjects([]);
      setProject("");
      setBranches([]);
      return;
    }
    const controller = new AbortController();
    setProject("");
    setBase("");
    setHead("");
    setBranches([]);
    setBranchesError(null);
    setRemoteLoading(true);
    fetch("/api/integrations/" + provider + "/projects", {
      signal: controller.signal,
    })
      .then(async (response) => {
        const payload = await response.json();
        if (!response.ok)
          throw new Error(
            payload.error ?? "No se pudieron cargar los repositorios",
          );
        return payload.projects as ProjectOption[];
      })
      .then((items) => {
        if (controller.signal.aborted) return;
        setProjects(items);
        if (items[0]) chooseProject(items[0].project_id, items);
      })
      .catch((reason) => {
        if (reason?.name !== "AbortError") setProjects([]);
      })
      .finally(() => {
        if (!controller.signal.aborted) setRemoteLoading(false);
      });
    return () => controller.abort();
  }, [origin, provider, selectedProvider?.configured]);

  useEffect(() => {
    if (origin !== "remote" || !selectedProvider?.configured || !project) {
      setBranches([]);
      setBranchesError(null);
      return;
    }
    const controller = new AbortController();
    setBranchesLoading(true);
    setBranchesError(null);
    fetch(
      "/api/integrations/" +
        provider +
        "/branches?project=" +
        encodeURIComponent(project),
      { signal: controller.signal },
    )
      .then(async (response) => {
        const payload = await response.json();
        if (!response.ok)
          throw new Error(payload.error ?? "No se pudieron cargar las ramas");
        return payload.branches as BranchOption[];
      })
      .then((items) => {
        if (controller.signal.aborted) return;
        const defaultBranch =
          selectedRemoteProject?.default_branch || items[0]?.name || "main";
        const nextBranches = items.some((item) => item.name === defaultBranch)
          ? items
          : [{ name: defaultBranch }, ...items];
        setBranches(nextBranches);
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
        if (!controller.signal.aborted) setBranchesLoading(false);
      });
    return () => controller.abort();
  }, [
    origin,
    provider,
    project,
    selectedProvider?.configured,
    selectedRemoteProject?.default_branch,
    reviewMode,
  ]);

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

  function chooseOrigin(next: Origin) {
    setOrigin(next);
    setPhase(2);
    setSubmitted(false);
  }

  function chooseFolder(event: ChangeEvent<HTMLInputElement>) {
    const picked = Array.from(event.target.files ?? []) as ProjectFile[];
    setFiles(picked);
    setPath("");
    const first = picked[0]?.webkitRelativePath?.split("/")[0] ?? "";
    setSelectedName(first);
    if (!name && first) setName(first);
  }

  function submit() {
    setSubmitted(true);
    setPhase(3);
    if (origin === "local") onSubmitFiles(files, name.trim() || selectedName);
    if (origin === "path") onSubmitPath(path.trim(), name.trim());
    if (origin === "remote")
      onSubmitRemote(
        provider,
        project,
        reviewMode === "compare" ? base : "",
        head,
        name.trim(),
      );
  }

  const canSubmit =
    !submitted &&
    (origin === "local"
      ? selectedProject
      : origin === "path"
        ? Boolean(path.trim())
        : origin === "remote"
          ? Boolean(
              selectedProvider?.configured &&
              project &&
              branches.length &&
              head &&
              (reviewMode === "branch" || base) &&
              !branchesLoading,
            )
          : false);
  const phaseLabel =
    phase === 1
      ? "Elegí de dónde leer"
      : phase === 2
        ? "Configurá la entrada"
        : "Seguimiento de la lectura";

  return (
    <div className="dialog-backdrop" role="presentation">
      <section
        className={
          "dialog analysis-dialog " +
          (phase === 3 ? "analysis-dialog-progress" : "")
        }
        role="dialog"
        aria-modal="true"
        aria-labelledby="analyze-title"
      >
        <div className="dialog-top">
          <div>
            <p className="eyebrow">NUEVA CORRIDA</p>
            <strong className="dialog-phase-label">{phaseLabel}</strong>
          </div>
          <button
            className="close-button"
            onClick={onClose}
            aria-label="Cerrar"
          >
            ×
          </button>
        </div>
        <h2 id="analyze-title">Analizar proyecto</h2>
        <div className="analysis-steps" aria-label="Progreso de configuración">
          <span className={phase >= 1 ? "active" : ""}>
            <b>01</b> Origen
          </span>
          <span className={phase >= 2 ? "active" : ""}>
            <b>02</b> Configuración
          </span>
          <span className={phase >= 3 ? "active" : ""}>
            <b>03</b> Lectura
          </span>
        </div>

        {phase === 1 && (
          <>
            <p className="dialog-copy">
              Elegí cómo querés entregarle el proyecto a VERA. Cada opción abre
              un flujo diferente.
            </p>
            <div className="origin-options">
              <button
                className="origin-option"
                onClick={() => chooseOrigin("local")}
              >
                <b>01</b>
                <span>
                  <strong>Carpeta local</strong>
                  <small>Buscar una carpeta completa desde tu equipo.</small>
                </span>
                <i>→</i>
              </button>
              <button
                className="origin-option"
                onClick={() => chooseOrigin("path")}
              >
                <b>02</b>
                <span>
                  <strong>Ruta local</strong>
                  <small>
                    Escribir una ruta que VERA pueda leer directamente.
                  </small>
                </span>
                <i>→</i>
              </button>
              <button
                className="origin-option"
                onClick={() => chooseOrigin("remote")}
              >
                <b>03</b>
                <span>
                  <strong>Repositorio remoto</strong>
                  <small>Elegir GitHub o GitLab y seleccionar sus ramas.</small>
                </span>
                <i>→</i>
              </button>
            </div>
          </>
        )}

        {phase === 2 && (
          <>
            <p className="dialog-copy">
              Configurá la entrada. VERA trabajará en modo lectura y no
              modificará el origen.
            </p>
            {origin === "local" && (
              <div className="folder-picker">
                <label className="folder-button" htmlFor="project-folder">
                  ⌁ Buscar carpeta
                </label>
                <input
                  id="project-folder"
                  className="visually-hidden"
                  type="file"
                  multiple
                  onChange={chooseFolder}
                  {...({ webkitdirectory: "", directory: "" } as Record<
                    string,
                    string
                  >)}
                />
                <span>
                  {selectedProject
                    ? selectedName + " · " + files.length + " archivos"
                    : "Elegí la carpeta raíz del proyecto"}
                </span>
              </div>
            )}
            {origin === "path" && (
              <label>
                Ruta local
                <input
                  value={path}
                  onChange={(event) => setPath(event.target.value)}
                  placeholder="C:\Proyectos\MiProyecto"
                  autoFocus
                />
              </label>
            )}
            {origin === "remote" && (
              <div className="remote-modal-form">
                <div className="data-row__flex">
                  <label>
                    Proveedor
                    <select
                      value={provider}
                      onChange={(event) => setProvider(event.target.value)}
                    >
                      {providers.map((item) => (
                        <option value={item.id} key={item.id}>
                          {item.label} ·{" "}
                          {item.configured ? "configurado" : "sin token"}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label>
                    Repositorio
                    <select
                      value={project}
                      onChange={(event) => chooseProject(event.target.value)}
                      disabled={!projects.length || remoteLoading}
                    >
                      <option value="">
                        {remoteLoading
                          ? "Cargando repositorios…"
                          : selectedProvider?.configured
                            ? "Elegí un repositorio"
                            : "Token no configurado en el backend"}
                      </option>
                      {projects.map((item) => (
                        <option value={item.project_id} key={item.project_id}>
                          {item.full_name || item.name}
                        </option>
                      ))}
                    </select>
                  </label>
                </div>

                <div
                  className="remote-mode-options"
                  aria-label="Modo de análisis remoto"
                >
                  {" "}
                  <div className="remote-mode-option">
                    <input
                      id="remote-review-mode-branch"
                      type="radio"
                      name="remote-review-mode-dialog"
                      checked={reviewMode === "branch"}
                      onChange={() => {
                        setReviewMode("branch");
                        setBase("");
                      }}
                    />
                    <label htmlFor="remote-review-mode-branch">
                      <p>Analizar una rama</p>
                    </label>
                  </div>
                  <div className="remote-mode-option">
                    <input
                      id="remote-review-mode-compare"
                      type="radio"
                      name="remote-review-mode-dialog"
                      checked={reviewMode === "compare"}
                      onChange={() => {
                        setReviewMode("compare");
                        setBase(
                          head || selectedRemoteProject?.default_branch || "",
                        );
                      }}
                    />
                    <label htmlFor="remote-review-mode-compare">
                      <p>Comparar dos ramas</p>
                    </label>
                  </div>
                </div>
                <div className="remote-ref-grid">
                  {reviewMode === "compare" && (
                    <label>
                      Rama base
                      <select
                        aria-label="Rama base"
                        value={base}
                        onChange={(event) => setBase(event.target.value)}
                        disabled={branchesLoading || !branches.length}
                      >
                        <option value="">
                          {branchesLoading
                            ? "Cargando ramas…"
                            : "Elegí una rama"}
                        </option>
                        {branches.map((item) => (
                          <option value={item.name} key={"base-" + item.name}>
                            {item.name}
                            {item.protected ? " · protegida" : ""}
                          </option>
                        ))}
                      </select>
                    </label>
                  )}
                  <label>
                    {reviewMode === "compare"
                      ? "Rama objetivo"
                      : "Rama a analizar"}
                    <select
                      aria-label={
                        reviewMode === "compare"
                          ? "Rama objetivo"
                          : "Rama a analizar"
                      }
                      value={head}
                      onChange={(event) => setHead(event.target.value)}
                      disabled={branchesLoading || !branches.length}
                    >
                      <option value="">
                        {branchesLoading ? "Cargando ramas…" : "Elegí una rama"}
                      </option>
                      {branches.map((item) => (
                        <option value={item.name} key={"head-" + item.name}>
                          {item.name}
                          {item.protected ? " · protegida" : ""}
                        </option>
                      ))}
                    </select>
                  </label>
                </div>
                {branchesError && (
                  <p className="remote-inline-error">{branchesError}</p>
                )}
              </div>
            )}
            <label>
              Nombre visible <span className="optional">opcional</span>
              <input
                value={name}
                onChange={(event) => setName(event.target.value)}
                placeholder="Mi proyecto"
              />
            </label>
            <div className="safe-note">
              <button
                className="safe-note-trigger"
                type="button"
                aria-label="Ver condiciones de lectura"
                aria-describedby="analysis-safety-note"
              >
                !
              </button>
              <div
                className="safe-note-popover"
                id="analysis-safety-note"
                role="tooltip"
              >
                <strong>Modo lectura activo</strong>
                <span>Código local: se excluyen dependencias y builds.</span>
                <span>
                  Repositorio: VERA carga sus ramas y no modifica GitHub ni
                  GitLab.
                </span>
              </div>
            </div>
          </>
        )}

        {phase === 3 && (
          <div className="analysis-phase-three">
            {job ? (
              <AnalysisProgress job={job} />
            ) : (
              <div className="remote-live-log" aria-live="polite">
                <span className="progress-pulse" />
                <strong>{status ?? "Preparando lectura…"}</strong>
                <small>VERA está preparando la copia y la evidencia.</small>
              </div>
            )}
          </div>
        )}
        {status && (
          <p
            className={
              "dialog-status " +
              (status.toLowerCase().includes("error") ||
              status.toLowerCase().includes("falló")
                ? "error"
                : "")
            }
          >
            {status}
          </p>
        )}
        <div className="dialog-actions">
          {phase === 2 && (
            <button className="ghost-button" onClick={() => setPhase(1)}>
              Volver
            </button>
          )}
          {phase <= 2 && (
            <button className="ghost-button" onClick={onClose}>
              Cancelar
            </button>
          )}
          {phase === 3 && (
            <button className="ghost-button" onClick={onClose}>
              Cerrar
            </button>
          )}
          {phase === 2 && (
            <button
              className="primary-button"
              disabled={!canSubmit}
              onClick={submit}
            >
              Iniciar análisis
            </button>
          )}
        </div>
      </section>
    </div>
  );
}

function AnalysisProgress({ job }: { job: AnalysisJob }) {
  const progress = Math.max(0, Math.min(100, job.progress ?? 0));
  const events = (job.events ?? []).slice(-6).reverse();
  return (
    <div className="analysis-progress" aria-live="polite">
      <div className="analysis-progress-head">
        <div>
          <span className="analysis-kicker">LECTURA EN VIVO</span>
          <strong>{job.phase ?? "Preparando"}</strong>
        </div>
        <b>{progress}%</b>
      </div>
      <div className="analysis-progress-track">
        <span style={{ width: progress + "%" }} />
      </div>
      <p className="analysis-progress-message">
        <i className="progress-pulse" />
        {job.message ?? "Preparando la lectura…"}
        {job.completed != null && job.total ? (
          <small>
            {job.completed}/{job.total} etapas
          </small>
        ) : null}
      </p>
      <ul className="analysis-log">
        {events.map((event, index) => (
          <li
            key={event.at + "-" + index}
            className={event.level === "error" ? "error" : ""}
          >
            <time>{formatTime(event.at)}</time>
            <span>{event.message}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function formatTime(value: string) {
  return new Intl.DateTimeFormat("es-AR", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  }).format(new Date(value));
}
