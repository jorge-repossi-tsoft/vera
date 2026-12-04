import type { Snapshot } from "../interfaces/snapshot";
import { sendJson } from "./api";

export type DashboardData = {
  snapshot: Snapshot | null;
  /** true cuando no hay corridas locales y se abrió el último análisis remoto. */
  remoteOnly: boolean;
};

/** Abre la última corrida local; si no hay ninguna, el último análisis remoto guardado. */
export async function loadDashboard(): Promise<DashboardData> {
  const response = await fetch("/api/dashboard");
  if (response.status !== 404) {
    if (!response.ok) throw new Error("No se pudo abrir el dashboard");
    return { snapshot: (await response.json()) as Snapshot | null, remoteOnly: false };
  }
  const remoteResponse = await fetch("/api/remote-analysis");
  if (remoteResponse.ok)
    return { snapshot: (await remoteResponse.json()) as Snapshot | null, remoteOnly: true };
  return { snapshot: null, remoteOnly: false };
}

/** Vuelve a leer el snapshot después de una acción: la corrida local o, si no hay, la remota. */
export async function refreshDashboard(): Promise<Snapshot | null> {
  let refreshed = await fetch("/api/dashboard");
  if (!refreshed.ok) refreshed = await fetch("/api/remote-analysis");
  return refreshed.ok ? ((await refreshed.json()) as Snapshot) : null;
}

/** Borra el historial local de VERA. No toca los proyectos analizados. */
export async function clearHistory(): Promise<void> {
  const response = await sendJson("DELETE", "/api/analyses", { confirm: true });
  const payload = await response.json();
  if (!response.ok)
    throw new Error(payload.error ?? "No se pudo limpiar el historial");
}
