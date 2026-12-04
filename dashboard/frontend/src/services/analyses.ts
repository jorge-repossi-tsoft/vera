import type { AnalysisJob, ProjectFile } from "../interfaces/analysis";
import { postJson } from "./api";

export type StartedAnalysis = { job_id: string };
export type UploadedProject = StartedAnalysis & { files: number };

/** Inicia el análisis de una ruta local que la API puede leer. */
export async function startPathAnalysis(
  projectPath: string,
  projectName: string,
): Promise<StartedAnalysis> {
  const response = await postJson("/api/analyses", {
    project_path: projectPath,
    project_name: projectName || undefined,
  });
  const payload = await response.json();
  if (!response.ok)
    throw new Error(payload.error ?? "No se pudo iniciar el análisis");
  return payload as StartedAnalysis;
}

/** Sube los archivos de una carpeta elegida en el navegador e inicia su análisis. */
export async function uploadProject(
  files: ProjectFile[],
  projectName: string,
): Promise<UploadedProject> {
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
  return payload as UploadedProject;
}

/** Estado actual de un análisis en curso. */
export async function fetchAnalysisJob(jobId: string): Promise<AnalysisJob> {
  const response = await fetch(`/api/analyses/${jobId}`);
  return (await response.json()) as AnalysisJob;
}
