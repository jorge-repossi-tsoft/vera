import type { Snapshot } from "../../interfaces/snapshot";

export function BenchmarkEvidence({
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
