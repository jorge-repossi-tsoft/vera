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
    - note: Jira: VERA-22 figura en 'En curso' en el tablero; en el backlog está completada. Cambio hecho desde Jira (2026-12-04)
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
### Tareas en curso
- [ ] <tarea en progreso si aplica>
- [ ] Extraer la integración de Jira a un plugin reutilizable
    - id: T-20261209-001
    - type: integration-jira-plugin
    - gate: 680d512c-8ff9-4a03-bf47-ceb6c12f4a4c
    - assignee: jo.repossi@gmail.com
    - context: La lógica de autenticación OAuth, generación y actualización de cards, sincronización del backlog, estados, responsables, comentarios, mapeos, backfill, hooks y comandos Jira está acoplada a este proyecto VERA y a su estructura .agents/graph.
    - goal: Disponer de un plugin reutilizable que encapsule el proceso relacionado con Jira y permita usarlo en otros proyectos sin copiar la implementación específica de VERA.
    - scope: Identificar las responsabilidades actuales relacionadas con Jira | Extraer un núcleo independiente de GRAPH con interfaz de configuración por proyecto | Entregar el plugin como integración para Codex/GRAPH y como paquete Python instalable | Mantener generación y actualización de cards, estados, responsables, comentarios, mapeos, backfill, autenticación y comandos | Agregar adaptadores para GRAPH, otros formatos de backlog y otros proveedores | Adaptar VERA para consumir el plugin | Agregar documentación y tests de uso en VERA y de reutilización en otro proyecto
    - out_of_scope: Cambiar el modelo de trabajo de cada proveedor | Rediseñar el backlog GRAPH de VERA | Forzar el uso de GRAPH en proyectos que no lo utilizan
    - decisions: El plugin debe funcionar como integración de Codex/GRAPH y como paquete Python instalable | El núcleo debe poder usarse sin GRAPH | GRAPH se ofrece como integración opcional y documenta el uso de tasks.md y progress.md | Se soportan Jira Cloud y otros formatos o proveedores mediante adaptadores | OAuth es el mecanismo principal y API Token queda solo como compatibilidad
    - acceptance: Cuando configuro el plugin en un proyecto nuevo sin GRAPH → puede autenticarse contra Jira y crear o actualizar cards usando el adaptador configurado | Cuando configuro la integración GRAPH → usa tasks.md como fuente de tareas y progress.md para registrar conclusiones, y la documentación explica ese modo | Cuando configuro otro formato o proveedor → el adaptador traduce las operaciones de cards sin código específico de VERA | Cuando se ejecuta el backfill → respeta mapeos, estados, responsables y reglas de no borrado configuradas | Cuando ejecuto la suite del plugin y VERA → las pruebas pasan y la integración existente conserva su comportamiento | Cuando leo la documentación → están definidos instalación, configuración, comandos, permisos, adaptadores y extensión para otro proyecto
    - questions: Ninguna
    - original: pasar todo el proceso que realiza para generar las card en jira y los cambios y todo lo relacionado con JIRA a un plugin para poder utilizarlo en cualquier proyecto que no sea unicamente este.
