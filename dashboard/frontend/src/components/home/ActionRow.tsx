export function ActionRow({
  title,
  description,
  count,
  actionLabel,
  disabled,
  onAction,
  onView,
  viewLabel,
}: {
  title: string;
  description: string;
  count: number;
  actionLabel: string;
  disabled?: boolean;
  onAction: () => void;
  onView: () => void;
  viewLabel: string;
}) {
  return (
    <article className="action-row">
      <div className="action-row-count">{count}</div>
      <div className="action-row-copy">
        <h3>{title}</h3>
        <p>{description}</p>
      </div>
      <div className="action-row-buttons">
        <button className="primary-button" disabled={disabled} onClick={onAction}>
          {actionLabel}
        </button>
        <button className="ghost-button" onClick={onView}>
          {viewLabel}
        </button>
      </div>
    </article>
  );
}
