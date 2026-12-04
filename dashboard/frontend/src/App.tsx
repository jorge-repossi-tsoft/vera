import { type ChangeEvent, useEffect, useMemo, useState } from "react";
import RemoteView from "./RemoteView";
import GuidedAnalyzeProjectDialog from "./AnalyzeProjectDialog";

type Metric = {
  id: string;
  label: string;
  value: number | null;
  unit: string;
  formula: string;
  source: string;
  period: string;
  denominator: number | null;
};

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
type AISummary = {
  mode: string;
  provider?: string;
  proposals?: number;
  dropped?: number;
  warnings?: string[];
  usage?: Record<string, number>;
  files_sent?: string[];
  dossier_tokens_estimate?: number;
};

type Snapshot = {
  run: {
    run_id: string;
    project_name?: string;
    source_root?: string;
    finished_at: string;
    duration_ms: number;
    limitations: string[];
  };
  metrics: Metric[];
  home: { headline: string; subtitle: string; facts: string[]; trend: string };
  errors: Record<string, unknown>[];
  broken_functionality: Record<string, unknown>[];
  bugs: Record<string, unknown>[];
  security: Record<string, unknown>[];
  security_coverage: Record<string, unknown>[];
  vulnerabilities: Record<string, unknown>[];
  quality: Record<string, unknown>[];
  usability: Record<string, unknown>[];
  scalability: {
    static: Record<string, unknown>;
    benchmark: {
      status?: string;
      measurement_quality?: string;
      command?: string | string[] | null;
      workload?: {
        kind?: string;
        name?: string | null;
        target?: string | null;
        declared?: boolean;
      };
      results: {
        input_size: number;
        median_ms: number;
        peak_memory_bytes: number;
      }[];
      observed_ratio_largest_to_smallest: number | null;
      throughput?: number | null;
      errors?: number | null;
      p50_ms?: number | null;
      p95_ms?: number | null;
      p99_ms?: number | null;
      memory_bytes?: number | null;
      interpretation: string;
      warnings?: string[];
      failure_classification?: string | null;
      next_action?: string | null;
      evidence?: Record<string, unknown>;
      comparison?: {
        status?: string;
        reason?: string;
        metrics?: Record<string, {
          baseline?: number;
          current?: number;
          delta?: number;
          variation_percent?: number | null;
        }>;
      };
      duration_ms?: number | null;
    };
  };
  benchmarks?: Record<string, unknown>[];
  improvements: Record<string, unknown>[];
  skills: Record<string, unknown>[];
  agents: Record<string, unknown>[];
  ai?: AISummary;
  checks: Record<string, unknown>[];
  runtime_services: Record<string, unknown>[];
  program_graph: Record<string, unknown>;
  evidence: Record<string, unknown>[];
  meta: {
    generated_at: string;
    stack?: { primary?: string };
    analysis_scope?: string[];
  };
};

type SectionKey =
  | "home"
  | "errors"
  | "broken_functionality"
  | "bugs"
  | "security"
  | "vulnerabilities"
  | "quality"
  | "usability"
  | "scalability"
  | "improvements"
  | "skills"
  | "agents"
  | "checks"
  | "runtime"
  | "evidence"
  | "remote";

const nav: { key: SectionKey; label: string; icon: string }[] = [
  { key: "home", label: "Home", icon: "⌂" },
  { key: "errors", label: "Errores", icon: "!" },
  { key: "broken_functionality", label: "Funcionalidades rotas", icon: "◈" },
  { key: "bugs", label: "Bugs", icon: "×" },
  { key: "security", label: "Seguridad", icon: "⌁" },
  { key: "vulnerabilities", label: "Vulnerabilidades", icon: "△" },
  { key: "quality", label: "Calidad de código", icon: "◌" },
  { key: "usability", label: "Usabilidad", icon: "⌁" },
  { key: "scalability", label: "Escalabilidad", icon: "↗" },
  { key: "improvements", label: "Mejoras", icon: "✦" },
  { key: "skills", label: "Capacidades de VERA", icon: "⌘" },
  { key: "agents", label: "Agentes de VERA", icon: "◎" },
  { key: "checks", label: "Verificaciones", icon: "✓" },
  { key: "runtime", label: "Runtime", icon: "▶" },
  { key: "evidence", label: "Evidencia y trazas", icon: "≡" },
  { key: "remote", label: "Repositorios remotos", icon: "⇄" },
];

const labels: Record<string, string> = {
  confirmed: "Confirmado",
  proposed: "Propuesta",
  observed: "Observada",
  registered: "Registrado",
  candidate: "Candidato",
  not_evaluated: "No evaluado",
  available_not_executed: "Disponible · no ejecutada",
  detected_not_executed: "Detectado · no ejecutado",
  detected_not_started: "Detectado · no iniciado",
  completed: "Medido",
  completed_without_metrics: "Terminó sin métricas",
  invalid_metrics: "Contrato inválido",
  completed_with_warnings: "Medido con advertencias",
  not_comparable: "No comparable",
  not_available: "Sin comparación",
  node_dependency_warning: "Advertencia de dependencias Node",
  blocked: "Bloqueado",
  rejected: "Bloqueado",
  suspected: "Sospechado",
  failed: "Falló",
  timeout: "Tiempo agotado",
  medium: "Medio",
  high: "Alto",
  low: "Bajo",
  security: "Seguridad",
  functional: "Funcional",
  "data-integrity": "Integridad de datos",
  reliability: "Confiabilidad",
  scalability: "Escalabilidad",
};

