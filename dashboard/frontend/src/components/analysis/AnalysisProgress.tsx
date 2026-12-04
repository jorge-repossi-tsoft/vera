import type { AnalysisJob } from "../../interfaces/analysis";
import { formatTime } from "../../utils/format";

export function AnalysisProgress({ job }: { job: AnalysisJob }) {
  const progress = Math.max(0, Math.min(100, job.progress ?? 0));
  const events = (job.events ?? []).slice(-6).reverse();
  return (
    <div className="analysis-progress" aria-live="polite">
      <div className="analysis-progress-head">
        <div>
          <span className="analysis-kicker">LECTURA EN VIVO</span>
          <strong>{job.phase ?? "Preparando"}</strong>
        </div>
        <b>{progress}%</b>
      </div>
      <div className="analysis-progress-track">
        <span style={{ width: progress + "%" }} />
      </div>
      <p className="analysis-progress-message">
        <i className="progress-pulse" />
        {job.message ?? "Preparando la lectura…"}
        {job.completed != null && job.total ? (
          <small>
            {job.completed}/{job.total} etapas
          </small>
        ) : null}
      </p>
      <ul className="analysis-log">
        {events.map((event, index) => (
          <li
            key={event.at + "-" + index}
            className={event.level === "error" ? "error" : ""}
          >
            <time>{formatTime(event.at)}</time>
            <span>{event.message}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