- [x] Completar la integración OAuth local de Jira para VERA
    - id: T-20261204-011
    - type: integration-jira
    - gate: 17744d10-ba67-47de-a898-80c059ab392e
    - context: La aplicación OAuth de Atlassian ya existe y tiene configurados los scopes clásicos read:jira-user, read:jira-work y write:jira-work. El login local todavía no persiste JIRA_CLOUD_ID ni JIRA_OAUTH_REFRESH_TOKEN porque el callback tuvo conflictos con el puerto 8765 y sesiones OAuth anteriores.
    - goal: Que la integración local de VERA pueda autenticarse mediante OAuth 2.0 contra one-atlas-csoh.atlassian.net y quede lista para sincronizar tasks.md con el proyecto Jira VERA.
    - scope: Corregir el flujo de callback local para evitar conflictos de procesos y estados OAuth obsoletos | Completar una autorización OAuth nueva y persistir JIRA_CLOUD_ID y JIRA_OAUTH_REFRESH_TOKEN en .env | Verificar la configuración con integrations.jira --check | Ejecutar un dry-run de la sincronización con backfill y revisar el resultado antes de escribir en Jira
    - out_of_scope: Crear otra aplicación OAuth | Usar o reactivar API tokens | Borrar o modificar issues existentes en Jira | Cambiar el dashboard de VERA
    - decisions: La aplicación OAuth es de acceso resource-level | El sitio objetivo es one-atlas-csoh.atlassian.net y el proyecto espejo es VERA | El backlog local tasks.md sigue siendo la fuente de verdad | Se conserva el onboarding existente de VERA y el backfill se ejecuta primero en dry-run
    - acceptance: Cuando ejecuto el login OAuth con una sesión nueva y autorizo el sitio VERA → el proceso termina sin error y guarda JIRA_CLOUD_ID y JIRA_OAUTH_REFRESH_TOKEN | Cuando ejecuto integrations.jira --check → indica que Jira está configurado en modo OAuth | Cuando ejecuto la sincronización con --dry-run --backfill → muestra el plan de reconciliación sin escribir en Jira | Cuando reviso el plan → no propone borrar los issues existentes VERA-1 a VERA-8
    - questions: Ninguna
    - original: Dejame una tarea para retomar más tarde lo que se tiene que hacer claramente con la integración OAuth/MCP de Jira.
- [x] Dividir App.tsx en componentes, hooks, interfaces y servicios con una arquitectura por carpetas
    - id: T-20261204-010
    - type: frontend-architecture
    - requires: T-20261204-009
    - gate: 89341087-990e-440a-8b2c-a2bf047dee1e
    - context: dashboard/frontend/src/App.tsx tiene 2950 líneas con 23 componentes, 7 tipos, 3 helpers, 3 constantes y 22 llamadas fetch() dentro de los componentes; no hay hooks propios. Hay duplicados con AnalyzeProjectDialog.tsx (los tipos ProjectFile, AnalysisEvent y AnalysisJob, y el helper formatTime) y código sin uso: AnalyzeDialog, AnalyzeProjectDialog y AnalysisProgress definidos en App.tsx no se renderizan en ningún lado (unas 230 líneas).
    - goal: Que el frontend del dashboard tenga una arquitectura profesional por carpetas, donde cada archivo tenga una sola responsabilidad y App.tsx quede solo como composición de la página.
    - scope: Un componente por archivo en components/ | Tipos e interfaces compartidos en interfaces/ | Hooks propios en hooks/ | Helpers de formato en utils/ y constantes en constants/ | Unificar los tipos y helpers duplicados entre App.tsx, AnalyzeProjectDialog.tsx y RemoteView.tsx
    - out_of_scope: Cambiar el comportamiento o el aspecto del dashboard | Cambiar la API del backend | Agregar librerías nuevas como router o estado global
    - decisions: Organización por tipo de archivo: components/, hooks/, interfaces/ y las demás carpetas que correspondan en una arquitectura profesional | El estado y las llamadas fetch() se extraen a hooks propios y a un servicio de API en services/ | El código sin uso se elimina | components/ se organiza en subcarpetas por sección del dashboard | Se corrigen los dos textos con codificación rota de readApiPayload (aprobado en el gate)
    - acceptance: Cuando abro App.tsx → solo compone la página y no define otros componentes | Cuando busco un tipo compartido → está definido una sola vez en interfaces/ | Cuando corro npm run build → compila sin errores | Cuando uso el dashboard → funciona y se ve igual que antes | Cuando busco componentes sin uso → no queda ninguno
    - original: dividir app.tsx en componentes segun corresonda, si son hooks dentro de la carpeta hooks, si son interfaces dentro de una carpeta interface, y asi con lo que corresponda en una arquitectura profesional
