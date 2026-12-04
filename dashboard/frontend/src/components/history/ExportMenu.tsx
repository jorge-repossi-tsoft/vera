import { useState } from "react";

/** Descarga de la corrida actual en JSON, XML o Markdown. */
export function ExportMenu({ runId }: { runId: string }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="export-wrap">
      <button
        className="ghost-button"
        aria-expanded={open}
        onClick={() => setOpen((value) => !value)}
      >
        ↓ Informe
      </button>
      {open && (
        <div className="export-menu" role="menu">
          <span>Descargar corrida actual</span>
          <a
            href={`/api/analyses/${runId}/export?format=json`}
            download
            role="menuitem"
            onClick={() => setOpen(false)}
          >
            JSON · datos completos
          </a>
          <a
            href={`/api/analyses/${runId}/export?format=xml`}
            download
            role="menuitem"
            onClick={() => setOpen(false)}
          >
            XML · integración
          </a>
          <a
            href={`/api/analyses/${runId}/export?format=md`}
            download
            role="menuitem"
            onClick={() => setOpen(false)}
          >
            Markdown · lectura humana
          </a>
        </div>
      )}
    </div>
  );
}