export default function App() {
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null);
  const [section, setSection] = useState<SectionKey>("home");
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [remoteOnly, setRemoteOnly] = useState(false);
  const [showAnalyze, setShowAnalyze] = useState(false);
  const [analysisStatus, setAnalysisStatus] = useState<string | null>(null);
  const [analysisJob, setAnalysisJob] = useState<AnalysisJob | null>(null);
  const [selectedRow, setSelectedRow] = useState<Record<
    string,
    unknown
  > | null>(null);
  const [runningCheck, setRunningCheck] = useState<string | null>(null);
  const [preparingCheck, setPreparingCheck] = useState<string | null>(null);
  const [runningRuntime, setRunningRuntime] = useState<string | null>(null);
  const [preparingRuntime, setPreparingRuntime] = useState<string | null>(null);
  const [runningBenchmark, setRunningBenchmark] = useState<string | null>(null);
  const [showExports, setShowExports] = useState(false);

  useEffect(() => {
    fetch("/api/dashboard")
      .then(async (response) => {
        if (response.status !== 404)
          return response.ok
            ? response.json()
            : Promise.reject(new Error("No se pudo abrir el dashboard"));
        const remoteResponse = await fetch("/api/remote-analysis");
        if (remoteResponse.ok) {
          setRemoteOnly(true);
          return remoteResponse.json();
        }
        return null;
      })
      .then((data: Snapshot | null) => {
        if (data) setSnapshot(data);
      })
      .catch((reason: Error) => setError(reason.message))
      .finally(() => setLoading(false));
  }, []);

  const active = nav.find((item) => item.key === section) ?? nav[0];
  const filteredRows = useMemo(() => {
    if (
      !snapshot ||
      section === "home" ||
      section === "scalability" ||
      section === "remote"
    )
      return [];
    if (section === "runtime") return snapshot.runtime_services ?? [];
    const rows = (snapshot[section] as Record<string, unknown>[]) ?? [];
    const needle = query.trim().toLowerCase();
    return needle
      ? rows.filter((row) => JSON.stringify(row).toLowerCase().includes(needle))
      : rows;
  }, [snapshot, section, query]);

  if (!snapshot && !error && !loading && !remoteOnly)
    return (
      <div className="boot-screen">
        <span className="boot-mark">V</span>
        <p className="eyebrow">DASHBOARD LIMPIO</p>
        <h1>Listo para analizar un proyecto</h1>
        <p>
          No hay ningún análisis almacenado todavía. Elegí una carpeta o indicá
          una ruta para comenzar.
        </p>
        <button
          className="primary-button"
          onClick={() => {
            setShowAnalyze(true);
            setAnalysisStatus(null);
            setAnalysisJob(null);
          }}
        >
          ＋ Analizar proyecto
        </button>
        {showAnalyze && (
          <GuidedAnalyzeProjectDialog
            status={analysisStatus}
            job={analysisJob}
            onClose={() => setShowAnalyze(false)}
            onSubmitPath={startAnalysis}
            onSubmitFiles={startUpload}
            onSubmitRemote={startRemoteAnalysis}
          />
        )}
      </div>
    );

  if (!snapshot && remoteOnly && !loading)
    return (
      <RemoteOnlyShell
        showAnalyze={showAnalyze}
        status={analysisStatus}
        job={analysisJob}
        onAnalyze={() => {
          setShowAnalyze(true);
          setAnalysisStatus(null);
          setAnalysisJob(null);
        }}
        onClose={() => setShowAnalyze(false)}
        onSubmitPath={startAnalysis}
        onSubmitFiles={startUpload}
        onSubmitRemote={startRemoteAnalysis}
      />
    );

  if (loading)
    return (
      <div className="boot-screen">
        <span className="boot-mark">V</span>
        <p>Abriendo evidencia local…</p>
      </div>
    );
  if (error || !snapshot)
    return (
      <div className="boot-screen">
        <span className="boot-mark warning">!</span>
        <h1>No se pudo abrir el dashboard</h1>
        <p>{error ?? "Sin datos"}</p>
        <p className="muted">
          Verifica que la API local esté escuchando en el puerto 8765.
        </p>
      </div>
    );

  const metric = (id: string) =>
    snapshot.metrics.find((item) => item.id === id);
  const confirmed = metric("confirmed_bugs");
  const security = metric("security_findings");
  const reproduction = metric("reproduction_rate");
  const improvement = metric("improvement_proposals");

  async function trackAnalysis(jobId: string) {
    let status = "queued";
    while (status === "queued" || status === "running") {
      await new Promise((resolve) => window.setTimeout(resolve, 500));
      const jobResponse = await fetch(`/api/analyses/${jobId}`);
      const job = (await jobResponse.json()) as AnalysisJob;
      setAnalysisJob(job);
      setAnalysisStatus(job.message ?? "Analizando en modo lectura…");
      status = job.status;
      if (status === "failed") throw new Error(job.error ?? "La corrida falló");
    }
  }

  async function startAnalysis(projectPath: string, projectName: string) {
    setAnalysisStatus("Enviando proyecto…");
    setAnalysisJob(null);
    try {
      const response = await fetch("/api/analyses", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project_path: projectPath,
          project_name: projectName || undefined,
        }),
      });
      const payload = await response.json();
      if (!response.ok)
        throw new Error(payload.error ?? "No se pudo iniciar el análisis");
      await trackAnalysis(payload.job_id);
      setAnalysisStatus("Corrida completada. Actualizando dashboard…");
      window.setTimeout(() => window.location.reload(), 500);
    } catch (reason) {
      setAnalysisStatus(
        reason instanceof Error ? reason.message : "Error desconocido",
      );
    }
  }

  async function startUpload(files: ProjectFile[], projectName: string) {
    setAnalysisStatus("Cargando archivos seleccionados…");
    setAnalysisJob(null);
    try {
      const form = new FormData();
      form.append("project_name", projectName);
      files.forEach((file) =>
        form.append("files", file, file.webkitRelativePath || file.name),
      );
      const response = await fetch("/api/analyses/upload", {
        method: "POST",
        body: form,
      });
      const payload = await response.json();
      if (!response.ok)
        throw new Error(payload.error ?? "No se pudo cargar el proyecto");
      setAnalysisStatus(`Se cargaron ${payload.files} archivos. Analizando…`);
      await trackAnalysis(payload.job_id);
      setAnalysisStatus("Corrida completada. Actualizando dashboard…");
      window.setTimeout(() => window.location.reload(), 500);
    } catch (reason) {
      setAnalysisStatus(
        reason instanceof Error ? reason.message : "Error desconocido",
      );
    }
  }

  async function startRemoteAnalysis(
    provider: string,
    project: string,
    base: string,
    head: string,
    projectName: string,
  ) {
    const startedAt = new Date().toISOString();
    setAnalysisStatus("Conectando con " + provider + "…");
    setAnalysisJob({
      job_id: "remote-" + Date.now(),
      status: "running",
      phase: "Conexión remota",
      progress: 10,
      completed: 1,
      total: 4,
      events: [
        {
          at: startedAt,
          phase: "Conexión remota",
          message: "Validando proveedor y referencias seleccionadas.",
        },
      ],
    });
    try {
      setAnalysisStatus("Descargando una copia temporal…");
      const response = await fetch("/api/integrations/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          provider,
          project,
          base,
          head,
          project_name: projectName || undefined,
        }),
      });
      const payload = await response.json();
      if (!response.ok) {
        const context = payload.context ?? { provider, project, base, head };
        throw new Error(
          `${payload.error ?? "No se pudo analizar el repositorio remoto"} · ${context.provider} · ${context.project} · ${context.base} → ${context.head}`,
        );
      }
      setSnapshot(payload as Snapshot);
      setRemoteOnly(false);
      const completedAt = new Date().toISOString();
      setAnalysisJob({
        job_id: payload.run?.run_id ?? "remote-completed",
        status: "completed",
        phase: "Completado",
        progress: 100,
        completed: 4,
        total: 4,
        events: [
          {
            at: completedAt,
            phase: "Completado",
            message:
              "Diff normalizado y hallazgos vinculados a los archivos modificados.",
          },
          {
            at: startedAt,
            phase: "Conexión remota",
            message: "Copia temporal descargada sin ejecutar código remoto.",
          },
        ],
      });
      setAnalysisStatus("Análisis remoto completado. Abriendo el diff…");
      window.setTimeout(() => {
        setShowAnalyze(false);
        setSection("remote");
      }, 600);
    } catch (reason) {
      setAnalysisStatus(
        reason instanceof Error
          ? reason.message
          : "No se pudo analizar el repositorio remoto",
      );
      setAnalysisJob((current) =>
        current
          ? {
              ...current,
              status: "failed",
              phase: "Error",
              error:
                reason instanceof Error ? reason.message : "Error desconocido",
              events: [
                ...(current.events ?? []),
                {
                  at: new Date().toISOString(),
                  phase: "Error",
                  message:
                    reason instanceof Error
                      ? reason.message
                      : "Error desconocido",
                  level: "error",
                },
              ],
            }
          : current,
      );
    }
  }

  async function runCheck(row: Record<string, unknown>) {
    const checkId = String(row.id ?? "");
    if (!checkId || !snapshot) return;
    setRunningCheck(checkId);
    try {
      const response = await fetch(
        `/api/analyses/${snapshot.run.run_id}/checks`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ check_id: checkId, confirm: true }),
        },
      );
      const payload = await readApiPayload(response);
      if (!response.ok)
        throw new Error(payload.error ?? "No se pudo ejecutar la verificación");
      setSelectedRow({ ...row, status: payload.status, result: payload });
      let refreshed = await fetch("/api/dashboard");
      if (!refreshed.ok) refreshed = await fetch("/api/remote-analysis");
      if (refreshed.ok) setSnapshot((await refreshed.json()) as Snapshot);
    } catch (reason) {
      setSelectedRow({
        ...row,
        status: "failed",
        result: {
          error: reason instanceof Error ? reason.message : "Error desconocido",
        },
      });
    } finally {
      setRunningCheck(null);
    }
  }

  async function prepareCheck(row: Record<string, unknown>) {
    const checkId = String(row.id ?? "");
    if (!checkId || !snapshot) return;
    setPreparingCheck(checkId);
    try {
      const response = await fetch(
        `/api/analyses/${snapshot.run.run_id}/checks/prepare`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ check_id: checkId, confirm: true }),
        },
      );
      const payload = await readApiPayload(response);
      if (!response.ok)
        throw new Error(payload.error ?? "No se pudieron preparar las dependencias");
      setSelectedRow({ ...row, status: payload.status, result: payload });
      let refreshed = await fetch("/api/dashboard");
      if (!refreshed.ok) refreshed = await fetch("/api/remote-analysis");
      if (refreshed.ok) setSnapshot((await refreshed.json()) as Snapshot);
    } catch (reason) {
      setSelectedRow({
        ...row,
        status: "failed",
        result: {
          error: reason instanceof Error ? reason.message : "Error desconocido",
        },
      });
    } finally {
      setPreparingCheck(null);
    }
  }

  async function clearAnalyses() {
    if (
      !window.confirm(
        "Se borrará el historial local de VERA. No se tocarán los proyectos analizados. ¿Continuar?",
      )
    )
      return;
    try {
      const response = await fetch("/api/analyses", {
        method: "DELETE",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ confirm: true }),
      });
      const payload = await response.json();
      if (!response.ok)
        throw new Error(payload.error ?? "No se pudo limpiar el historial");
      setSnapshot(null);
      setRemoteOnly(false);
      setSelectedRow(null);
      setShowAnalyze(false);
      setAnalysisStatus(null);
      setAnalysisJob(null);
      setShowExports(false);
      setError(null);
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : "No se pudo limpiar el historial",
      );
    }
  }

  async function runRuntime(row: Record<string, unknown>) {
    const serviceId = String(row.id ?? "");
    if (!serviceId || !snapshot) return;
    setRunningRuntime(serviceId);
    try {
      const response = await fetch(
        `/api/analyses/${snapshot.run.run_id}/runtime`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            service_id: serviceId,
            confirm: true,
            duration_seconds: 8,
          }),
        },
      );
      const payload = await readApiPayload(response);
      if (!response.ok)
        throw new Error(payload.error ?? "No se pudo ejecutar el runtime");
      setSelectedRow({ ...row, status: payload.status, result: payload });
      let refreshed = await fetch("/api/dashboard");
      if (!refreshed.ok) refreshed = await fetch("/api/remote-analysis");
      if (refreshed.ok) setSnapshot((await refreshed.json()) as Snapshot);
    } catch (reason) {
      setSelectedRow({
        ...row,
        status: "failed",
        result: {
          error: reason instanceof Error ? reason.message : "Error desconocido",
        },
      });
    } finally {
      setRunningRuntime(null);
    }
  }

  async function prepareRuntime(row: Record<string, unknown>) {
    const serviceId = String(row.id ?? "");
    if (!serviceId || !snapshot) return;
    setPreparingRuntime(serviceId);
    try {
      const response = await fetch(
        `/api/analyses/${snapshot.run.run_id}/runtime/prepare`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            service_id: serviceId,
            confirm: true,
            duration_seconds: 8,
          }),
        },
      );
      const payload = await readApiPayload(response);
      if (!response.ok)
        throw new Error(payload.error ?? "No se pudieron preparar las dependencias");
      setSelectedRow({ ...row, status: payload.status, result: payload });
      let refreshed = await fetch("/api/dashboard");
      if (!refreshed.ok) refreshed = await fetch("/api/remote-analysis");
      if (refreshed.ok) setSnapshot((await refreshed.json()) as Snapshot);
    } catch (reason) {
      setSelectedRow({
        ...row,
        status: "failed",
        result: {
          error: reason instanceof Error ? reason.message : "Error desconocido",
        },
      });
    } finally {
      setPreparingRuntime(null);
    }
  }

  async function runBenchmark(row: Record<string, unknown>) {
    const benchmarkId = String(row.id ?? "");
    if (!benchmarkId || !snapshot) return;
    setRunningBenchmark(benchmarkId);
    try {
      const response = await fetch(
        `/api/analyses/${snapshot.run.run_id}/benchmarks`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ benchmark_id: benchmarkId, confirm: true }),
        },
      );
      const payload = await readApiPayload(response);
      if (!response.ok)
        throw new Error(payload.error ?? "No se pudo ejecutar el benchmark");
      setSelectedRow({
        ...row,
        status: payload.measurement_status,
        result: payload,
      });
      let refreshed = await fetch("/api/dashboard");
      if (!refreshed.ok) refreshed = await fetch("/api/remote-analysis");
      if (refreshed.ok) setSnapshot((await refreshed.json()) as Snapshot);
    } catch (reason) {
      setSelectedRow({
        ...row,
        status: "failed",
        result: {
          error: reason instanceof Error ? reason.message : "Error desconocido",
        },
      });
    } finally {
      setRunningBenchmark(null);
    }
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">V</span>
          <div>
            <strong>VERA</strong>
            <small>control de evidencia</small>
          </div>
        </div>
        <div className="run-card">
          <span className="live-dot" /> <span>RUN ACTUAL</span>
          <strong>{snapshot.run.run_id.replace("analysis-", "")}</strong>
          <small>completada · {snapshot.run.duration_ms} ms</small>
        </div>
        <nav aria-label="Secciones del dashboard">
          <p className="nav-label">INVESTIGAR</p>
          {nav.map((item) => (
            <button
              key={item.key}
              className={`nav-item ${section === item.key ? "active" : ""}`}
              onClick={() => {
                setSection(item.key);
                setQuery("");
              }}
              aria-current={section === item.key ? "page" : undefined}
            >
              <span className="nav-icon">{item.icon}</span>
              {item.label}
              {item.key === "bugs" && <em>{snapshot.bugs.length}</em>}
            </button>
          ))}
        </nav>
        <div className="sidebar-footer">
          <span className="status-square" /> Local · solo lectura
          <br />
          <small>sin conexión externa</small>
        </div>
      </aside>
      <main className="main-content">
        <header className="topbar">
          <div className="breadcrumbs">
            <span>VERA</span>
            <b>/</b>
            <strong>{active.label}</strong>
          </div>
          <div className="top-actions">
            <span className="freshness">
              <i /> datos actualizados {formatDate(snapshot.meta.generated_at)}
            </span>
            <div className="export-wrap">
              <button
                className="ghost-button"
                aria-expanded={showExports}
                onClick={() => setShowExports((value) => !value)}
              >
                ↓ Informe
              </button>
              {showExports && (
                <div className="export-menu" role="menu">
                  <span>Descargar corrida actual</span>
                  <a
                    href={`/api/analyses/${snapshot.run.run_id}/export?format=json`}
                    download
                    role="menuitem"
                    onClick={() => setShowExports(false)}
                  >
                    JSON · datos completos
                  </a>
                  <a
                    href={`/api/analyses/${snapshot.run.run_id}/export?format=xml`}
                    download
                    role="menuitem"
                    onClick={() => setShowExports(false)}
                  >
                    XML · integración
                  </a>
                  <a
                    href={`/api/analyses/${snapshot.run.run_id}/export?format=md`}
                    download
                    role="menuitem"
                    onClick={() => setShowExports(false)}
                  >
                    Markdown · lectura humana
                  </a>
                </div>
              )}
            </div>
            <button className="danger-button" onClick={clearAnalyses}>
              Borrar análisis
            </button>
            <button
              className="primary-button"
              onClick={() => {
                setShowAnalyze(true);
                setAnalysisStatus(null);
              }}
            >
              ＋ Analizar proyecto
            </button>
            <button
              className="ghost-button"
              onClick={() => window.location.reload()}
            >
              ↻ Actualizar
            </button>
          </div>
        </header>
        <div className="content-wrap">
          {section === "remote" ? (
            <RemoteView />
          ) : section === "home" ? (
            <Home
              snapshot={snapshot}
              metrics={{ confirmed, security, reproduction, improvement }}
              onSelect={setSection}
              onOpen={setSelectedRow}
              onRunCheck={runCheck}
              onPrepareCheck={prepareCheck}
              onRunRuntime={runRuntime}
              onPrepareRuntime={prepareRuntime}
              onRunBenchmark={runBenchmark}
              runningCheck={runningCheck}
              preparingCheck={preparingCheck}
              runningRuntime={runningRuntime}
              preparingRuntime={preparingRuntime}
              runningBenchmark={runningBenchmark}
            />
          ) : section === "scalability" ? (
            <Scalability
              data={snapshot.scalability}
              benchmarks={snapshot.benchmarks ?? []}
              onRunBenchmark={runBenchmark}
              runningBenchmark={runningBenchmark}
            />
          ) : section === "security" ? (
            <SecurityView
              coverage={snapshot.security_coverage}
              findings={filteredRows}
              query={query}
              setQuery={setQuery}
              onOpen={setSelectedRow}
            />
          ) : (
            <SectionView
              title={active.label}
              icon={active.icon}
              rows={filteredRows}
              query={query}
              setQuery={setQuery}
              section={section}
              onOpen={setSelectedRow}
            />
          )}
        </div>
        {selectedRow && (
          <DetailDrawer
            row={selectedRow}
            onClose={() => setSelectedRow(null)}
            onRunCheck={runCheck}
            runningCheck={runningCheck}
            onPrepareCheck={prepareCheck}
            preparingCheck={preparingCheck}
            onRunRuntime={runRuntime}
            runningRuntime={runningRuntime}
            onPrepareRuntime={prepareRuntime}
            preparingRuntime={preparingRuntime}
          />
        )}
        {showAnalyze && (
          <GuidedAnalyzeProjectDialog
            status={analysisStatus}
            job={analysisJob}
            onClose={() => setShowAnalyze(false)}
            onSubmitPath={startAnalysis}
            onSubmitFiles={startUpload}
            onSubmitRemote={startRemoteAnalysis}
          />
        )}
      </main>
    </div>
  );
}