- [x] Reemplazar la confirmación nativa de borrado del historial por un modal del dashboard
    - id: T-20261204-006
    - type: frontend
    - context: Al borrar el historial, clearAnalyses() en dashboard/frontend/src/App.tsx usa window.confirm con el texto «Se borrará el historial local de VERA. No se tocarán los proyectos analizados. ¿Continuar?». Es el diálogo nativo del navegador y no sigue el estilo del dashboard, que ya tiene modales propios (.dialog-backdrop y .dialog, usados por AnalyzeDialog y AnalyzeProjectDialog).
    - goal: Que la confirmación de borrado del historial se muestre en un modal propio del dashboard, con el mismo texto y el mismo comportamiento.
    - scope: Crear el modal de confirmación con el texto actual | Abrirlo desde la acción que hoy dispara window.confirm | Confirmar ejecuta el borrado actual sin cambios | Cancelar cierra el modal sin borrar nada
    - out_of_scope: Cambiar la API DELETE /api/analyses o lo que se borra | Reemplazar otras confirmaciones o alertas del dashboard
    - acceptance: Cuando elijo borrar el historial → se abre el modal con el texto actual y no aparece el diálogo del navegador | Cuando confirmo → el historial se borra igual que hoy | Cuando cancelo → el modal se cierra y no se borra nada | Cuando el modal está abierto → usa el mismo estilo y los mismos atributos de accesibilidad (role dialog, aria-modal) que los modales existentes
    - decisions: Botones «Borrar historial», destacado como acción destructiva, y «Cancelar» | El modal lleva el título «Borrar historial»
    - original: el alert con el texto «Se borrará el historial local de VERA. No se tocarán los proyectos analizados. ¿Continuar?» pasarlo a un modal
- [x] Asignar un responsable a cada tarea y mostrarlo en su tarjeta de Jira
    - id: T-20261204-007
    - type: integration-jira
    - requires: T-20261204-002
    - context: Las 24 tarjetas del espacio VERA están sin persona asignada y tasks.md no tiene un campo para indicar quién es responsable de cada tarea, así que en el tablero no se ve de quién es cada una.
    - goal: Que cada tarea tenga un responsable visible en su tarjeta de Jira: por defecto el usuario de la integración, o la persona del equipo que se indique por email.
    - scope: Campo de responsable en la metadata de la tarea, indicado por email | Asignar al usuario por defecto cuando la tarea no indica responsable | Buscar en Jira a la persona del equipo por su email y asignarla a la tarjeta | Actualizar la tarjeta cuando cambia el responsable en tasks.md
    - out_of_scope: Invitar o crear usuarios en Jira | Cambiar permisos o miembros del espacio
    - acceptance: Cuando se crea una tarea sin responsable → la tarjeta queda asignada al usuario por defecto | Cuando la tarea indica el email de alguien del equipo → la tarjeta muestra a esa persona | Cuando cambia el email en tasks.md → la tarjeta cambia de responsable en la siguiente sincronización | Cuando el email no corresponde a nadie del equipo → la tarjeta queda asignada al usuario por defecto, se avisa y la sincronización sigue funcionando | Cuando alguien cambia la persona asignada en Jira → la tarea recibe una nota y la tarjeta no se revierte
    - decisions: Se usa el campo nativo de Jira «Persona asignada» (avatar en la tarjeta), no una etiqueta | El usuario por defecto es la cuenta configurada en JIRA_EMAIL | Se asignan también las tarjetas que ya existen | Si el email no existe en el equipo, la tarjeta va al usuario por defecto | Si alguien cambia la persona asignada en Jira, se deja una nota en tasks.md, como con los estados
    - original: agregar a las card de JIRA un tag que muestre o se pueda elegir el responsable de la tarea, ya sea para asignar a alguien ( usuario por defecto ) o algun usuario por mail que exista en el equipo.
