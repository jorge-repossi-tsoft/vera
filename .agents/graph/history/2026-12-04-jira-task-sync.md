# Sincronización del backlog GRAPH con Jira

- **Tarea:** `T-20261204-002`
- **Gate:** `.agents/graph/gates/approved/2026-12-04-jira-task-sync.yml` (`deaa3c82`, severidad critical, aprobado por el usuario al moverlo a `approved/`)
- **Rol:** executor
- **Estado:** completada. El usuario revisó la simulación y eligió subir todo (`--backfill`). Se crearon VERA-1 a VERA-21 y el hook automático quedó verificado de punta a punta.

## Qué se hizo

- `integrations/jira/config.py`: lee `JIRA_*` del entorno o del `.env`. Normaliza la URL que se pega del navegador a `https://sitio.atlassian.net` y el token no aparece en `repr`.
- `integrations/jira/client.py`: cliente REST v3 con `urllib` (sin dependencias), con búsqueda `POST /search/jql`, creación, estado, transiciones, comentarios en ADF y labels. Los errores HTTP se traducen a mensajes en castellano y el token se reemplaza por `***` si Jira lo repite.
- `integrations/jira/backlog.py`: parser de `tasks.md` compatible con el gestor de template-ia (`graph-prompt.py`). Toma el ID estable, las secciones pendientes/en curso/completadas/salteadas, `- note:` y el motivo de `#skip`. Ignora las plantillas y fusiona IDs duplicados (hoy hay varios: T-20261202-004/005/006/008).
- `integrations/jira/sync.py`: motor idempotente y CLI (`py -3 -m integrations.jira`) con las opciones `--check`, `--dry-run`, `--backfill`, `--task` y `--quiet`. Guarda el mapeo en `.agents/graph/sessions/jira-map.json`, usa un lock en `.tmp/jira-sync/` y deja log en `logs/jira-sync.log`.
- `integrations/jira/hook.py`: hook PostToolUse que lanza la sincronización desacoplada solo cuando se toca `tasks.md` o `progress.md`. Siempre sale con 0.
- `policy.yml`: nueva acción `jira_task_sync: low` con alcance cerrado y referencia al gate.
- `AGENTS.md`: regla de Jira fuera del bridge-block (`#jira-sync`, `#jira-sync dry`, `#jira-check` y qué hacer en asistentes sin hooks).
- `integrations/README.md`: sección de Jira (configuración, comandos, mapeo y qué sale de la máquina).
- Knowledge: nodo `integrations/jira` y nueva comunidad `community/integrations`.

## Cambio respecto del texto del gate

El gate decía estados por nombre (`To Do / In Progress / Done` por defecto). La captura del usuario mostró que su Jira está en español, así que se implementó la elección **por categoría de estado** (`new / indeterminate / done`). Los nombres `JIRA_STATUS_*` quedan solo como override opcional. El alcance es el mismo y es más robusto. Tampoco se setea la prioridad nativa de Jira (los espacios team-managed pueden no exponerla): la prioridad viaja en la descripción.

## Verificación

- `tests/integrations/test_jira_sync.py`: 18 tests sin red contra un Jira simulado, todos pasan. Cubren parser, creación, idempotencia (la segunda corrida hace 0 llamadas), vínculo por label si se pierde el mapa, transición por categoría, respeto de movimientos manuales, comentarios sin duplicar, salteo, dry-run sin escrituras, backfill, apagado de progreso, token oculto y filtro del hook.
- Suite completa (`project-pilot/.venv`): `84 passed, 3 xfailed`.
- `--check` contra el Jira real (`jo-repossi.atlassian.net`, espacio `VERA`, team-managed): conexión OK, tipo de issue **Tarea**, columnas Por hacer / En curso / Listo.
- `--dry-run` contra el Jira real: crearía `T-20261204-002` (+1 comentario) y dejaría fuera 20 tareas históricas cerradas. Con `--backfill` crearía esas 20 en *Listo*, cada una con su comentario de progreso. No se escribió nada.

- Sincronización real (`--backfill`): 62 acciones, con 21 issues creados (VERA-1 a VERA-21), 20 transiciones a *Listo* y 21 comentarios de progreso. Una segunda corrida hizo 0 llamadas ("al día").
- Hook registrado en `.claude/settings.json`. Al agregar una `note` a T-20261204-002, el hook real de Claude Code lanzó la sincronización en segundo plano y subió el comentario a VERA-11 (11:42:33 en `logs/jira-sync.log`) sin bloquear al agente.

## Notas

- `py` sin versión resuelve al venv de `C:\Telefonica\template-ia` por la variable `VIRTUAL_ENV`. Por eso el hook y los comandos documentados usan `py -3` (Python 3.14 del sistema). El módulo usa solo la stdlib, así que funciona con cualquier Python ≥ 3.10.
- El token de API de Atlassian vence según la fecha elegida al crearlo. Cuando vence, el log va a mostrar `auth_failed`, y alcanza con generar uno nuevo y reemplazarlo en `.env`.
- Posibles siguientes pasos (no comprometidos): leer cambios de Jira hacia `tasks.md` y actualizar el título del issue si cambia el de la tarea.
