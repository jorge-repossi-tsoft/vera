# Responsable en las tarjetas de Jira y ciclo de ejecución de tareas

- **Tareas:** `T-20261204-007` (responsable) y `T-20261204-008` (ciclo de `#run` y `#subtask`)
- **Gates:** `approved/2026-12-04-jira-responsable.yml` (`d9145787`) y `approved/2026-12-04-run-en-curso-y-subtask.yml` (`beb87bbe`), aprobados por el usuario
- **Rol:** executor
- **Estado:** implementadas y verificadas. Quedan **en curso** hasta que el usuario confirme el `#done`, según el flujo nuevo.

## T-20261204-008 — ciclo de ejecución

- `AGENTS.md`: nueva sección "Ciclo de ejecución de tareas", fuera del bridge-block. Con `#run`, la tarea pasa a `### Tareas en curso` (Jira → En curso), se ejecuta, se muestra el resultado y se pregunta "¿La paso a `#done`?". Con `#run-all`, la pregunta se hace una sola vez al final. Una tarea con `questions` abiertas no arranca. `#done`, `#skip` y `#note` también aplican a tareas en curso, editando `tasks.md` porque el gestor de template-ia solo mira pendientes. Se agregó el atajo `#subtask <T-ID|VERA-N> <texto>`.
- Plantilla de tareas: el atajo `#subtask` y el campo `assignee`.
- Este mismo ciclo se usó para ejecutar `T-20261204-006`, `T-20261204-007` y `T-20261204-008`: las tres pasaron a En curso en Jira solas al arrancar.

## T-20261204-007 — responsable

- Cliente: `find_user_by_email`, que busca por coincidencia exacta de email o, si Jira oculta los emails, acepta un único resultado activo, y `assign_issue` (`PUT /issue/{key}/assignee`).
- Motor:
  - Al crear un issue se envía `assignee`. En los existentes, una huella (`assignee` + `assignee_spec` en `jira-map.json`) decide cuándo reasignar.
  - Si el email no existe, o Jira rechaza la asignación, va al usuario por defecto (la cuenta de `JIRA_EMAIL`, vía `/myself`) y queda un aviso. No se repite en cada corrida.
  - Pull: si alguien reasigna la tarjeta en Jira, se agrega una nota `Jira: VERA-N está asignada a <nombre>…` una sola vez y no se revierte.
  - Los issues `origin: jira` conservan su persona asignada.
  - El email aparece en la descripción, en Datos → Responsable.
- `policy.yml`: el alcance de `jira_task_sync` suma asignar responsables en issues graph-* de VERA y buscar personas por email.
- `AGENTS.md`, plantilla y `integrations/README.md` actualizados.

## Verificación

- `tests/integrations/test_jira_sync.py`: 41 tests, todos pasan (9 nuevos de responsable). Suite completa: `107 passed, 3 xfailed`.
- `--dry-run` contra el Jira real: 26 asignaciones al usuario por defecto, más el cierre de VERA-24.
- Corrida real: la disparó el hook en segundo plano (28 acciones, 12:49:43). Resultado en Jira: **26/26 tarjetas asignadas a Jo Repossi**, VERA-24 en Listo, VERA-25 y VERA-26 en En curso. Una segunda corrida quedó "al día" y no hubo avisos ni errores en el log.

## Observaciones

- `T-20261204-006` apareció marcada `[x]` en `tasks.md` por una edición manual del usuario (no fue el agente). Se tomó como su `#done`, la sincronización pasó VERA-24 a Listo y se registró el cierre en `progress.md`.
- Limitación conocida: si un email no se encontró, la tarea queda con el usuario por defecto hasta que se cambie su `assignee`; no se reintenta automáticamente.
