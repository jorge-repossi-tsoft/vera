import { useState } from "react";
import type { AnalysisJob, ProjectFile } from "../interfaces/analysis";
import type { Snapshot } from "../interfaces/snapshot";
import {
  fetchAnalysisJob,
  startPathAnalysis,
  uploadProject,
} from "../services/analyses";
import { analyzeRemote, RemoteAnalysisError } from "../services/integrations";

type Options = {
  /** Recibe el snapshot de un análisis remoto apenas termina. */
  onRemoteSnapshot: (snapshot: Snapshot) => void;
  /** Se llama al cerrar el diálogo después de un análisis remoto, para abrir su diff. */
  onRemoteOpen: () => void;
};

/** Arma el mensaje del error remoto con lo que se pidió analizar (o el contexto que devolvió la API). */
function withRequestContext(
  error: RemoteAnalysisError,
  requested: Record<string, string>,
) {
  const context = error.context ?? requested;
  return new Error(
    `${error.message} · ${context.provider} · ${context.project} · ${context.base} → ${context.head}`,
  );
}

/** Diálogo de análisis: inicio por ruta, carga o repositorio remoto, y seguimiento del progreso. */
export function useAnalysisJob({ onRemoteSnapshot, onRemoteOpen }: Options) {
  const [showAnalyze, setShowAnalyze] = useState(false);
  const [analysisStatus, setAnalysisStatus] = useState<string | null>(null);
  const [analysisJob, setAnalysisJob] = useState<AnalysisJob | null>(null);

  function openAnalyze() {
    setShowAnalyze(true);
    setAnalysisStatus(null);
    setAnalysisJob(null);
  }

  function closeAnalyze() {
    setShowAnalyze(false);
  }

  function reset() {
    setShowAnalyze(false);
    setAnalysisStatus(null);
    setAnalysisJob(null);
  }

  async function trackAnalysis(jobId: string) {
    let status = "queued";
    while (status === "queued" || status === "running") {
      await new Promise((resolve) => window.setTimeout(resolve, 500));
      const job = await fetchAnalysisJob(jobId);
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
      const payload = await startPathAnalysis(projectPath, projectName);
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
      const payload = await uploadProject(files, projectName);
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
      const payload = await analyzeRemote({
        provider,
        project,
        base,
        head,
        project_name: projectName || undefined,
      });
      onRemoteSnapshot(payload as Snapshot);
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
        onRemoteOpen();
      }, 600);
    } catch (failure) {
      const reason =
        failure instanceof RemoteAnalysisError
          ? withRequestContext(failure, { provider, project, base, head })
          : failure;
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

  return {
    showAnalyze,
    analysisStatus,
    analysisJob,
    openAnalyze,
    closeAnalyze,
    reset,
    startAnalysis,
    startUpload,
    startRemoteAnalysis,
  };
}
