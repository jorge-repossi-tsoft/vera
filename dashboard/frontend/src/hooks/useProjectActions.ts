import { useState } from "react";
import type { Snapshot } from "../interfaces/snapshot";
import {
  prepareCheck,
  prepareRuntime,
  runBenchmark,
  runCheck,
  runRuntime,
} from "../services/actions";
import type { ApiPayload } from "../services/api";
import { refreshDashboard } from "../services/dashboard";

type Row = Record<string, unknown>;

type Options = {
  /** Corrida sobre la que se ejecutan las acciones. */
  runId: string | undefined;
  /** Recibe la fila con el resultado (o el error) para mostrarla en el detalle. */
  onResult: (row: Row) => void;
  /** Recibe el snapshot actualizado después de cada acción. */
  onSnapshot: (snapshot: Snapshot) => void;
};

/** Checks, runtime y benchmarks: ejecución o preparación de dependencias, con su estado en curso. */
export function useProjectActions({ runId, onResult, onSnapshot }: Options) {
  const [runningCheck, setRunningCheck] = useState<string | null>(null);
  const [preparingCheck, setPreparingCheck] = useState<string | null>(null);
  const [runningRuntime, setRunningRuntime] = useState<string | null>(null);
  const [preparingRuntime, setPreparingRuntime] = useState<string | null>(null);
  const [runningBenchmark, setRunningBenchmark] = useState<string | null>(null);

  async function execute(
    row: Row,
    setBusy: (id: string | null) => void,
    request: (runId: string, id: string) => Promise<ApiPayload>,
    statusOf: (payload: ApiPayload) => unknown,
  ) {
    const id = String(row.id ?? "");
    if (!id || !runId) return;
    setBusy(id);
    try {
      const payload = await request(runId, id);
      onResult({ ...row, status: statusOf(payload), result: payload });
      const refreshed = await refreshDashboard();
      if (refreshed) onSnapshot(refreshed);
    } catch (reason) {
      onResult({
        ...row,
        status: "failed",
        result: {
          error: reason instanceof Error ? reason.message : "Error desconocido",
        },
      });
    } finally {
      setBusy(null);
    }
  }

  const status = (payload: ApiPayload) => payload.status;

  return {
    runningCheck,
    preparingCheck,
    runningRuntime,
    preparingRuntime,
    runningBenchmark,
    runCheck: (row: Row) => execute(row, setRunningCheck, runCheck, status),
    prepareCheck: (row: Row) =>
      execute(row, setPreparingCheck, prepareCheck, status),
    runRuntime: (row: Row) =>
      execute(row, setRunningRuntime, runRuntime, status),
    prepareRuntime: (row: Row) =>
      execute(row, setPreparingRuntime, prepareRuntime, status),
    runBenchmark: (row: Row) =>
      execute(
        row,
        setRunningBenchmark,
        runBenchmark,
        (payload) => payload.measurement_status,
      ),
  };
}
