import type { SectionKey } from "../../interfaces/navigation";
import type { Snapshot } from "../../interfaces/snapshot";
import { ActionRow } from "./ActionRow";

export function ActionCenter({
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
