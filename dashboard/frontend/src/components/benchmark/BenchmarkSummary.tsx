import { Tag } from "../common/Tag";
import { BenchmarkSetupGuide } from "./BenchmarkSetupGuide";

export function BenchmarkSummary({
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