function RemoteOnlyShell({
  showAnalyze,
  status,
  job,
  onAnalyze,
  onClose,
  onSubmitPath,
  onSubmitFiles,
  onSubmitRemote,
}: {
  showAnalyze: boolean;
  status: string | null;
  job: AnalysisJob | null;
  onAnalyze: () => void;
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
}) {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">V</span>
          <div>
            <strong>VERA</strong>
            <small>control de evidencia</small>
          </div>
        </div>
        <div className="run-card">
          <span className="live-dot" /> <span>RUN REMOTO</span>
          <strong>lectura Git</strong>
          <small>solo lectura · sin cambios</small>
        </div>
        <nav aria-label="Secciones del dashboard">
          <p className="nav-label">INVESTIGAR</p>
          {nav.map((item) => (
            <button
              key={item.key}
              className={"nav-item " + (item.key === "remote" ? "active" : "")}
              disabled={item.key !== "remote"}
            >
              <span className="nav-icon">{item.icon}</span>
              {item.label}
            </button>
          ))}
        </nav>
        <div className="sidebar-footer">
          <span className="status-square" /> Remoto · solo lectura
          <br />
          <small>sin push ni merge</small>
        </div>
      </aside>
      <main className="main-content">
        <header className="topbar">
          <div className="breadcrumbs">
            <span>VERA</span>
            <b>/</b>
            <strong>Repositorios remotos</strong>
          </div>
          <div className="top-actions">
            <button className="primary-button" onClick={onAnalyze}>
              ＋ Analizar otro proyecto
            </button>
            <button
              className="ghost-button"
              onClick={() => window.location.reload()}
            >
              ↻ Actualizar
            </button>
          </div>
        </header>
        <div className="content-wrap">
          <RemoteView />
        </div>
        {showAnalyze && (
          <GuidedAnalyzeProjectDialog
            status={status}
            job={job}
            onClose={onClose}
            onSubmitPath={onSubmitPath}
            onSubmitFiles={onSubmitFiles}
            onSubmitRemote={onSubmitRemote}
          />
        )}
      </main>
    </div>
  );
}

