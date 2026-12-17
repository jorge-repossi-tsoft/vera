# AGENTS.md
### Punto de entrada único — cualquier asistente (Claude Code, Antigravity, Cursor, Copilot) lee este archivo primero.

<!-- template-ia:bridge-block -->
Este proyecto sigue el patrón **GRAPH**. Antes de actuar:

1. Leé `.agents/graph/GRAPH.md` — la spec completa del patrón.
2. Consultá `.agents/graph/knowledge/` antes de proponer cualquier cambio (principio G). Si está vacío, es un proyecto greenfield recién iniciado — está bien, pero el mecanismo de consulta igual debe usarse desde la primera tarea.
3. Revisá `.agents/graph/sessions/progress.md` y `tasks.md` para saber qué pasó antes de esta sesión (principio P).
4. Identificá tu rol en `.agents/roles/registry.yml` — cada rol tiene permisos distintos sobre `graph/`.
5. Cualquier propuesta de cambio con severidad `medium` o superior (ver `.agents/graph/gates/policy.yml`) va a `.agents/graph/gates/pending/` — no se ejecuta directo.
6. Estás sujeto a `.agents/graph/circuit-breaker.yml` en todo momento. No podés desactivarlo desde tu propio contexto.
7. Si el usuario escribe un mensaje que empieza con `#task`, tratá eso como una tarea nueva y agregala a `.agents/graph/sessions/tasks.md` con formato `- [ ] ...`, sin pedirle un comando aparte ni redirigirlo a la terminal. Asignale un **ID estable** `T-YYYYMMDD-NNN` (contador por día, no se repite nunca) como metadata indentada debajo de la línea (`- id: T-20260807-001`) — ese ID es la referencia que no cambia aunque después se complete, saltee o agregue otra tarea antes. Cuando una tarea se completa, su estado debe cambiar de `[]` a `[x]` y la conclusión debe registrarse también en `.agents/graph/sessions/progress.md`.
8. Si el usuario escribe un mensaje que empieza con `#run`, ejecutá las tareas pendientes de `.agents/graph/sessions/tasks.md` en orden, una por vez. Podés referenciar una tarea puntual por su posición entre pendientes (`#run 2`) o por su ID estable (`#run T-20260807-002`) — preferí el ID cuando la tarea se mencionó en un turno anterior, porque la posición se corre si de por medio se completó o salteó otra. `#run-all` ejecuta todas las pendientes de una vez.
9. Si el usuario escribe `#done [N|ID]`, marcá esa tarea (o la primera pendiente si no hay número ni ID) como completada `[x]` sin ejecutarla, y registrá el cierre en `progress.md`. Si escribe `#skip [N|ID]: <motivo>`, sacala de pendientes y movela a `### Tareas salteadas (con motivo)` en `tasks.md`, con motivo y fecha, dejando también rastro en `progress.md`. Si escribe `#note [N|ID]: <texto>`, agregá la nota fechada como línea indentada debajo de la tarea, sin cambiar su estado. En los tres casos, `N` es la posición actual entre pendientes e `ID` es el `T-YYYYMMDD-NNN` que le asignaste al crearla — cualquiera de los dos formatos es válido.

## Bridges específicos por herramienta
- `CLAUDE.md` — bridge para Claude Code, apunta acá.
- (agregar bridges equivalentes para otras herramientas según se sumen)

## Regla de oro
Si una acción no está clasificada en `.agents/graph/gates/policy.yml`, tratala como severidad `high` por defecto. Nunca asumas bajo riesgo por omisión.
<!-- /template-ia:bridge-block -->

## Redacción de tareas (`#task`, gate `e5acb67b`, fuera del bridge-block para que template-ia no la pise)
- Toda tarea nueva se redacta con `.agents/graph/templates/task-template.md`: título con verbo en infinitivo, `context`, `goal`, `scope`, `out_of_scope`, `acceptance` (criterios verificables "Cuando X → Y"), `questions` y `original` (pedido textual).
- **Regla de oro: reformular no es agregar requisitos.** Lo que el usuario no dijo va a `questions`, nunca se inventa. Una tarea con `questions` sin responder no se ejecuta con `#run` hasta que el usuario conteste; las respuestas pasan a `decisions`.
- Registrala con el gestor de template-ia (genera el ID estable) y mostrale al usuario cómo quedó. Las correcciones se hacen editando la tarea: Jira actualiza título y descripción solo.

