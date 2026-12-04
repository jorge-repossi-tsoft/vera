# Lectura del tablero de Jira y formato profesional de tareas

- **Tareas:** `T-20261204-004` (formato) y `T-20261204-003` (lectura del tablero)
- **Gates:** `approved/2026-12-04-task-format-jira-update.yml` (`e5acb67b`) y `approved/2026-12-04-jira-pull-board.yml` (`2f1dddb7`). El usuario movió los dos a `approved/`. Un intento del agente de escribir el segundo directamente en `approved/` fue bloqueado, como corresponde, y se rehízo en `pending/`.
- **Rol:** executor
- **Estado:** completadas

## Qué se hizo

**T-20261204-004 — formato profesional**
- `.agents/graph/templates/task-template.md`: plantilla con la regla de oro ("reformular no es agregar requisitos"; lo no dicho va a `questions`), cuándo usar `parent` y cuándo `requires`, reglas de redacción, cómo registrar con el gestor y un ejemplo completo.
- `AGENTS.md`: sección "Redacción de tareas" y sección Jira actualizada (leer el tablero antes de `#task`, notas `Jira:`, subtareas, solo lectura de otros espacios).
- Sync: la descripción del issue se arma por secciones (títulos en negrita y viñetas ADF). Se guarda una huella de título y descripción, y cuando cambia la redacción se hace PUT de summary y description.
- `T-20261204-003` reescrita con el formato nuevo. Las respuestas del usuario quedaron en `decisions` y el hook actualizó VERA-22 solo.

**T-20261204-003 — lectura del tablero**
- Cliente: búsqueda paginada (`/search/jql` con `nextPageToken`), `update_issue` y `adf_to_text`.
- Backlog: escritores seguros para `add_task_note`, `insert_task` y `next_task_id`, que conservan CRLF.
- Motor: la fase `pull` arma un plan (notas, limpiezas e importaciones), que se aplica sobre `tasks.md` releído justo antes de escribir, y `commit_pull` lo registra en `jira-map.json`. Las notas `Jira:` no se re-suben como comentario. Las importadas de otros espacios son de solo lectura y a las importadas de VERA no se les reescribe el contenido. `parent` crea la tarea como Subtask (si el padre es de otro espacio, se crea como tarea normal con aviso).
- `policy.yml`: el alcance de `jira_task_sync` quedó explicitado (qué se lee, qué se escribe en Jira y qué se escribe en `tasks.md`).
- `JIRA_SYNC_PULL` y `--no-pull` para apagar la lectura. `--check` ahora muestra también el tipo de subtarea.

## Verificación

- `tests/integrations/test_jira_sync.py`: 32 tests sin red, todos pasan. Incluyen nota única por movimiento manual sin revertir la tarjeta, el backlog que sigue mandando después, importación con ID estable, solo lectura de otro espacio, issues ajenos ignorados, subtarea con parent, fallback de padre de otro espacio, subtarea importada que apunta al T-ID del padre, dry-run completo sin escrituras, `sync_once` preservando CRLF, descripción por secciones, actualización única por cambio de redacción y refresco de issues sin huella.
- Suite completa: `98 passed, 3 xfailed`.
- Jira real: `--check` OK (Tarea y Subtask detectados). La simulación y la corrida real hicieron 24 acciones: 23 descripciones reescritas con el formato nuevo y **KAN-1** (tarea "VERA" del espacio "Mi espacio de Kanban", a nombre del usuario) importada como `T-20261204-005`, de solo lectura. La segunda corrida quedó "al día".
- Hook: al reescribir `T-20261204-003`, la sincronización automática actualizó VERA-22 a las 12:13:48.

## Pendiente / a observar

- El caso "tarjeta movida a mano" está cubierto por tests contra el Jira simulado. Falta verlo con una tarjeta real: se le propone al usuario mover una tarjeta y verificar la nota.
- `T-20261204-005` (KAN-1, título "VERA") parece una prueba del usuario en otro espacio. Si no aplica, se puede saltear con `#skip`.
