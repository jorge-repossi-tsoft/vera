import type { SectionKey } from "../../interfaces/navigation";
import type { Metric, Snapshot } from "../../interfaces/snapshot";
import { MetricCard } from "../common/MetricCard";
import { RiskBar } from "../common/RiskBar";
import { Status } from "../common/Status";
import { Tag } from "../common/Tag";
import { ActionCenter } from "./ActionCenter";
import { AISummaryPanel } from "./AISummaryPanel";

export function Home({
  snapshot,
  metrics,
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
  metrics: Record<string, Metric | undefined>;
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
  const attentionRows = [...snapshot.quality, ...snapshot.usability].slice(
    0,
    3,
  );
  return (
    <>
      <section className="hero">
        <div>
          <p className="eyebrow">DIAGNÓSTICO · {snapshot.run.run_id}</p>
          <h1>{snapshot.home.headline}</h1>
          <p className="hero-copy">{snapshot.home.subtitle}</p>
        </div>
        <div className="hero-stamp">
          <span>PROYECTO</span>
          <strong>{snapshot.run.project_name ?? "Proyecto local"}</strong>
          <small>
            {snapshot.meta.stack?.primary ?? "stack no detectado"} · solo fuente
          </small>
        </div>
      </section>
      <section className="metric-grid" aria-label="Métricas principales">
        <MetricCard
          label="Bugs confirmados"
          metric={metrics.confirmed}
          tone="red"
          link="bugs"
          onSelect={onSelect}
        />
        <MetricCard
          label="Hallazgos de seguridad"
          metric={metrics.security}
          tone="blue"
          link="security"
          onSelect={onSelect}
        />
        <MetricCard
          label="Reproducción"
          metric={metrics.reproduction}
          tone="green"
          link="broken_functionality"
          onSelect={onSelect}
        />
        <MetricCard
          label="Mejoras propuestas"
          metric={metrics.improvement}
          tone="amber"
          link="improvements"
          onSelect={onSelect}
        />
      </section>
      <ActionCenter
        snapshot={snapshot}
        onSelect={onSelect}
        onOpen={onOpen}
        onRunCheck={onRunCheck}
        onPrepareCheck={onPrepareCheck}
        onRunRuntime={onRunRuntime}
        onPrepareRuntime={onPrepareRuntime}
        onRunBenchmark={onRunBenchmark}
        runningCheck={runningCheck}
        preparingCheck={preparingCheck}
        runningRuntime={runningRuntime}
        preparingRuntime={preparingRuntime}
        runningBenchmark={runningBenchmark}
      />
      <div className="home-grid">
        <section className="panel evidence-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">LECTURA RÁPIDA</p>
              <h2>Lo que sabemos ahora</h2>
            </div>
            <span className="panel-index">01 / 03</span>
          </div>
          <div className="fact-list">
            {snapshot.home.facts.map((fact, index) => (
              <button
                className="fact-row"
                key={fact}
                onClick={() =>
                  onSelect(
                    index === 0
                      ? "quality"
                      : index === 1
                        ? "scalability"
                        : "improvements",
                  )
                }
              >
                <span className={`fact-number n${index}`}>0{index + 1}</span>
                <span>{fact}</span>
                <b>→</b>
              </button>
            ))}
          </div>
          <div className="callout">
            <span className="callout-mark">i</span>
            <div>
              <strong>La evidencia manda</strong>
              <p>
                Cada cifra lleva origen, fórmula y período. Los candidatos
                heurísticos no se presentan como bugs confirmados.
              </p>
            </div>
          </div>
        </section>
        <section className="panel risk-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">ESTADO DE EVALUACIÓN</p>
              <h2>Qué requiere atención</h2>
            </div>
            <span className="signal">cobertura parcial</span>
          </div>
          <div className="risk-bars">
            <RiskBar
              label="Bugs confirmados"
              value={snapshot.bugs.length}
              max={4}
              color="red"
            />
            <RiskBar
              label="Calidad / deuda"
              value={snapshot.quality.length}
              max={Math.max(4, snapshot.quality.length)}
              color="amber"
            />
            <RiskBar
              label="Usabilidad"
              value={snapshot.usability.length}
              max={Math.max(4, snapshot.usability.length)}
              color="blue"
            />
          </div>
          <p className="small-note">
            Los bugs muestran confirmados; calidad y usabilidad muestran
            candidatos que necesitan revisión.
          </p>
        </section>
      </div>
      <AISummaryPanel ai={snapshot.ai} />
      <section className="lower-grid">
        <section className="panel table-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">PRIMERA REVISIÓN</p>
              <h2>Hallazgos que requieren atención</h2>
            </div>
            <button className="text-button" onClick={() => onSelect("quality")}>
              Ver calidad →
            </button>
          </div>
          <table>
            <thead>
              <tr>
                <th>Hallazgo</th>
                <th>Categoría</th>
                <th>Estado</th>
                <th>Origen</th>
              </tr>
            </thead>
            <tbody>
              {attentionRows.length ? (
                attentionRows.map((finding) => (
                  <tr key={String(finding.finding_id ?? finding.id)}>
                    <td>
                      <strong>
                        {String(
                          finding.finding_id ?? finding.id ?? "CANDIDATE",
                        )}
                      </strong>
                      <span>{String(finding.title ?? "Hallazgo")}</span>
                    </td>
                    <td>
                      <Tag value={String(finding.category ?? "quality")} />
                    </td>
                    <td>
                      <Status value={String(finding.status ?? "candidate")} />
                    </td>
                    <td className="mono">
                      {String(finding.file ?? "sin archivo")}:
                      {String(finding.line ?? "?")}
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan={4} className="empty-table">
                    No hay candidatos de calidad o usabilidad en esta corrida.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </section>
        <section className="panel limits-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">LÍMITES DECLARADOS</p>
              <h2>Lo que todavía no sabemos</h2>
            </div>
          </div>
          <ul className="limit-list">
            {snapshot.run.limitations.slice(0, 4).map((limit) => (
              <li key={limit}>
                <span>—</span>
                {limit}
              </li>
            ))}
          </ul>
        </section>
      </section>
    </>
  );
}