## Ciclo de ejecución de tareas (gate `beb87bbe`, complementa las reglas 7-9 del bridge-block)
- **`#run [N|ID]`:**
  1. Mové el bloque completo de la tarea, con su metadata, a `### Tareas en curso`. Jira la pasa sola a **En curso**.
  2. Ejecutala, respetando su gate.
  3. Al terminar, mostrale al usuario el resultado y preguntale **"¿La paso a `#done`?"**.
  4. Si confirma, o escribe `#done`, marcá `[x]` en su lugar y registrá el cierre en `progress.md` (Jira → **Listo**). Si no confirma, queda en curso.
- **`#run-all`:** cada tarea pasa a en curso cuando arranca. La pregunta de `#done` se hace **una sola vez al final**, con la lista de las tareas terminadas.
- Una tarea con `questions` sin responder no arranca: primero se responden y pasan a `decisions`.
- `#done`, `#skip` y `#note` también aplican a tareas de `### Tareas en curso`. El gestor de template-ia (`graph-prompt.py`) solo busca en pendientes, así que en esos casos editá `tasks.md` directamente.
- **`#subtask <T-ID|VERA-N> <texto>`:** equivale a `#task <texto> parent:<T-ID|VERA-N>`, con la misma plantilla de redacción. En Jira queda como subtarea de la tarjeta padre, siempre que el padre sea del mismo espacio.

## Integración Jira (gates `deaa3c82`, `e5acb67b`, `2f1dddb7`)
- `.agents/graph/sessions/tasks.md` es la fuente de verdad y **el backlog local manda**. El espacio Jira configurado en `.env` (`JIRA_PROJECT_KEY`) es el espejo. No cambies estados en Jira desde un agente: cambiá `tasks.md`.
- **Selección desde el prompt (Fase 15):** si una `#task` no trae `assignee`, el bridge debe consultar el contrato de selección de `jira-sync` y mostrar las personas asignables en el selector nativo del asistente. La elección se guarda como email o nombre público en la metadata `assignee` antes de crear la tarea. Nunca se pide copiar un email, usar la terminal ni exponer `accountId`.
- **Antes de crear una `#task`, leé el tablero:** corré `py -3 -m integrations.jira` y revisá lo que trajo. Puede haber notas `Jira: …` (una tarjeta que alguien movió en el tablero) o tareas importadas con `origin: jira` (creadas por el usuario o asignadas a él, de cualquier espacio).
- Una nota `Jira: …` **no cambia el estado local**. Si hay que trabajar sobre esa tarjeta, creá una **subtarea** (`parent: T-…` o `parent: VERA-N`), que en Jira también queda como subtarea. Si es una tarea distinta o una segunda fase, creá una **tarea nueva** con `requires: T-…`.
- **Responsable (gate `d9145787`):** cada tarjeta del espejo queda con «Persona asignada». Por defecto es la cuenta de `JIRA_EMAIL`; con `assignee: <email>` en la tarea se asigna a esa persona del equipo. Si el email no existe o no se puede asignar, va al usuario por defecto y queda un aviso. Si alguien reasigna la tarjeta en Jira, se agrega una nota `Jira: …` y no se revierte.
- Las tareas importadas de otros espacios (`jira_project` ≠ `JIRA_PROJECT_KEY`) son de solo lectura: se pueden leer y anotar localmente, pero la sincronización no escribe en esos espacios.
- En Claude Code, cada cambio en `tasks.md` o `progress.md` dispara solo `integrations/jira/hook.py` (hook PostToolUse en `.claude/settings.json`), que sincroniza en segundo plano. Errores en `logs/jira-sync.log`.
- Asistentes sin hooks (Cursor, Copilot, Antigravity, etc.): después de `#task`, `#run`, `#run-all`, `#done`, `#skip` o `#note`, corré `py -3 -m integrations.jira`.
- Si el usuario escribe `#jira-sync`, corré `py -3 -m integrations.jira` y mostrale el resultado. `#jira-sync dry` → agregá `--dry-run` (no escribe nada). `#jira-check` → `--check` (verificación de solo lectura).
- Esta acción está clasificada como `jira_task_sync: low` en `gates/policy.yml`, con alcance cerrado. Cualquier otra escritura en Jira sigue siendo `critical` y requiere gate.
