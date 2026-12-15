# VERA Jira Sync

Paquete reusable para autenticar con Jira Cloud, crear y actualizar cards,
mantener mappings, transicionar estados, asignar responsables, publicar
comentarios y ejecutar backfills seguros.

El núcleo no depende de GRAPH. La integración GRAPH es opcional y se conecta
mediante `GraphMarkdownAdapter`, que usa `.agents/graph/sessions/tasks.md` como
fuente de tareas y `progress.md` como historial de conclusiones.

## Uso como paquete Python

Instalación desde este repositorio:

```powershell
py -3 -m pip install ./plugins/jira_sync
```

```python
from plugins.jira_sync import JiraPlugin, context_from_environment

plugin = JiraPlugin.from_environment(context=context_from_environment())
report = plugin.sync(dry_run=True, backfill=True)
for line in report.lines():
    print(line)
```

Para un proyecto que no usa GRAPH:

```env
JIRA_PROJECT_ROOT=C:\\Proyectos\\otro-proyecto
JIRA_BACKLOG_FORMAT=json
JIRA_BACKLOG_FILE=backlog/jira.json
JIRA_MAPPING_FILE=.jira/mapping.json
JIRA_RUNTIME_DIR=.jira/runtime
```

El modo JSON es el predeterminado del paquete. También se puede ejecutar sin
importar GRAPH:

```powershell
py -3 -m plugins.jira_sync --check
py -3 -m plugins.jira_sync --dry-run --backfill
py -3 -m plugins.jira_sync --task CARD-1
```

El JSON contiene una lista de tareas con `id`, `title`, `state`, `metadata`,
`notes` y opcionalmente `progress`. Otros formatos implementan
`BacklogAdapter`; otros proveedores implementan `CardProvider`.

## Uso desde GRAPH

Para usar `tasks.md` y `progress.md`, configurar explícitamente:

```env
JIRA_BACKLOG_FORMAT=graph
JIRA_BACKLOG_FILE=.agents/graph/sessions/tasks.md
JIRA_PROGRESS_FILE=.agents/graph/sessions/progress.md
```

En VERA se conserva el comando existente:

```powershell
py -3 -m integrations.jira --check
py -3 -m integrations.jira --dry-run --backfill
```

`integrations.jira` es una capa de compatibilidad fina que delega en este
paquete. No duplica el motor ni la autenticación.

## Seguridad

OAuth 2.0 es el mecanismo principal. API Token se conserva únicamente por
compatibilidad. Los access tokens viven en memoria y los refresh tokens se
leen de variables de entorno o `.env` ignorado por Git. Las validaciones de
esta extracción usan mocks y dry-run; no realizan escrituras remotas.
