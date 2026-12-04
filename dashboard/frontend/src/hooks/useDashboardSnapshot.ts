import { useEffect, useState } from "react";
import type { Snapshot } from "../interfaces/snapshot";
import { clearHistory, loadDashboard } from "../services/dashboard";

/** Snapshot que muestra el dashboard: carga inicial, reemplazo y borrado del historial. */
export function useDashboardSnapshot() {
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [remoteOnly, setRemoteOnly] = useState(false);
  const [clearing, setClearing] = useState(false);

  useEffect(() => {
    loadDashboard()
      .then((data) => {
        if (data.remoteOnly) setRemoteOnly(true);
        if (data.snapshot) setSnapshot(data.snapshot);
      })
      .catch((reason: Error) => setError(reason.message))
      .finally(() => setLoading(false));
  }, []);

  /** Muestra el snapshot de un análisis remoto recién terminado. */
  function showRemoteSnapshot(next: Snapshot) {
    setSnapshot(next);
    setRemoteOnly(false);
  }

  /** Borra el historial local. Devuelve true si se borró. */
  async function clear(): Promise<boolean> {
    setClearing(true);
    try {
      await clearHistory();
      setSnapshot(null);
      setRemoteOnly(false);
      setError(null);
      return true;
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : "No se pudo limpiar el historial",
      );
      return false;
    } finally {
      setClearing(false);
    }
  }

  return {
    snapshot,
    setSnapshot,
    loading,
    error,
    remoteOnly,
    clearing,
    showRemoteSnapshot,
    clear,
  };
}
