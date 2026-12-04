import { type ApiPayload, postJson, readApiPayload } from "./api";

/** Acciones opt-in sobre una corrida: se ejecutan con confirmación en una copia descartable. */
async function postRunAction(
  runId: string,
  action: string,
  body: Record<string, unknown>,
  fallbackError: string,
): Promise<ApiPayload> {
  const response = await postJson(`/api/analyses/${runId}/${action}`, body);
  const payload = await readApiPayload(response);
  if (!response.ok) throw new Error(payload.error ?? fallbackError);
  return payload;
}

export function runCheck(runId: string, checkId: string) {
  return postRunAction(
    runId,
    "checks",
    { check_id: checkId, confirm: true },
    "No se pudo ejecutar la verificación",
  );
}

export function prepareCheck(runId: string, checkId: string) {
  return postRunAction(
    runId,
    "checks/prepare",
    { check_id: checkId, confirm: true },
    "No se pudieron preparar las dependencias",
  );
}

export function runRuntime(runId: string, serviceId: string) {
  return postRunAction(
    runId,
    "runtime",
    { service_id: serviceId, confirm: true, duration_seconds: 8 },
    "No se pudo ejecutar el runtime",
  );
}

export function prepareRuntime(runId: string, serviceId: string) {
  return postRunAction(
    runId,
    "runtime/prepare",
    { service_id: serviceId, confirm: true, duration_seconds: 8 },
    "No se pudieron preparar las dependencias",
  );
}

export function runBenchmark(runId: string, benchmarkId: string) {
  return postRunAction(
    runId,
    "benchmarks",
    { benchmark_id: benchmarkId, confirm: true },
    "No se pudo ejecutar el benchmark",
  );
}
