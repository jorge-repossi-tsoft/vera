import { type ChangeEvent, useState } from "react";
import { useRemoteIntegrations } from "../../hooks/useRemoteIntegrations";
import type { AnalysisJob, ProjectFile } from "../../interfaces/analysis";
import { AnalysisProgress } from "./AnalysisProgress";

type Origin = "local" | "path" | "remote";

export type AnalyzeProjectDialogProps = {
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

export function AnalyzeProjectDialog({
  status,
  job,
  onClose,
  onSubmitPath,
  onSubmitFiles,
  onSubmitRemote,
}: AnalyzeProjectDialogProps) {
  const [phase, setPhase] = useState<1 | 2 | 3>(1);
  const [origin, setOrigin] = useState<Origin | null>(null);
  const [path, setPath] = useState("");
  const [name, setName] = useState("");
  const [files, setFiles] = useState<ProjectFile[]>([]);
  const [selectedName, setSelectedName] = useState("");
  const [submitted, setSubmitted] = useState(false);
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
  } = useRemoteIntegrations({
    enabled: origin === "remote",
    resetSelectionOnProviderChange: true,
  });
  const selectedProject = files.length > 0;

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
              !loadingBranches,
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
                      disabled={!projects.length || loadingProjects}
                    >
                      <option value="">
                        {loadingProjects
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
                        disabled={loadingBranches || !branches.length}
                      >
                        <option value="">
                          {loadingBranches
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
                      disabled={loadingBranches || !branches.length}
                    >
                      <option value="">
                        {loadingBranches ? "Cargando ramas…" : "Elegí una rama"}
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
