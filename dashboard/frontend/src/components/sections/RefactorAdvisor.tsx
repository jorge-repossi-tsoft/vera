export function RefactorAdvisor({ advisor }: { advisor: Record<string, unknown> }) {
  const candidates = Array.isArray(advisor.candidate_files)
    ? (advisor.candidate_files as Record<string, unknown>[])
    : [];
  const example =
    advisor.example && typeof advisor.example === "object"
      ? (advisor.example as Record<string, unknown>)
      : {};
  const plan = Array.isArray(advisor.plan) ? advisor.plan : [];
  return (
    <section className="refactor-advisor detail-block">
      <span>Cómo separar este archivo</span>
      <h3>{String(advisor.summary ?? "Propuesta de refactorización")}</h3>
      <p>{String(advisor.separation_criterion ?? "")}</p>
      {candidates.length ? (
        <>
          <strong>Archivos candidatos</strong>
          <ul>
            {candidates.map((item) => (
              <li key={String(item.path)}>
                <code>{String(item.path)}</code> — {String(item.responsibility)}
              </li>
            ))}
          </ul>
        </>
      ) : null}
      {plan.length ? (
        <>
          <strong>Plan sugerido</strong>
          <ol>
            {plan.map((item) => (
              <li key={String(item)}>{String(item)}</li>
            ))}
          </ol>
        </>
      ) : null}
      {example.snippet ? (
        <>
          <strong>Ejemplo ilustrativo</strong>
          <pre>{String(example.snippet)}</pre>
          <small>
            {String(example.disclaimer ?? "No aplicado ni verificado.")}
          </small>
        </>
      ) : null}
    </section>
  );
}
