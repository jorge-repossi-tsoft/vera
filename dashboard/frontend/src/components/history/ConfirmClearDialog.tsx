import { useEffect } from "react";

export function ConfirmClearDialog({
  busy,
  onCancel,
  onConfirm,
}: {
  busy: boolean;
  onCancel: () => void;
  onConfirm: () => void;
}) {
  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape" && !busy) onCancel();
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [busy, onCancel]);
  return (
    <div className="dialog-backdrop" role="presentation">
      <section
        className="dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="clear-history-title"
        aria-describedby="clear-history-copy"
      >
        <div className="dialog-top">
          <p className="eyebrow">HISTORIAL LOCAL</p>
          <button
            className="close-button"
            onClick={onCancel}
            disabled={busy}
            aria-label="Cerrar"
          >
            ×
          </button>
        </div>
        <h2 id="clear-history-title">Borrar historial</h2>
        <p className="dialog-copy" id="clear-history-copy">
          Se borrará el historial local de VERA. No se tocarán los proyectos
          analizados. ¿Continuar?
        </p>
        <div className="dialog-actions">
          <button
            className="ghost-button"
            onClick={onCancel}
            disabled={busy}
            autoFocus
          >
            Cancelar
          </button>
          <button
            className="danger-button solid"
            onClick={onConfirm}
            disabled={busy}
          >
            {busy ? "Borrando…" : "Borrar historial"}
          </button>
        </div>
      </section>
    </div>
  );
}
