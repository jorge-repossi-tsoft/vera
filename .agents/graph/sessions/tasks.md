# Tasks

> Estilo SDD (spec-driven development). Vive junto a `progress.md` pero con
> foco distinto: `progress.md` es "qué pasó", `tasks.md` es "qué falta y en qué orden".
>
> Si el usuario escribe `#task` en su prompt, la nueva tarea debe agregarse
> aquí para quedar registrada en el backlog versionado.
> Cada tarea completada debe dejar rastro en `graph/sessions/progress.md` y/o
> en `graph/history/`, no alcanza con tildarla solo aquí.

## Instalación del patrón (marcar al hacer template-ia)
- [ ] Modo detectado: greenfield
- [ ] Árbol de carpetas creado
- [ ] (brownfield only) Indexación inicial completa — bloqueante, ningún agente opera antes de esto
- [ ] (brownfield only) Reconciliación de historial vía git log completada, commits marcados `origen: pre-graph`
- [ ] circuit-breaker.yml revisado y ajustado a este proyecto (los defaults son conservadores)
- [ ] policy.yml revisado — ¿las severidades por defecto tienen sentido para este proyecto?
- [ ] roles/registry.yml — ¿qué roles se activan en este proyecto? (no todos son obligatorios)




## Backlog del proyecto
### Tareas pendientes
- [x] Ejecutar la Fase 7: crear el almacén de métricas y el dashboard visual
    - id: T-20261201-008
    - type: phase-7
    - priority: medium
    - path: dashboard/
- [x] Fase 7.1 — entrada y análisis de proyectos reales
    - id: T-20261202-002
    - type: phase-7.1
    - priority: medium
    - path: dashboard/
    - description: "Agregar selección de proyecto, API de análisis seguro, detección inicial de stack y nuevas corridas por proyecto."
- [x] Fase 7.2 — análisis profundo y dashboard comprensible
    - id: T-20261202-003
    - type: phase-7.2
    - priority: high
    - path: dashboard/, analysis/, security/, improvements/
    - description: "Corregir falsos positivos, analizar Next.js/TypeScript, ejecutar verificaciones autorizadas, detectar deuda técnica y mostrar conclusiones comprensibles."
- [x] Fase 8 — diagnóstico accionable y comprensión del proyecto
    - id: T-20261202-004
    - type: phase-8
    - priority: high
    - path: dashboard/, analysis/, security/, improvements/, sandbox/, tests/
    - description: "Convertir señales en diagnósticos accionables: mapa real del programa, evidencia, detalle de hallazgos, ejecución autorizada, bugs reproducibles, seguridad con cobertura explícita y capacidades comprensibles."
- [x] Exportación y limpieza de corridas del dashboard
    - id: T-20261202-005
    - type: dashboard-export
    - priority: medium
    - path: dashboard/, tests/dashboard/
    - description: "Permitir borrar el historial local sin tocar proyectos fuente y descargar informes JSON, XML y Markdown con mejoras revisables."
- [x] Fase 9 — ejecución real, pruebas de runtime y bugs reproducibles
    - id: T-20261202-006
    - type: phase-9
    - priority: high
    - path: dashboard/, analysis/, security/, sandbox/, tests/
    - description: "Detectar monorepos, excluir artefactos y dependencias vendorizadas, ejecutar checks y servicios en copia aislada, probar flujos browser y clasificar bugs por evidencia reproducible."
- [x] Fase 10 — integración de IA explicativa y propuestas accionables
    - id: T-20261202-008
    - type: phase-10
    - priority: high
    - path: dashboard/, analysis/, security/, improvements/, llm/, tests/
    - description: "Adaptar la capa LLM de CodeLoom para que VERA interprete la evidencia del análisis, explique hallazgos y genere propuestas concretas sin agregar un botón de IA al dashboard."
    - requires: T-20261202-006
    - acceptance: "El análisis normal puede ejecutar una etapa IA configurable por backend; las propuestas citan evidencia real, muestran cambio, motivo, archivos, impacto, esfuerzo y verificación; los fallos degradan al análisis estático; no se modifica el proyecto analizado automáticamente."
