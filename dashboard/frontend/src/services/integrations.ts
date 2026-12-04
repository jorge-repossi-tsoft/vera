import type {
  Branch,
  Project,
  Provider,
  RemoteAnalysis,
} from "../interfaces/remote";
import { type ApiPayload, postJson } from "./api";

/** Proveedores Git (GitHub, GitLab) y si tienen token configurado en el backend. */
export async function fetchProviders(): Promise<Provider[]> {
  const response = await fetch("/api/integrations/providers");
  const payload = await response.json();
  return (payload.providers ?? []) as Provider[];
}

/** Último análisis remoto guardado, o null si todavía no hay ninguno. */
export async function fetchSavedRemoteAnalysis(): Promise<RemoteAnalysis | null> {
  const response = await fetch("/api/remote-analysis");
  if (response.status === 404) return null;
  if (!response.ok) throw new Error("No se pudo leer el análisis remoto");
  return (await response.json()) as RemoteAnalysis;
}

export async function fetchProjects(
  provider: string,
  signal: AbortSignal,
): Promise<Project[]> {
  const response = await fetch(`/api/integrations/${provider}/projects`, {
    signal,
  });
  const payload = await response.json();
  if (!response.ok)
    throw new Error(payload.error ?? "No se pudieron listar los repositorios");
  return payload.projects as Project[];
}

export async function fetchBranches(
  provider: string,
  project: string,
  signal: AbortSignal,
): Promise<Branch[]> {
  const response = await fetch(
    `/api/integrations/${provider}/branches?project=${encodeURIComponent(project)}`,
    { signal },
  );
  const payload = await response.json();
  if (!response.ok)
    throw new Error(payload.error ?? "No se pudieron cargar las ramas");
  return payload.branches as Branch[];
}

export type RemoteAnalysisRequest = {
  provider: string;
  project: string;
  /** Vacío para analizar una sola rama. */
  base: string;
  head: string;
  project_name?: string;
};

/** Error de la API al analizar un repositorio remoto, con el contexto que devolvió. */
export class RemoteAnalysisError extends Error {
  context?: Record<string, string>;

  constructor(message: string, context?: Record<string, string>) {
    super(message);
    this.context = context;
  }
}

/** Descarga una copia temporal de la referencia y la analiza sin ejecutar código remoto. */
export async function analyzeRemote(
  request: RemoteAnalysisRequest,
): Promise<ApiPayload> {
  const response = await postJson("/api/integrations/analyze", request);
  const payload = await response.json();
  if (!response.ok)
    throw new RemoteAnalysisError(
      payload.error ?? "No se pudo analizar el repositorio remoto",
      payload.context,
    );
  return payload;
}
