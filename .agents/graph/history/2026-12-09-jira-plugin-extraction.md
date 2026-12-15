# Extracción de Jira a plugin reutilizable

## Tarea

`T-20261209-001` — gate `680d512c-8ff9-4a03-bf47-ceb6c12f4a4c`.

## Resultado

- Se extrajo el motor, la configuración, el cliente Jira Cloud/OAuth, el parser del backlog y el CLI a `plugins/jira_sync/`.
- `integrations/jira/` conserva wrappers de compatibilidad para VERA; el hook y el comportamiento GRAPH existente no se duplican.
- El núcleo expone `JiraPlugin`, `BacklogAdapter`, `CardProvider` y `ProjectContext`.
- GRAPH es opcional mediante `GraphMarkdownAdapter`, con `tasks.md` como backlog y `progress.md` como fuente de comentarios de progreso.
- Se agregó `JsonBacklogAdapter` para proyectos sin GRAPH y un contrato de proveedor desacoplado para otros sistemas de tarjetas.
- Se agregó `pyproject.toml`, README, CLI independiente y tests de adaptadores y dry-run.

## Verificación

- `py -3 -m compileall -q plugins/jira_sync integrations/jira` — correcto.
- `py -3 -m pip wheel --no-deps --no-build-isolation .\plugins\jira_sync` — wheel `vera_jira_sync-0.1.0-py3-none-any.whl` generado.
- El wheel no contiene rutas `.agents/graph` ni una dependencia obligatoria de GRAPH.
- Smoke tests de Graph adapter, JSON adapter y dry-run con proveedor aislado — correctos.
- `py -3 -m plugins.jira_sync --check` — correcto contra `one-atlas-csoh.atlassian.net`, sin escrituras.
- `py -3 -m integrations.jira --dry-run --backfill --no-pull` — correcto, sin escrituras.
- La suite pytest completa no pudo ejecutarse porque los intérpretes Python disponibles no tienen `pytest` instalado; no se instaló una dependencia nueva durante esta tarea.

## Seguridad y límites

No se ejecutaron escrituras nuevas en Jira desde el plugin ni backfills reales. Las credenciales siguen fuera del paquete y la primera escritura usando el plugin continúa requiriendo una autorización específica.