- [x] Fase 11 — benchmarks reales de rendimiento
    - id: T-20261202-009
    - type: phase-11
    - priority: high
    - path: dashboard/, analysis/, sandbox/, tests/
    - description: "Detectar o configurar benchmarks locales autorizados, ejecutarlos en copia aislada y mostrar rendimiento real separado de la escalabilidad estructural."
    - requires: T-20261202-008
    - acceptance: "La sección distingue no configurado, no ejecutado, bloqueado y medido; un benchmark local produce duración, throughput, errores y percentiles cuando corresponda; no usa producción ni red por defecto."
- [x] Fase 12 — repositorios remotos y diffs accionables
    - id: T-20261203-001
    - type: phase-12
    - priority: high
    - path: integrations/, dashboard/, analysis/, improvements/, sandbox/, tests/
    - description: "Conectar GitHub y GitLab con permisos de lectura, recorrer repositorios autorizados, analizar commits o pull/merge requests y mostrar hallazgos, mejoras y diffs dentro de VERA sin escribir en el proveedor."
    - requires: T-20261202-009
    - acceptance: "El usuario puede seleccionar proveedor, repositorio, referencia base y referencia a analizar; VERA lee una copia temporal, muestra diff por archivo y vincula cada hallazgo o mejora con líneas antes/después; tokens y contenido sensible no aparecen en logs ni en el frontend; no se ejecutan push, merge ni cambios remotos."
- [x] Fase 11.1 - benchmark real y resultados comprensibles
    - id: T-20261204-001
    - type: phase-11.1
    - priority: high
    - path: dashboard/, analysis/, sandbox/, tests/
    - description: "Convertir la ejecucion del benchmark en un diagnostico de rendimiento real: usar workloads del proyecto, validar el contrato de metricas, explicar estados y resultados, comparar corridas y generar acciones concretas sin inventar datos."
    - requires: T-20261202-009
    - acceptance: "Un benchmark completado distingue claramente medicion valida de advertencia; muestra objetivo, archivo, comando, duracion, entradas, memoria, errores, throughput y percentiles solo cuando existen; identifica si el workload es sintetico o real; conserva evidencia y aislamiento; permite comparar corridas y propone el siguiente cambio verificable; fallos, warnings y metricas faltantes se explican sin presentarse como bugs ni como buen rendimiento."
- [x] Sincronización automática del backlog GRAPH con Jira personal
    - id: T-20261204-002
    - type: integration-jira
    - priority: high
    - path: integrations/jira/, .claude/settings.json, .agents/graph/gates/policy.yml, AGENTS.md, tests/integrations/
    - description: "Espejar tasks.md en un proyecto Jira: crear issues por tarea, mover estados según pendiente/en curso/completada/salteada y subir #note y progreso como comentarios, disparado automáticamente por hook y manualmente con #jira-sync."
    - gate: deaa3c82-e711-48a6-b813-efd45ed1a484
    - note: primera sincronización real OK (VERA-1 a VERA-21); hook automático registrado en .claude/settings.json (2026-12-04)
    - acceptance: "Una tarea nueva en tasks.md aparece en Jira sin intervención; cambiar su estado la transiciona; correr el sync dos veces no duplica issues ni comentarios; --dry-run muestra el plan sin escribir; el token nunca aparece en logs, errores ni archivos versionados; un fallo de Jira no bloquea al agente."
- [ ] <tarea 1>
    - id: T-YYYYMMDD-001
    - type: page
    - path: app/pages/home.tsx
- [ ] <tarea 2>
    - id: T-YYYYMMDD-002
    - type: api
    - path: app/api/items/route.ts