function Home({
  snapshot,
  metrics,
  onSelect,
  onOpen,
  onRunCheck,
  onPrepareCheck,
  onRunRuntime,
  onPrepareRuntime,
  onRunBenchmark,
  runningCheck,
  preparingCheck,
  runningRuntime,
  preparingRuntime,
  runningBenchmark,
}: {
  snapshot: Snapshot;
  metrics: Record<string, Metric | undefined>;
  onSelect: (key: SectionKey) => void;
  onOpen: (row: Record<string, unknown>) => void;
  onRunCheck: (row: Record<string, unknown>) => void;
  onPrepareCheck: (row: Record<string, unknown>) => void;
  onRunRuntime: (row: Record<string, unknown>) => void;
  onPrepareRuntime: (row: Record<string, unknown>) => void;
  onRunBenchmark: (row: Record<string, unknown>) => void;
  runningCheck: string | null;
  preparingCheck: string | null;
  runningRuntime: string | null;
  preparingRuntime: string | null;
  runningBenchmark: string | null;
}) {
  const attentionRows = [...snapshot.quality, ...snapshot.usability].slice(
    0,
    3,
  );
  return (
    <>
      <section className="hero">
        <div>
          <p className="eyebrow">DIAGNÓSTICO · {snapshot.run.run_id}</p>
          <h1>{snapshot.home.headline}</h1>
          <p className="hero-copy">{snapshot.home.subtitle}</p>
        </div>
        <div className="hero-stamp">
          <span>PROYECTO</span>
          <strong>{snapshot.run.project_name ?? "Proyecto local"}</strong>
          <small>
            {snapshot.meta.stack?.primary ?? "stack no detectado"} · solo fuente
          </small>
        </div>
      </section>
      <section className="metric-grid" aria-label="Métricas principales">
        <MetricCard
          label="Bugs confirmados"
          metric={metrics.confirmed}
          tone="red"
          link="bugs"
          onSelect={onSelect}
        />
        <MetricCard
          label="Hallazgos de seguridad"
          metric={metrics.security}
          tone="blue"
          link="security"
          onSelect={onSelect}
        />
        <MetricCard
          label="Reproducción"
          metric={metrics.reproduction}
          tone="green"
          link="broken_functionality"
          onSelect={onSelect}
        />
        <MetricCard
          label="Mejoras propuestas"
          metric={metrics.improvement}
          tone="amber"
          link="improvements"
          onSelect={onSelect}
        />
      </section>
      <ActionCenter
        snapshot={snapshot}
        onSelect={onSelect}
        onOpen={onOpen}
        onRunCheck={onRunCheck}
        onPrepareCheck={onPrepareCheck}
        onRunRuntime={onRunRuntime}
        onPrepareRuntime={onPrepareRuntime}
        onRunBenchmark={onRunBenchmark}
        runningCheck={runningCheck}
        preparingCheck={preparingCheck}
        runningRuntime={runningRuntime}
        preparingRuntime={preparingRuntime}
        runningBenchmark={runningBenchmark}
      />
      <div className="home-grid">
        <section className="panel evidence-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">LECTURA RÁPIDA</p>
              <h2>Lo que sabemos ahora</h2>
            </div>
            <span className="panel-index">01 / 03</span>
          </div>
          <div className="fact-list">
            {snapshot.home.facts.map((fact, index) => (
              <button
                className="fact-row"
                key={fact}
                onClick={() =>
                  onSelect(
                    index === 0
                      ? "quality"
                      : index === 1
                        ? "scalability"
                        : "improvements",
                  )
                }
              >
                <span className={`fact-number n${index}`}>0{index + 1}</span>
                <span>{fact}</span>
                <b>→</b>
              </button>
            ))}
          </div>
          <div className="callout">
            <span className="callout-mark">i</span>
            <div>
              <strong>La evidencia manda</strong>
              <p>
                Cada cifra lleva origen, fórmula y período. Los candidatos
                heurísticos no se presentan como bugs confirmados.
              </p>
            </div>
          </div>
        </section>
        <section className="panel risk-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">ESTADO DE EVALUACIÓN</p>
              <h2>Qué requiere atención</h2>
            </div>
            <span className="signal">cobertura parcial</span>
          </div>
          <div className="risk-bars">
            <RiskBar
              label="Bugs confirmados"
              value={snapshot.bugs.length}
              max={4}
              color="red"
            />
            <RiskBar
              label="Calidad / deuda"
              value={snapshot.quality.length}
              max={Math.max(4, snapshot.quality.length)}
              color="amber"
            />
            <RiskBar
              label="Usabilidad"
              value={snapshot.usability.length}
              max={Math.max(4, snapshot.usability.length)}
              color="blue"
            />
          </div>
          <p className="small-note">
            Los bugs muestran confirmados; calidad y usabilidad muestran
            candidatos que necesitan revisión.
          </p>
        </section>
      </div>
      <AISummaryPanel ai={snapshot.ai} />
      <section className="lower-grid">
        <section className="panel table-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">PRIMERA REVISIÓN</p>
              <h2>Hallazgos que requieren atención</h2>
            </div>
            <button className="text-button" onClick={() => onSelect("quality")}>
              Ver calidad →
            </button>
          </div>
          <table>
            <thead>
              <tr>
                <th>Hallazgo</th>
                <th>Categoría</th>
                <th>Estado</th>
                <th>Origen</th>
              </tr>
            </thead>
            <tbody>
              {attentionRows.length ? (
                attentionRows.map((finding) => (
                  <tr key={String(finding.finding_id ?? finding.id)}>
                    <td>
                      <strong>
                        {String(
                          finding.finding_id ?? finding.id ?? "CANDIDATE",
                        )}
                      </strong>
                      <span>{String(finding.title ?? "Hallazgo")}</span>
                    </td>
                    <td>
                      <Tag value={String(finding.category ?? "quality")} />
                    </td>
                    <td>
                      <Status value={String(finding.status ?? "candidate")} />
                    </td>
                    <td className="mono">
                      {String(finding.file ?? "sin archivo")}:
                      {String(finding.line ?? "?")}
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan={4} className="empty-table">
                    No hay candidatos de calidad o usabilidad en esta corrida.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </section>
        <section className="panel limits-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">LÍMITES DECLARADOS</p>
              <h2>Lo que todavía no sabemos</h2>
            </div>
          </div>
          <ul className="limit-list">
            {snapshot.run.limitations.slice(0, 4).map((limit) => (
              <li key={limit}>
                <span>—</span>
                {limit}
              </li>
            ))}
          </ul>
        </section>
      </section>
    </>
  );
}

function ActionCenter({
  snapshot,
  onSelect,
  onOpen,
  onRunCheck,
  onPrepareCheck,
  onRunRuntime,
  onPrepareRuntime,
  onRunBenchmark,
  runningCheck,
  preparingCheck,
  runningRuntime,
  preparingRuntime,
  runningBenchmark,
}: {
  snapshot: Snapshot;
  onSelect: (key: SectionKey) => void;
  onOpen: (row: Record<string, unknown>) => void;
  onRunCheck: (row: Record<string, unknown>) => void;
  onPrepareCheck: (row: Record<string, unknown>) => void;
  onRunRuntime: (row: Record<string, unknown>) => void;
  onPrepareRuntime: (row: Record<string, unknown>) => void;
  onRunBenchmark: (row: Record<string, unknown>) => void;
  runningCheck: string | null;
  preparingCheck: string | null;
  runningRuntime: string | null;
  preparingRuntime: string | null;
  runningBenchmark: string | null;
}) {
  const pendingChecks = snapshot.checks.filter((row) => row.status === "detected_not_executed");
  const checksNeedPreparation = snapshot.checks.filter((row) => {
    const result = row.result;
    return Boolean(
      result &&
        typeof result === "object" &&
        (result as Record<string, unknown>).preparation_required === true,
    );
  });
  const pendingRuntime = snapshot.runtime_services.filter((row) => row.status === "detected_not_started");
  const runtimeNeedsPreparation = snapshot.runtime_services.filter((row) => {
    const result = row.result;
    return Boolean(
      result &&
        typeof result === "object" &&
        (result as Record<string, unknown>).preparation_required === true,
    );
  });
  const pendingBenchmarks = (snapshot.benchmarks ?? []).filter((row) => row.status === "detected_not_executed");
  const proposedImprovements = snapshot.improvements.filter((row) => row.status === "proposed");
  const candidates = [...snapshot.quality, ...snapshot.usability].filter((row) => row.status === "candidate");
  const total = pendingChecks.length + checksNeedPreparation.length + pendingRuntime.length + runtimeNeedsPreparation.length + pendingBenchmarks.length + proposedImprovements.length;

  return (
    <section className="panel action-center" aria-label="Acciones recomendadas por VERA">
      <div className="panel-heading">
        <div>
          <p className="eyebrow">SIGUIENTE PASO</p>
          <h2>Acciones que VERA puede ejecutar</h2>
        </div>
        <span className="signal">{total} disponibles</span>
      </div>
      <p className="action-center-intro">
        Las detecciones se convierten en verificaciones, mediciones o propuestas. Cada acción deja un resultado trazable y se ejecuta con autorización.
      </p>
      {total ? (
        <div className="action-list">
          {pendingChecks.length ? (
            <ActionRow
              title="Ejecutar verificaciones"
              description="Corre tests, lint, build o typecheck en una copia descartable. Un test fallido puede convertirse en bug reproducido."
              count={pendingChecks.length}
              actionLabel={runningCheck ? "Ejecutando..." : "Ejecutar ahora"}
              disabled={Boolean(runningCheck)}
              onAction={() => onRunCheck(pendingChecks[0])}
              onView={() => onSelect("checks")}
              viewLabel="Ver verificaciones"
            />
          ) : null}
          {checksNeedPreparation.length ? (
            <ActionRow
              title="Preparar dependencias y reintentar verificaciones"
              description="Instala las dependencias del proyecto en una copia temporal y vuelve a ejecutar build, lint o test para separar bloqueos de errores reales."
              count={checksNeedPreparation.length}
              actionLabel={preparingCheck ? "Preparando..." : "Preparar y ejecutar"}
              disabled={Boolean(preparingCheck)}
              onAction={() => onPrepareCheck(checksNeedPreparation[0])}
              onView={() => onSelect("checks")}
              viewLabel="Ver verificaciones"
            />
          ) : null}
          {pendingRuntime.length ? (
            <ActionRow
              title="Probar comportamiento runtime"
              description="Inicia el servicio detectado, espera su health check y registra si arranca, responde y puede detenerse."
              count={pendingRuntime.length}
              actionLabel={runningRuntime ? "Probando..." : "Probar ahora"}
              disabled={Boolean(runningRuntime)}
              onAction={() => onRunRuntime(pendingRuntime[0])}
              onView={() => onSelect("runtime")}
              viewLabel="Ver runtime"
            />
          ) : null}
          {runtimeNeedsPreparation.length ? (
            <ActionRow
              title="Preparar dependencias y reintentar runtime"
              description="Instala las dependencias Node en una copia temporal, sin modificar el repositorio original, y vuelve a comprobar si el servicio arranca."
              count={runtimeNeedsPreparation.length}
              actionLabel={preparingRuntime ? "Preparando..." : "Preparar y probar"}
              disabled={Boolean(preparingRuntime)}
              onAction={() => onPrepareRuntime(runtimeNeedsPreparation[0])}
              onView={() => onSelect("runtime")}
              viewLabel="Ver runtime"
            />
          ) : null}
          {pendingBenchmarks.length ? (
            <ActionRow
              title="Medir workload"
              description="Ejecuta el benchmark declarado y lee la línea VERA_BENCHMARK_JSON para medir tiempos, throughput y errores."
              count={pendingBenchmarks.length}
              actionLabel={runningBenchmark ? "Midiendo..." : "Medir ahora"}
              disabled={Boolean(runningBenchmark)}
              onAction={() => onRunBenchmark(pendingBenchmarks[0])}
              onView={() => onSelect("scalability")}
              viewLabel="Ver escalabilidad"
            />
          ) : null}
          {proposedImprovements.length ? (
            <ActionRow
              title="Revisar cambios sugeridos"
              description="Abre la evidencia, el plan y la verificación de cada mejora antes de aplicarla en el proyecto."
              count={proposedImprovements.length}
              actionLabel="Revisar ahora"
              onAction={() => onOpen(proposedImprovements[0])}
              onView={() => onSelect("improvements")}
              viewLabel="Ver mejoras"
            />
          ) : null}
        </div>
      ) : (
        <div className="action-empty">
          <strong>No hay acciones ejecutables todavía</strong>
          <p>
            {candidates.length
              ? `${candidates.length} candidatos requieren revisión humana en Calidad y Usabilidad.`
              : "El análisis no detectó tests, runtime, benchmarks ni propuestas pendientes en esta corrida."}
          </p>
          {candidates.length ? (
            <button className="ghost-button" onClick={() => onOpen(candidates[0])}>
              Abrir primer candidato
            </button>
          ) : null}
        </div>
      )}
    </section>
  );
}

function ActionRow({
  title,
  description,
  count,
  actionLabel,
  disabled,
  onAction,
  onView,
  viewLabel,
}: {
  title: string;
  description: string;
  count: number;
  actionLabel: string;
  disabled?: boolean;
  onAction: () => void;
  onView: () => void;
  viewLabel: string;
}) {
  return (
    <article className="action-row">
      <div className="action-row-count">{count}</div>
      <div className="action-row-copy">
        <h3>{title}</h3>
        <p>{description}</p>
      </div>
      <div className="action-row-buttons">
        <button className="primary-button" disabled={disabled} onClick={onAction}>
          {actionLabel}
        </button>
        <button className="ghost-button" onClick={onView}>
          {viewLabel}
        </button>
      </div>
    </article>
  );
}

function AISummaryPanel({ ai }: { ai?: AISummary }) {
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

function MetricCard({
  label,
  metric,
  tone,
  link,
  onSelect,
}: {
  label: string;
  metric?: Metric;
  tone: string;
  link: SectionKey;
  onSelect: (key: SectionKey) => void;
}) {
  return (
    <button className={`metric-card ${tone}`} onClick={() => onSelect(link)}>
      <span className="metric-label">{label}</span>
      <strong>
        {metric?.value ?? "—"}
        <small>{metric?.unit}</small>
      </strong>
      <span className="metric-source">
        {metric?.source ?? "sin datos"} <b>↗</b>
      </span>
    </button>
  );
}

function SectionView({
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

function SecurityView({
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

function RefactorAdvisor({ advisor }: { advisor: Record<string, unknown> }) {
  const candidates = Array.isArray(advisor.candidate_files)
    ? (advisor.candidate_files as Record<string, unknown>[])
    : [];
  const example =
    advisor.example && typeof advisor.example === "object"
      ? (advisor.example as Record<string, unknown>)
      : {};
  const plan = Array.isArray(advisor.plan) ? advisor.plan : [];
  return (
    <section className="refactor-advisor detail-block">
      <span>Cómo separar este archivo</span>
      <h3>{String(advisor.summary ?? "Propuesta de refactorización")}</h3>
      <p>{String(advisor.separation_criterion ?? "")}</p>
      {candidates.length ? (
        <>
          <strong>Archivos candidatos</strong>
          <ul>
            {candidates.map((item) => (
              <li key={String(item.path)}>
                <code>{String(item.path)}</code> — {String(item.responsibility)}
              </li>
            ))}
          </ul>
        </>
      ) : null}
      {plan.length ? (
        <>
          <strong>Plan sugerido</strong>
          <ol>
            {plan.map((item) => (
              <li key={String(item)}>{String(item)}</li>
            ))}
          </ol>
        </>
      ) : null}
      {example.snippet ? (
        <>
          <strong>Ejemplo ilustrativo</strong>
          <pre>{String(example.snippet)}</pre>
          <small>
            {String(example.disclaimer ?? "No aplicado ni verificado.")}
          </small>
        </>
      ) : null}
    </section>
  );
}

function DetailDrawer({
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

function BenchmarkSummary({
  benchmarks,
  onRunBenchmark,
  runningBenchmark,
}: {
  benchmarks: Record<string, unknown>[];
  onRunBenchmark: (row: Record<string, unknown>) => void;
  runningBenchmark: string | null;
}) {
  const statusText: Record<string, string> = {
    detected_not_executed: "Detectado · no ejecutado",
    completed: "Medido",
    completed_without_metrics: "Terminó sin métricas",
    invalid_metrics: "Contrato de métricas inválido",
    failed: "Falló la ejecución",
    timeout: "Tiempo agotado",
    blocked: "Bloqueado por politica",
    node_dependency_warning: "Advertencia de dependencias Node",
  };
  return (
    <section className="panel benchmark-summary">
      <div className="panel-heading">
        <div>
          <p className="eyebrow">ACCION DISPONIBLE</p>
          <h2>Benchmarks del proyecto</h2>
        </div>
        <span className="signal">copia aislada</span>
      </div>
      {benchmarks.length ? (
        <div className="benchmark-list">
          {benchmarks.map((benchmark) => {
            const id = String(benchmark.id ?? "");
            const status = String(benchmark.status ?? "detected_not_executed");
            const result = (
              benchmark.result && typeof benchmark.result === "object"
                ? benchmark.result
                : benchmark
            ) as Record<string, unknown>;
            const workload = (
              result.workload && typeof result.workload === "object"
                ? result.workload
                : {}
            ) as Record<string, unknown>;
            const quality = String(
              result.measurement_quality ?? benchmark.measurement_quality ?? "",
            );
            const warnings = Array.isArray(result.warnings)
              ? (result.warnings as unknown[]).map(String)
              : Array.isArray(benchmark.warnings)
                ? (benchmark.warnings as unknown[]).map(String)
                : [];
            const comparison = (
              result.comparison && typeof result.comparison === "object"
                ? result.comparison
                : benchmark.comparison && typeof benchmark.comparison === "object"
                  ? benchmark.comparison
                  : {}
            ) as Record<string, unknown>;
            const displayStatus =
              status === "completed" && quality === "warning"
                ? "completed_with_warnings"
                : status;
            const label = String(
              benchmark.name ?? benchmark.script ?? benchmark.entrypoint ?? id,
            );
            return (
              <article className="benchmark-item" key={id}>
                <div>
                  <strong>{label}</strong>
                  <code>
                    {String(
                      benchmark.script ??
                        benchmark.entrypoint ??
                        "comando local",
                    )}
                  </code>
                  <p>
                    {statusText[displayStatus] ?? status}
                    {workload.kind ? ` · workload ${String(workload.kind)}` : ""}
                  </p>
                  {workload.target ? (
                    <small>Objetivo: {String(workload.target)}</small>
                  ) : null}
                  {warnings.length ? (
                    <small className="benchmark-warning">
                      {warnings.join(" ")}
                    </small>
                  ) : null}
                  {comparison.status === "comparable" ? (
                    <small className="benchmark-comparison">
                      Comparación disponible con una corrida anterior.
                    </small>
                  ) : comparison.status === "not_comparable" ? (
                    <small className="benchmark-warning">
                      {String(comparison.reason ?? "Corrida no comparable.")}
                    </small>
                  ) : null}
                  {result.next_action ? (
                    <small>Próximo paso: {String(result.next_action)}</small>
                  ) : null}
                </div>
                {status === "detected_not_executed" ? (
                  <button
                    className="primary-button"
                    disabled={runningBenchmark === id}
                    onClick={() => onRunBenchmark(benchmark)}
                  >
                    {runningBenchmark === id
                      ? "Ejecutando..."
                      : "Ejecutar benchmark"}
                  </button>
                ) : (
                  <Tag value={displayStatus} />
                )}
              </article>
            );
          })}
        </div>
      ) : (
        <>
          <div className="empty-state compact">
            <span>—</span>
            <h2>No hay benchmark declarado</h2>
            <p>
              La estructura se puede medir, pero el rendimiento real requiere un
              comando o script de carga definido por el proyecto.
            </p>
          </div>
          <BenchmarkSetupGuide />
        </>
      )}
      <p className="small-note">
        VERA no inventa tiempos: solo muestra metricas emitidas por el benchmark
        con la linea VERA_BENCHMARK_JSON.
      </p>
    </section>
  );
}

function BenchmarkSetupGuide() {
  const [copied, setCopied] = useState<string | null>(null);
  const packageSnippet = `"scripts": {
  "benchmark": "node scripts/benchmark.js"
}`;
  const runnerSnippet = `const { performance } = require("node:perf_hooks")

function workload(size) {
  let total = 0
  for (let index = 0; index < size; index += 1) total += index
  return total
}

const results = [100, 1000, 5000].map((input_size) => {
  const started = performance.now()
  workload(input_size) // Reemplazá esto por el flujo real del proyecto
  return {
    input_size,
    median_ms: Number((performance.now() - started).toFixed(4)),
    peak_memory_bytes: process.memoryUsage().heapUsed,
  }
})

console.log("VERA_BENCHMARK_JSON " + JSON.stringify({
  workload_type: "synthetic",
  workload_name: "ejemplo de carga",
  target: "reemplazar por el flujo real del proyecto",
  inputs: [100, 1000, 5000],
  results,
  errors: 0,
}))`;

  async function copy(label: string, value: string) {
    await navigator.clipboard?.writeText(value);
    setCopied(label);
    window.setTimeout(
      () => setCopied((current) => (current === label ? null : current)),
      1600,
    );
  }

  return (
    <div className="benchmark-guide">
      <div className="benchmark-guide-heading">
        <div>
          <p className="eyebrow">CÓMO HABILITARLO</p>
          <h3>Agregar un benchmark al proyecto</h3>
          <p>
            VERA necesita un comando seguro, una línea de métricas y el tipo de
            workload para separar una medición sintética de un flujo real.
            Copiá cada bloque en la ubicación indicada.
          </p>
        </div>
        <span className="signal">2 archivos</span>
      </div>
      <div className="benchmark-code-grid">
        <div className="benchmark-code">
          <div>
            <span>
              <code>package.json</code>
            </span>
            <button
              className="ghost-button"
              onClick={() => copy("package", packageSnippet)}
            >
              {copied === "package" ? "Copiado" : "Copiar código"}
            </button>
          </div>
          <pre>{packageSnippet}</pre>
          <small>
            Integralo dentro de la sección existente <code>scripts</code>.
          </small>
        </div>
        <div className="benchmark-code">
          <div>
            <span>
              <code>scripts/benchmark.js</code>
            </span>
            <button
              className="ghost-button"
              onClick={() => copy("runner", runnerSnippet)}
            >
              {copied === "runner" ? "Copiado" : "Copiar código"}
            </button>
          </div>
          <pre>{runnerSnippet}</pre>
          <small>
            Reemplazá <code>workload</code> por la operación real que querés
            medir.
          </small>
        </div>
      </div>
    </div>
  );
}

function BenchmarkEvidence({
  benchmark,
}: {
  benchmark: Snapshot["scalability"]["benchmark"];
}) {
  const metrics = [
    ["throughput", benchmark.throughput],
    ["errores", benchmark.errors],
    ["p50", benchmark.p50_ms == null ? null : `${benchmark.p50_ms} ms`],
    ["p95", benchmark.p95_ms == null ? null : `${benchmark.p95_ms} ms`],
    ["p99", benchmark.p99_ms == null ? null : `${benchmark.p99_ms} ms`],
    ["memoria", benchmark.memory_bytes],
  ].filter(([, value]) => value !== null && value !== undefined);
  const comparison = benchmark.comparison;
  const evidence = benchmark.evidence ?? {};
  const command = Array.isArray(benchmark.command)
    ? benchmark.command.join(" ")
    : benchmark.command;
  return (
    <div className="benchmark-evidence">
      <div className="benchmark-evidence-grid">
        {metrics.map(([label, value]) => (
          <div key={String(label)}>
            <span>{String(label)}</span>
            <strong>{String(value)}</strong>
          </div>
        ))}
        {benchmark.duration_ms != null ? (
          <div>
            <span>duración</span>
            <strong>{benchmark.duration_ms} ms</strong>
          </div>
        ) : null}
      </div>
      <div className="benchmark-evidence-meta">
        <span>Fuente: {String(evidence.source ?? "ejecución aislada")}</span>
        <span>Archivo: {String(evidence.file ?? "no declarado")}</span>
        <span>Comando: {command ? String(command) : "no disponible"}</span>
      </div>
      {comparison?.status === "comparable" ? (
        <div className="benchmark-comparison-detail">
          <strong>Comparación con la corrida anterior</strong>
          {Object.entries(comparison.metrics ?? {}).map(([key, item]) => (
            <span key={key}>
              {key}: {String(item.baseline)} → {String(item.current)}
              {item.variation_percent == null
                ? " (variación no calculable)"
                : ` (${item.variation_percent > 0 ? "+" : ""}${item.variation_percent}%)`}
            </span>
          ))}
        </div>
      ) : null}
      {benchmark.failure_classification ? (
        <p className="benchmark-warning">
          Clasificación: {benchmark.failure_classification}
        </p>
      ) : null}
      {benchmark.next_action ? (
        <p className="benchmark-next-action">
          Próximo paso verificable: {benchmark.next_action}
        </p>
      ) : null}
    </div>
  );
}

function Scalability({
  data,
  benchmarks,
  onRunBenchmark,
  runningBenchmark,
}: {
  data: Snapshot["scalability"];
  benchmarks: Record<string, unknown>[];
  onRunBenchmark: (row: Record<string, unknown>) => void;
  runningBenchmark: string | null;
}) {
  const max = Math.max(
    ...data.benchmark.results.map((item) => item.median_ms),
    0.001,
  );
  const hotspots = (
    Array.isArray(data.static.hotspots) ? data.static.hotspots : []
  ) as Record<string, unknown>[];
  const unresolved = (
    Array.isArray(data.static.unresolved_imports)
      ? data.static.unresolved_imports
      : []
  ) as string[];
  return (
    <section className="section-view">
      <div className="section-intro">
        <div>
          <p className="eyebrow">EXPLORAR / ESCALABILIDAD</p>
          <h1>
            <span className="section-icon">↗</span>Escalabilidad estructural y
            rendimiento
          </h1>
          <p>
            La estructura se observa siempre; el rendimiento solo se considera
            medido cuando VERA ejecuta un benchmark real del proyecto.
          </p>
        </div>
        <div className="section-count">
          <strong>
            {String(data.static.source_files ?? data.static.python_files ?? 0)}
          </strong>
          <span>archivos fuente</span>
        </div>
      </div>
      <BenchmarkSummary
        benchmarks={benchmarks}
        onRunBenchmark={onRunBenchmark}
        runningBenchmark={runningBenchmark}
      />
      <div className="scale-grid">
        <div className="panel scale-card">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">BENCHMARK DE WORKLOAD</p>
              <h2>
                {data.benchmark.results.length
                  ? "Medición ejecutada"
                  : benchmarks.length
                    ? "Detectado, pendiente de ejecutar"
                    : "No configurado"}
              </h2>
            </div>
            <Tag
              value={
                data.benchmark.status ??
                (benchmarks.length ? "detected_not_executed" : "not_configured")
              }
            />
          </div>
          <div className="chart">
            {data.benchmark.results.length ? (
              data.benchmark.results.map((item) => (
                <div className="bar-row" key={item.input_size}>
                  <span>{item.input_size} entradas</span>
                  <div className="bar-track">
                    <div
                      className="bar-fill"
                      style={{
                        width: `${Math.max(3, (item.median_ms / max) * 100)}%`,
                      }}
                    />
                  </div>
                  <strong>{item.median_ms.toFixed(4)} ms</strong>
                </div>
              ))
            ) : (
              <div className="empty-state compact">
                <span>—</span>
                <h2>No hay medición de workload</h2>
                <p>
                  VERA detectó la estructura, pero el proyecto no declara un
                  comando de carga.
                </p>
              </div>
            )}
          </div>
          <p className="small-note">{data.benchmark.interpretation}</p>
          <BenchmarkEvidence benchmark={data.benchmark} />
        </div>
        <div className="panel scale-card">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">ESTRUCTURA OBSERVADA</p>
              <h2>Huella del proyecto</h2>
            </div>
          </div>
          <div className="stat-list">
            <Stat
              label="Archivos fuente"
              value={data.static.source_files ?? data.static.python_files}
            />
            <Stat
              label="Líneas fuente"
              value={data.static.source_lines ?? data.static.non_empty_lines}
            />
            <Stat
              label="Funciones"
              value={data.static.functions ?? data.static.mapper_symbols}
            />
            <Stat label="Rutas" value={data.static.routes ?? 0} />
          </div>
        </div>
      </div>
      <div className="scale-detail-grid">
        <section className="panel detail-list">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">GRAFO DE DEPENDENCIAS</p>
              <h2>Hotspots por fan-in</h2>
            </div>
            <span className="signal">hecho estructural</span>
          </div>
          {hotspots.length ? (
            <ol>
              {hotspots.slice(0, 6).map((item) => (
                <li key={String(item.file)}>
                  <code>{String(item.file)}</code>
                  <strong>{String(item.count)} referencias</strong>
                </li>
              ))}
            </ol>
          ) : (
            <p className="small-note">
              No hay referencias internas suficientes para calcular hotspots.
            </p>
          )}
        </section>
        <section className="panel detail-list">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">IMPORTS NO RESUELTOS</p>
              <h2>Lo que requiere revisión</h2>
            </div>
          </div>
          {unresolved.length ? (
            <ul>
              {unresolved.slice(0, 8).map((item) => (
                <li key={item}>
                  <code>{item}</code>
                </li>
              ))}
            </ul>
          ) : (
            <p className="small-note">
              Todos los imports internos detectados pudieron resolverse.
            </p>
          )}
        </section>
      </div>
    </section>
  );
}

function AnalyzeDialog({
  status,
  onClose,
  onSubmit,
}: {
  status: string | null;
  onClose: () => void;
  onSubmit: (path: string, name: string) => void;
}) {
  const [path, setPath] = useState("");
  const [name, setName] = useState("");
  const [submitted, setSubmitted] = useState(false);
  return (
    <div className="dialog-backdrop" role="presentation">
      <section
        className="dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="analyze-title"
      >
        <div className="dialog-top">
          <p className="eyebrow">NUEVA CORRIDA</p>
          <button
            className="close-button"
            onClick={onClose}
            aria-label="Cerrar"
          >
            ×
          </button>
        </div>
        <h2 id="analyze-title">Analizar proyecto</h2>
        <p className="dialog-copy">
          Indicá la carpeta local del proyecto. VERA la leerá en modo seguro y
          no ejecutará tests ni modificará archivos en esta primera corrida.
        </p>
        <label>
          Ruta del proyecto
          <input
            value={path}
            onChange={(event) => setPath(event.target.value)}
            placeholder="C:\Proyectos\MiProyecto"
            autoFocus
          />
        </label>
        <label>
          Nombre visible <span className="optional">opcional</span>
          <input
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="Mi proyecto"
          />
        </label>
        <div className="safe-note">
          <span>✓</span>
          <p>
            <strong>Modo lectura activo</strong>
            <br />
            Sin red · sin comandos arbitrarios · sin cambios en el proyecto
          </p>
        </div>
        {status && (
          <p
            className={`dialog-status ${status.includes("Error") || status.includes("falló") || status.includes("No se") ? "error" : ""}`}
          >
            {status}
          </p>
        )}
        <div className="dialog-actions">
          <button className="ghost-button" onClick={onClose}>
            Cancelar
          </button>
          <button
            className="primary-button"
            disabled={!path.trim() || submitted}
            onClick={() => {
              setSubmitted(true);
              onSubmit(path.trim(), name.trim());
            }}
          >
            Iniciar análisis
          </button>
        </div>
      </section>
    </div>
  );
}

function AnalyzeProjectDialog({
  status,
  job,
  onClose,
  onSubmitPath,
  onSubmitFiles,
}: {
  status: string | null;
  job: AnalysisJob | null;
  onClose: () => void;
  onSubmitPath: (path: string, name: string) => void;
  onSubmitFiles: (files: ProjectFile[], name: string) => void;
}) {
  const [path, setPath] = useState("");
  const [name, setName] = useState("");
  const [files, setFiles] = useState<ProjectFile[]>([]);
  const [selectedName, setSelectedName] = useState("");
  const [submitted, setSubmitted] = useState(false);
  const selectedProject = files.length > 0;
  function chooseFolder(event: ChangeEvent<HTMLInputElement>) {
    const picked = Array.from(event.target.files ?? []) as ProjectFile[];
    setFiles(picked);
    setPath("");
    const first = picked[0]?.webkitRelativePath?.split("/")[0] ?? "";
    setSelectedName(first);
    if (!name && first) setName(first);
  }
  return (
    <div className="dialog-backdrop" role="presentation">
      <section
        className="dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="analyze-title"
      >
        <div className="dialog-top">
          <p className="eyebrow">NUEVA CORRIDA</p>
          <button
            className="close-button"
            onClick={onClose}
            aria-label="Cerrar"
          >
            ×
          </button>
        </div>
        <h2 id="analyze-title">Analizar proyecto</h2>
        <p className="dialog-copy">
          Seleccioná una carpeta completa o indicá una ruta local. VERA
          analizará una copia en modo lectura y no modificará el proyecto
          original.
        </p>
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
              ? `${selectedName} · ${files.length} archivos`
              : "Elegí la carpeta raíz del proyecto"}
          </span>
        </div>
        {!selectedProject && (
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
        <label>
          Nombre visible <span className="optional">opcional</span>
          <input
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="Mi proyecto"
          />
        </label>
        <div className="safe-note">
          <span>✓</span>
          <p>
            <strong>Modo lectura activo</strong>
            <br />
            Se analiza el código propio; se excluyen dependencias, builds,
            historial y cachés.
          </p>
        </div>
        {job && <AnalysisProgress job={job} />}
        {status && (
          <p
            className={`dialog-status ${status.toLowerCase().includes("error") || status.toLowerCase().includes("falló") ? "error" : ""}`}
          >
            {status}
          </p>
        )}
        <div className="dialog-actions">
          <button className="ghost-button" onClick={onClose}>
            Cancelar
          </button>
          <button
            className="primary-button"
            disabled={(!path.trim() && !selectedProject) || submitted}
            onClick={() => {
              setSubmitted(true);
              selectedProject
                ? onSubmitFiles(files, name.trim() || selectedName)
                : onSubmitPath(path.trim(), name.trim());
            }}
          >
            Iniciar análisis
          </button>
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
        <span style={{ width: `${progress}%` }} />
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
            key={`${event.at}-${index}`}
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

function RiskBar({
  label,
  value,
  max,
  color,
}: {
  label: string;
  value: number;
  max: number;
  color: string;
}) {
  return (
    <div className="risk-row">
      <div>
        <span>{label}</span>
        <strong>{value}</strong>
      </div>
      <div className="risk-track">
        <span
          className={`risk-fill ${color}`}
          style={{ width: `${Math.min(100, (value / max) * 100)}%` }}
        />
      </div>
    </div>
  );
}
function Stat({ label, value }: { label: string; value: unknown }) {
  return (
    <div className="stat-item">
      <span>{label}</span>
      <strong>{value == null ? "—" : String(value)}</strong>
    </div>
  );
}
function Tag({ value }: { value: string }) {
  return <span className="tag">{labels[value] ?? value}</span>;
}
function Status({ value }: { value: string }) {
  return <span className={`status ${value}`}>{labels[value] ?? value}</span>;
}
async function readApiPayload(response: Response): Promise<Record<string, any>> {
  const body = await response.text();
  try {
    return JSON.parse(body) as Record<string, any>;
  } catch {
    throw new Error(
      response.ok
        ? "La API devolviÃ³ una respuesta invÃ¡lida."
        : `La API respondiÃ³ HTTP ${response.status} sin un error JSON.`,
    );
  }
}
function formatDate(value: string) {
  return new Intl.DateTimeFormat("es-AR", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}
function formatTime(value: string) {
  return new Intl.DateTimeFormat("es-AR", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  }).format(new Date(value));
}