- [x] Mostrar en curso las tareas que se ejecutan, confirmar su cierre con el usuario y agregar el atajo de subtareas
    - id: T-20261204-008
    - type: graph-workflow
    - requires: T-20261204-003
    - context: Hoy #run ejecuta la tarea y la marca [x] de una: en Jira pasa directo de Por hacer a Listo sin verse En curso, y el cierre no se le consulta al usuario. Para crear una subtarea hay que recordar agregar parent en el #task; no hay un atajo.
    - goal: Que al ejecutar una tarea se vea En curso en el backlog y en Jira, que el cierre lo confirme el usuario y que crear subtareas sea un comando simple.
    - scope: #run mueve la tarea a «Tareas en curso» antes de ejecutarla | Al terminar, el agente muestra el resultado y pregunta si la pasa a #done | Si el usuario confirma, queda [x] y en Jira pasa a Listo; si no, sigue en curso | Nuevo atajo #subtask T-ID texto, equivalente a #task con parent | Documentarlo en AGENTS.md y en la plantilla de tareas
    - out_of_scope: Modificar el plugin template-ia (graph-prompt.py) | Cambiar el código de la sincronización con Jira, que ya soporta en curso y subtareas
    - decisions: Al ejecutar #run la tarea pasa momentáneamente a En curso, en tasks.md y en Jira | Al terminar se le consulta al usuario si se pasa a #done | El atajo para crear subtareas es #subtask
    - acceptance: Cuando ejecuto #run T-ID → antes de empezar la tarea pasa a «Tareas en curso» y su tarjeta a En curso | Cuando la tarea termina → el agente muestra el resultado y pregunta si la paso a #done | Cuando confirmo → la tarea queda [x] y la tarjeta pasa a Listo | Cuando no confirmo → la tarea sigue en curso | Cuando escribo #subtask T-ID texto → se crea una tarea con parent T-ID que en Jira queda como subtarea
    - original: cuando el usuario ejecuta el #run se deberia pasar momentaneamente a «en curso» no recuerdo como estaba especificado aca con las tareas, y si se termino consultar si se pasa a #done directamente, y decime si existe algo para crear una subtarea que no lo recuerdo / la mejora del run hacela
- [x] Crear el sistema de variables de diseño del dashboard y separar sus estilos por responsabilidad
    - id: T-20261204-009
    - type: frontend-design-system
    - context: dashboard/frontend/src/styles.css tiene 2271 líneas en un solo archivo. El root define 11 colores, usados 257 veces, pero hay 67 colores hex escritos a mano (104 usos), con grises casi iguales como #65717a y #68747b y variantes con transparencia de los colores de marca. Además hay 35 combinaciones distintas de font, 15 tamaños de letra, 101 valores de espaciado, 6 sombras y 5 z-index sueltos. border-radius casi no se usa (4 veces: 50% y 1px) porque el diseño actual es de esquinas rectas.
    - goal: Que colores, tipografía, espaciados, sombras, capas y tiempos de animación salgan de variables en el root con nombres por función, que los estilos queden separados por responsabilidad y que el sistema quede documentado siguiendo la guía de Impeccable.
    - scope: Variables en el root para colores por función: fondos, superficies, texto, bordes, marca y estados | Unificar colores casi iguales y las variantes con transparencia | Escala tipográfica y escala de espaciado | Variables para sombras, z-index y duraciones de transición | Separar los estilos por responsabilidad: variables, base y componentes | Documentar el sistema en DESIGN.md (formato de Impeccable): qué variable usar y para qué
    - out_of_scope: Rediseñar el dashboard o cambiar la paleta | Cambiar las tipografías Roboto y DM Mono | Cambiar la lógica de los componentes React
    - acceptance: Cuando busco colores hex fuera del root → solo quedan casos justificados y documentados | Cuando reviso el root → las variables tienen nombres por función (ej. --color-accent), no por valor | Cuando abro el dashboard → se ve igual que antes, salvo las unificaciones de color que se aprueben | Cuando corro npm run build → compila sin errores | Cuando leo DESIGN.md → explica cada grupo de variables y cuándo usarlo
    - decisions: Se crea la escala de border-radius small/base/big aunque hoy casi no se use | display no se vuelve variable: se documentan patrones de layout reutilizables | Los estilos se dividen en archivos: variables, base y uno por componente | Al unificar colores casi iguales se aceptan cambios mínimos de tono | Las medidas pasan a rem | Dividir App.tsx en componentes queda como tarea aparte (T-20261204-010)
    - original: crear y separar responsabilidades tanto en colores como componentes / crear variables de colores y patrones si se repiten en el css / por ejemplo si hay un border-radius 16px en varios lugares crear una variable / --border-radius-base 1rem / --border-radius-small .5rem / --border-radius-big 1.5rem / --display grid | flex | block / --bg-primary #c8f56a / son ejemplos pero tomemos lo que nos puede aplicar impeccable, enseñarnos y crearlo / implementarlos en un root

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
- [-] VERA - motivo: era una prueba (2026-12-04)
    - id: T-20261204-005
    - jira: KAN-1
    - origin: jira
    - jira_project: KAN
    - jira_type: Tarea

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