- [x] Leer el tablero de Jira hacia el backlog GRAPH (cambios manuales, tareas a nombre del usuario y subtareas)
    - id: T-20261204-003
    - type: integration-jira
    - requires: T-20261204-002
    - gate: 2f1dddb7-b8b7-4512-8a27-1b1bb2f0d3fb
    - context: La sincronización iba en un solo sentido (tasks.md → Jira). Si una tarjeta se movía o se creaba directamente en Jira, el backlog no se enteraba y el agente podía crear tareas sin saber qué decía el tablero.
    - goal: Que el agente lea el tablero en cada sincronización, deje constancia en tasks.md de lo que cambió en Jira y traiga al backlog todo lo que esté a nombre del usuario.
    - scope: Leer el tablero en cada sincronización y antes de cada #task | Agregar una nota a la tarea cuando su tarjeta tiene otro estado en Jira | Importar a tasks.md, con ID estable, las tareas creadas por el usuario o asignadas a él en todos sus espacios | Crear como subtarea en Jira las tareas con parent
    - out_of_scope: Cambiar automáticamente el estado local desde Jira | Escribir en espacios distintos de VERA | Borrar tareas en cualquiera de los dos lados
    - decisions: El backlog local manda; un estado distinto en Jira se registra como nota y no se revierte la tarjeta | Antes de crear una #task se lee el tablero | Trabajar sobre una tarjeta existente se hace con una subtarea (parent) en tasks.md y en Jira, salvo que sea una tarea distinta o una segunda fase, que va como tarea nueva con requires | Se importa todo lo que esté a nombre del usuario (creado por él o asignado a él), de todos los espacios
    - acceptance: Cuando se mueve una tarjeta en Jira → la tarea recibe una única nota con el estado del tablero y la tarjeta no se revierte | Cuando se crea una tarea en Jira a nombre del usuario → aparece en tasks.md con ID estable y clave jira | Cuando una tarea tiene parent → en Jira se crea como subtarea de la tarjeta padre | Cuando se sincroniza dos veces seguidas → no se duplican notas, tareas ni issues
    - original: revisar cuando se mueve a mano desde Jira y no cohincide con las tareas asignadas en tasks.md crear esa tarea si no existe y dejarla para la proxima vez que no pise ese cambio creado, y se haga una sincronizacion del tablero junto con las tareas asignadas y creadas a mi usuario.
- [x] Redactar las tareas del backlog con formato profesional y reflejarlo en Jira
    - id: T-20261204-004
    - type: backlog-format
    - requires: T-20261204-002
    - gate: e5acb67b-60c7-4058-8545-f14427a8608c
    - context: Hoy #task guarda el pedido casi literal: las tareas quedan ambiguas y en Jira solo se ve el título y metadata mínima, sin objetivo ni criterios para saber cuándo están terminadas.
    - goal: Que toda tarea nueva quede redactada con contexto, objetivo, alcance y criterios de aceptación verificables, y que Jira muestre exactamente lo mismo.
    - scope: Plantilla de tarea en .agents/graph/templates/task-template.md | Regla en AGENTS.md para que cualquier asistente redacte con la plantilla al recibir #task | Descripción de Jira con secciones legibles | Actualizar título y descripción en Jira cuando cambia la redacción en tasks.md | Reescribir T-20261204-003 con el formato nuevo
    - out_of_scope: Skill exclusiva de Claude Code | Reescribir tareas ya cerradas
    - acceptance: Un #task nuevo queda con contexto, objetivo, alcance, criterios y pedido original | Lo que el usuario no dijo va a preguntas abiertas y no se inventa | Cambiar la redacción de una tarea actualiza el issue en Jira en la siguiente sincronización | Sincronizar dos veces seguidas no genera cambios
    - original: tenemos un skill que te acomoda o redacta bien las tareas? para que queden más profesional y se entienda mejor lo que se requiere
- [ ] VERA
    - id: T-20261204-005
    - jira: KAN-1
    - origin: jira
    - jira_project: KAN
    - jira_type: Tarea
### Tareas en curso
- [ ] <tarea en progreso si aplica>

### Tareas completadas (referenciar en `progress.md`)
- [x] Cambiar la tipografía del dashboard a Roboto
    - id: T-20261202-010
    - type: frontend-typography
    - priority: medium
    - path: dashboard/frontend/src/styles.css
- [x] Fase 10 — integración de IA explicativa y propuestas accionables
    - id: T-20261202-008
    - type: phase-10
    - priority: high
    - path: llm/, dashboard/, tests/llm/
    - description: "Capa LLM propia de VERA adaptada desde CodeLoom, apagada por defecto, con dossier redactado, guard de evidencia, revisión, degradación segura y resumen visible en el dashboard."
