"""Compatibilidad pública de VERA para el paquete externo ``jira-sync``.

Los símbolos históricos se mantienen disponibles durante la migración para no
romper imports existentes. La entrada de ejecución (`main`) delega al paquete
instalable; el motor histórico ya no se usa por el CLI.
"""

from plugins.jira_sync import sync as _legacy
from plugins.jira_sync.sync import *  # noqa: F401,F403
from .external import main


def sync_once(*args, **kwargs):
    """Preserve monkeypatchable legacy module paths during migration."""

    for name in ("TASKS_FILE", "PROGRESS_FILE", "STATE_FILE", "RUNTIME_DIR", "LOG_FILE"):
        if name in globals():
            setattr(_legacy, name, globals()[name])
    return _legacy.sync_once(*args, **kwargs)

if __name__ == "__main__":
    raise SystemExit(main())
