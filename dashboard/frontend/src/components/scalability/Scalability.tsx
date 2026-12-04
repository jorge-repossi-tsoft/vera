import type { Snapshot } from "../../interfaces/snapshot";
import { BenchmarkEvidence } from "../benchmark/BenchmarkEvidence";
import { BenchmarkSummary } from "../benchmark/BenchmarkSummary";
import { Stat } from "../common/Stat";
import { Tag } from "../common/Tag";

export function Scalability({
  data,
  benchmarks,
  onRunBenchmark,
  runningBenchmark,
}: {
  data: Snapshot["scalability"];
  benchmarks: Record<string, unknown>[];
  onRunBenchmark: (row: Record<string, unknown>) => void;
  runningBenchmark: string | null;
}) {
  const max = Math.max(
    ...data.benchmark.results.map((item) => item.median_ms),
    0.001,
  );
  const hotspots = (
    Array.isArray(data.static.hotspots) ? data.static.hotspots : []
  ) as Record<string, unknown>[];
  const unresolved = (
    Array.isArray(data.static.unresolved_imports)
      ? data.static.unresolved_imports
      : []
  ) as string[];
  return (
    <section className="section-view">
      <div className="section-intro">
        <div>
          <p className="eyebrow">EXPLORAR / ESCALABILIDAD</p>
          <h1>
            <span className="section-icon">↗</span>Escalabilidad estructural y
            rendimiento
          </h1>
          <p>
            La estructura se observa siempre; el rendimiento solo se considera
            medido cuando VERA ejecuta un benchmark real del proyecto.
          </p>
        </div>
        <div className="section-count">
          <strong>
            {String(data.static.source_files ?? data.static.python_files ?? 0)}
          </strong>
          <span>archivos fuente</span>
        </div>
      </div>
      <BenchmarkSummary
        benchmarks={benchmarks}
        onRunBenchmark={onRunBenchmark}
        runningBenchmark={runningBenchmark}
      />
      <div className="scale-grid">
        <div className="panel scale-card">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">BENCHMARK DE WORKLOAD</p>
              <h2>
                {data.benchmark.results.length
                  ? "Medición ejecutada"
                  : benchmarks.length
                    ? "Detectado, pendiente de ejecutar"
                    : "No configurado"}
              </h2>
            </div>
            <Tag
              value={
                data.benchmark.status ??
                (benchmarks.length ? "detected_not_executed" : "not_configured")
              }
            />
          </div>
          <div className="chart">
            {data.benchmark.results.length ? (
              data.benchmark.results.map((item) => (
                <div className="bar-row" key={item.input_size}>
                  <span>{item.input_size} entradas</span>
                  <div className="bar-track">
                    <div
                      className="bar-fill"
                      style={{
                        width: `${Math.max(3, (item.median_ms / max) * 100)}%`,
                      }}
                    />
                  </div>
                  <strong>{item.median_ms.toFixed(4)} ms</strong>
                </div>
              ))
            ) : (
              <div className="empty-state compact">
                <span>—</span>
                <h2>No hay medición de workload</h2>
                <p>
                  VERA detectó la estructura, pero el proyecto no declara un
                  comando de carga.
                </p>
              </div>
            )}
          </div>
          <p className="small-note">{data.benchmark.interpretation}</p>
          <BenchmarkEvidence benchmark={data.benchmark} />
        </div>
        <div className="panel scale-card">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">ESTRUCTURA OBSERVADA</p>
              <h2>Huella del proyecto</h2>
            </div>
          </div>
          <div className="stat-list">
            <Stat
              label="Archivos fuente"
              value={data.static.source_files ?? data.static.python_files}
            />
            <Stat
              label="Líneas fuente"
              value={data.static.source_lines ?? data.static.non_empty_lines}
            />
            <Stat
              label="Funciones"
              value={data.static.functions ?? data.static.mapper_symbols}
            />
            <Stat label="Rutas" value={data.static.routes ?? 0} />
          </div>
        </div>
      </div>
      <div className="scale-detail-grid">
        <section className="panel detail-list">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">GRAFO DE DEPENDENCIAS</p>
              <h2>Hotspots por fan-in</h2>
            </div>
            <span className="signal">hecho estructural</span>
          </div>
          {hotspots.length ? (
            <ol>
              {hotspots.slice(0, 6).map((item) => (
                <li key={String(item.file)}>
                  <code>{String(item.file)}</code>
                  <strong>{String(item.count)} referencias</strong>
                </li>
              ))}
            </ol>
          ) : (
            <p className="small-note">
              No hay referencias internas suficientes para calcular hotspots.
            </p>
          )}
        </section>
        <section className="panel detail-list">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">IMPORTS NO RESUELTOS</p>
              <h2>Lo que requiere revisión</h2>
            </div>
          </div>
          {unresolved.length ? (
            <ul>
              {unresolved.slice(0, 8).map((item) => (
                <li key={item}>
                  <code>{item}</code>
                </li>
              ))}
            </ul>
          ) : (
            <p className="small-note">
              Todos los imports internos detectados pudieron resolverse.
            </p>
          )}
        </section>
      </div>
    </section>
  );
}