- [x] Actualizar el README con las capacidades reales de análisis de proyectos y dashboard
    - id: T-20261202-007
    - type: documentation
    - priority: medium
    - path: README.md
- [x] Fase 9 — ejecución real, pruebas de runtime y bugs reproducibles
    - id: T-20261202-006
    - type: phase-9
    - priority: high
    - path: dashboard/, analysis/, security/, sandbox/, tests/
    - description: "Detección de monorepos, exclusión de artefactos, checks y servicios en copia aislada; bugs funcionales derivados de tests fallidos."
- [x] <tarea completada> — detalle breve
- [x] Exportación y limpieza de corridas del dashboard
    - id: T-20261202-005
    - type: dashboard-export
    - priority: medium
    - path: dashboard/, tests/dashboard/
- [x] Fase 8 — diagnóstico accionable y comprensión del proyecto
    - id: T-20261202-004
    - type: phase-8
    - priority: high
    - path: dashboard/, analysis/, security/, improvements/, sandbox/, tests/
    - description: "Grafo de programa, evidencia accionable, detalle de hallazgos, checks opt-in, cobertura de seguridad, capacidades explicadas y hotspots de escalabilidad."
- [x] Crear el README principal de VERA con explicación sencilla, ejecución y límites
    - id: T-20261202-001
    - type: documentation
    - priority: medium
    - path: README.md
- [x] Ejecutar la Fase 0: crear el proyecto piloto y definir contratos, categorías, métricas y criterios de aceptación
    - id: T-20261201-001
    - type: phase-0
    - priority: medium
    - path: project-pilot/
- [x] Ejecutar la Fase 1: inventariar el repositorio, empezando por `project-pilot/`
    - id: T-20261201-002
    - type: phase-1
    - priority: medium
    - path: project-pilot/
- [x] Ejecutar la Fase 2: crear el sandbox y el ejecutor seguro de tests y comandos autorizados
    - id: T-20261201-003
    - type: phase-2
    - priority: medium
    - path: sandbox/
- [x] Ejecutar la Fase 3: integrar análisis de seguridad y vulnerabilidades
    - id: T-20261201-004
    - type: phase-3
    - priority: medium
    - path: security/
- [x] Ejecutar la Fase 4: comprender el programa, reproducir problemas y clasificar bugs
    - id: T-20261201-005
    - type: phase-4
    - priority: medium
    - path: analysis/
- [x] Ejecutar la Fase 5: proponer y verificar mejoras de código y escalabilidad
    - id: T-20261201-006
    - type: phase-5
    - priority: medium
    - path: improvements/
- [x] Ejecutar la Fase 6: inventariar skills, detectar brechas y proponer agentes
    - id: T-20261201-007
    - type: phase-6
    - priority: medium
    - path: capabilities/

### Tareas salteadas (con motivo)
- [-] <tarea salteada> - motivo: <por qué se salteó> (<fecha>)

## Convención
Cada tarea que un agente tome de acá debe, al completarse, dejar rastro en
`graph/sessions/progress.md` — no alcanza con tildarla acá.
Comandos de backlog soportados: `#task`, `#run`, `#run-all`, `#done`,
`#skip`, `#note` — ver `graph/README.md` para la convención completa.

## Metadata de tarea
Las tareas pueden llevar un bloque de metadata indentado debajo de la línea de
la tarea, para que los agentes y el gestor del backlog puedan leer campos como
`type`, `path`, `file`, `community`, `priority`, `description`, etc.

El campo `id` (`T-YYYYMMDD-NNN`, contador por día) es la referencia estable
de la tarea: no se pisa nunca y no depende de la posición actual en
`### Tareas pendientes`. `#run`, `#done`, `#skip` y `#note` aceptan tanto la
posición entre pendientes como este ID — usá el ID para referenciar una
tarea mencionada en un turno anterior, porque la posición se corre si de
por medio se completó, salteó o agregó otra tarea.
