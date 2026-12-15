"""Plugin reusable para sincronizar backlogs con proveedores de tarjetas.

El paquete no depende de GRAPH para su núcleo. La integración GRAPH de VERA
se expone mediante los adaptadores y la capa de compatibilidad de
``integrations.jira``.
"""

from .backlog import BacklogTask
from .config import JiraConfig
from .adapters import BacklogAdapter, CardProvider, GraphMarkdownAdapter, JsonBacklogAdapter, ProjectContext
from .plugin import JiraPlugin, context_from_environment
from .sync import JiraSync, SyncReport, SyncState

__all__ = [
    "BacklogAdapter",
    "BacklogTask",
    "CardProvider",
    "GraphMarkdownAdapter",
    "JiraConfig",
    "JiraPlugin",
    "JiraSync",
    "JsonBacklogAdapter",
    "ProjectContext",
    "SyncReport",
    "SyncState",
    "context_from_environment",
]
