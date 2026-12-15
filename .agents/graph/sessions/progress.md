# Progress

## Sesion 2026-12-04 - cierre administrativo de T-20261204-006
- Se marcó como completada `T-20261204-006` mediante `#done`, sin ejecutar cambios.
- La tarea ya tenía registrada su implementación y verificación previa; esta acción solo confirmó el cierre administrativo solicitado por el usuario.

## Sesión 2026-12-15 - cierre de T-20261204-010
- Tarea completada por `#done` del usuario: `T-20261204-010` (dividir `App.tsx` en componentes, hooks, interfaces y servicios).
- Se marcó `[x]` en «Tareas en curso» y se dejó registrada la conclusión. La sincronización pasa VERA-23 a Listo.

## Sesion 2026-12-04 - ejecucion de Fase 11.1
- Se aprobó el gate `4c5f7a9e-1d3b-4e68-8a21-6f0b2c9d7e14` y se ejecutó `T-20261204-001` como executor.
- El contrato de benchmark ahora valida tipos y conserva fuente, unidades, métricas disponibles y valores faltantes sin inventarlos.
- Cada resultado identifica workload sintético, real o no declarado, objetivo, entradas, archivo/configuración, comando, duración, stdout, stderr, código de salida, aislamiento y `security_boundary`.
- Se separan medición válida, advertencia, contrato inválido, bloqueo, timeout, fallo y advertencia de dependencias Node; cada caso conserva un próximo paso verificable.
- Las corridas se persisten y se comparan solo con benchmark, workload y unidades compatibles; las incompatibles explican por qué no se comparan.
- El dashboard y las exportaciones muestran evidencia, métricas disponibles, advertencias, clasificación, próximo paso y comparación; la guía copiable incluye `workload_type`.
- Knowledge graph actualizado con `dashboard/phase-11-1`; el detalle completo queda en `graph/history/2026-12-04-fase-11-1-benchmark-real.md`.
- Verificación: `66 passed, 3 xfailed`, `compileall` correcto y `npm run build` correcto.

## Sesion 2026-12-03 - preparacion de dependencias y runtime accionable
- El runtime Node ahora detecta dependencias faltantes antes de iniciar el servicio y devuelve `blocked` con `error_code=dependencies_missing`.
- Se agrego `POST /api/analyses/{run_id}/runtime/prepare`, con confirmacion explicita para ejecutar `npm ci` o `npm install` en una copia temporal descartable.
- La instalacion usa `--ignore-scripts --no-audit --no-fund`, tiene timeout de 180 segundos y no modifica el proyecto original.
- Si la instalacion termina, VERA vuelve a iniciar el servicio Node en la misma copia y registra `dependencies_status=prepared`; si falla, conserva la salida, timeout y siguiente accion.
- El Home y el detalle de Runtime muestran "Preparar dependencias y volver a probar" cuando el runtime requiere preparacion.
- Se valido con el repositorio remoto GitLab: la primera prueba ahora explica la falta de `next`; la preparacion se ejecuto en copia temporal y termino por timeout debido a `npm install` sin lockfile.
- Pruebas: `59 passed, 3 xfailed`; runtime/benchmark `9 passed`; sandbox `7 passed`; build Vite y Playwright UI pasaron.

## Sesion 2026-12-03 - preflight y preparacion de checks
- Los checks Node ahora detectan dependencias faltantes antes de ejecutar `build`, `lint` o `test` y devuelven `blocked / dependencies_missing` en lugar de atribuir el bloqueo al proyecto.
- Se agrego `POST /api/analyses/{run_id}/checks/prepare`; prepara dependencias en una copia temporal y vuelve a ejecutar el check en esa misma copia.
- El adaptador de checks reconoce npm, pnpm y yarn mediante lockfiles; npm usa `ci` con lockfile y `install` sin lockfile, siempre con scripts omitidos.
- Despues de ejecutar un check, el frontend refresca el snapshot y ya no deja la lista en `detectado no ejecutado`.
- El Home y el drawer ofrecen `Preparar dependencias y volver a ejecutar` para build/lint/test bloqueados.
- Se valido con el repositorio remoto real: `npm run build` ahora queda bloqueado por dependencias faltantes con evidencia estructurada; no se presenta como bug del codigo.
- Pruebas acumuladas: `61 passed, 3 xfailed`; build frontend correcto; Playwright verifico Home, Verificaciones y drawer.
- Se lanzaron cuatro revisores en paralelo: cliente sintetico, evidencia, arquitectura y QA. No tienen permiso para modificar codigo ni hacer push.
- Se agregaron los contratos persistentes `synthetic-client.md` y `agent-review-group.md` con criterios P0, reglas de consenso y FMEA/preflight.
- Un timeout o fallo de instalacion ya no puede crear un bug reproducido; se clasifica por etapa (`preflight` o `dependency_install`) y conserva la evidencia.
- Validacion final de esta iteracion: `62 passed, 3 xfailed`, build frontend correcto y Playwright verifico la accion de preparacion para checks.

## SesiÃ³n 2026-12-03 â€” acciones ejecutables y anÃ¡lisis remoto de ramas
- Se identificÃ³ que el anÃ¡lisis remoto siempre devolvÃ­a `not_configured` para benchmarks porque no reutilizaba `detect_stack()` sobre el archive descargado.
- El anÃ¡lisis remoto ahora detecta benchmarks declarados en `package.json` y scripts Python, y expone `benchmarks`, `checks`, servicios runtime, capacidades y agentes en el snapshot.
- Los benchmarks remotos, checks y runtime se ejecutan solo con confirmaciÃ³n sobre una copia temporal descartable de la rama seleccionada.
- La persistencia de acciones remotas se conectÃ³ a `remote-analysis.json`; los endpoints de checks, benchmarks, runtime y exportaciones ya pueden resolver corridas remotas, no solo SQLite.
- Se agregÃ³ soporte de anÃ¡lisis de una sola rama. Comparar base/objetivo queda como opciÃ³n para obtener diff; una rama analiza la referencia completa y no exige base.
- Se corrigieron ramas con `/` en el `run_id` remoto. Antes una rama como `feature/benchmark-test` generaba una URL invÃ¡lida y el frontend mostraba `Unexpected token '<'` al recibir HTML 404 en lugar de JSON.
- Se validÃ³ el caso real GitLab `85357229 / feature/benchmark-test`: benchmark detectado y ejecutado con `status=completed`, `VERA_BENCHMARK_JSON` reportado y 3 resultados medidos.
- El scanner de seguridad ahora inventarÃ­a dependencias de `package.json` como advisories `not_checked`; no se inventan CVE y la consulta de advisories sigue pendiente.
- El Home incorpora un Centro de acciones: ejecutar verificaciones, probar runtime, medir benchmark y revisar mejoras, con cantidad pendiente, acciÃ³n directa y acceso al detalle.
- Los estados vacÃ­os ahora explican la diferencia entre bug confirmado, flujo no evaluado, error no observado, capacidad instalada y agente disponible.
- Se agregÃ³ manejo de respuestas no JSON en acciones del frontend para mostrar el HTTP real y no el mensaje crÃ­ptico `Unexpected token '<'`.
- VerificaciÃ³n de esta sesiÃ³n: `56 passed, 3 xfailed`, `npm run build` del dashboard pasa, `compileall` pasa y `/health` responde `status=ok`.
- IA: el backend de prueba se dejÃ³ iniciado con `VERA_LLM_ENABLED=true` en el proceso; no se persiste la variable en `.env` para no romper las pruebas que verifican el modo estÃ¡tico.
- Pendiente honesto: integrar una fuente de advisories/CVE y automatizaciÃ³n browser; los bugs de lÃ³gica de negocio solo pueden confirmarse mediante tests, checks o flujos runtime reproducibles.

> Este archivo es la memoria persistente entre sesiones (principio P).
> Cada sesión de trabajo debe actualizar esto antes de cerrar — no confiar
> en que el contexto de la conversación sobreviva.

## Sesion 2026-12-04 - cierre y preparacion de Fase 11.1
- Se consolido el estado de VERA luego de las fases 9, 10, 11 y 12: ejecucion runtime en copias descartables, preparacion de dependencias, IA explicativa, benchmarks locales, repositorios remotos, diffs accionables, asesor de refactorizacion y lectura en vivo.
- El runtime y los checks Node distinguen dependencias faltantes, instalacion bloqueada o con timeout, fallo real del proyecto y resultado reproducido; una preparacion autorizada usa una copia temporal y no modifica el proyecto fuente.
- Se ejecutaron revisores en paralelo para cliente sintetico, evidencia, arquitectura y QA. Sus contratos quedaron persistidos en `.agents/graph/sessions/synthetic-client.md` y `.agents/graph/sessions/agent-review-group.md`; no modificaron codigo ni hicieron push.
- El benchmark de Fase 11 se ejecuto correctamente sobre `npm run benchmark`: `status=completed`, `return_code=0`, `errors=0`, tres tamanos de entrada y metricas reportadas por el script. La salida tambien demostro que el benchmark actual mide un workload sintetico y no necesariamente el flujo real de la aplicacion.
- La UI del modal de analisis se reorganizo en origen, configuracion y lectura. El aviso fijo de modo lectura se reemplazo por un indicador `!` con tooltip accesible por hover y foco de teclado; el build frontend y la prueba Playwright pasaron.
- Queda preparada la siguiente entrega: Fase 11.1 debe convertir el benchmark ejecutado en un diagnostico de rendimiento comprensible y util para decisiones sobre el proyecto.

## Estado actual
- Instalación: greenfield — árbol GRAPH existente, verificado el 2026-12-01
- Indexación inicial: completa para `project-pilot/`, `sandbox/`, `security/` y `capabilities/`; el grafo contiene inventario y relaciones básicas
- Reconciliación de historial (solo brownfield): n/a
- Backlog activo: 2 placeholders de la plantilla
- Última ejecución de `#run`: 2026-12-04 — `T-20261204-001`

## Última sesión
- Fecha: 2026-12-02
- Qué se hizo:
  - Se aprobó y ejecutó `T-20261202-010` para usar Roboto en el dashboard.
  - Se reemplazaron DM Sans, Barlow Condensed y Space Grotesk en los estilos.
  - Se mantuvo DM Mono para datos y representaciones técnicas.
  - `npm run build` pasó y la captura desktop confirmó la carga visual.
  - Se aprobó y ejecutó `T-20261202-007` para actualizar el README principal.
  - Se incorporó el flujo de análisis de proyectos reales por ruta o carga.
  - Se documentaron análisis profundo, grafo de imports, calidad, usabilidad,
    verificaciones opt-in, runtime opt-in, exportación y limpieza.
  - Se reforzó la separación entre hechos, candidatos heurísticos,
    resultados no evaluados y propuestas.
  - Se creó y aprobó la tarea `T-20261202-001` para reemplazar el README raíz.
  - Se redactó una explicación sencilla de VERA, su arquitectura implementada,
    el proyecto piloto, las ejecuciones disponibles y las limitaciones conocidas.
  - El README distingue hechos, inferencias, datos no comprobados y propuestas.
  - No se modificó código de producto ni se ejecutaron cambios sobre producción.

## Sesión anterior
- Fecha: 2026-12-01
- Qué se hizo:
  - Se leyó `prepare.md` y se determinó que corresponde ejecutar únicamente la Fase 0.
  - Se revisaron las reglas GRAPH, los roles, la política de gates y el circuit breaker.
  - Se registró la tarea `T-20261201-001`.
  - Se creó la propuesta `8d5d4f35-5f7c-4c47-9f91-0cb5bb5d12a4` en `gates/pending/` y luego fue aprobada en `gates/approved/`.
  - Se ejecutó `T-20261201-001` y se creó `project-pilot/` con aplicación Python, tests, contratos y métricas.
  - Se verificaron 7 archivos JSON, se compiló `src/` y se ejecutó pytest.
  - Se ejecutó `T-20261201-002` y se inventarió `project-pilot/`: 4 módulos Python, 2 tests, 5 contratos, 2 configuraciones y 0 dependencias runtime.
  - Se registró la ausencia de repositorio Git local y se excluyeron del inventario funcional `.venv`, cachés, `__pycache__` y `egg-info`.
  - Se actualizó el knowledge graph con el inventario de la Fase 1.
  - Se registró `T-20261201-003` para la Fase 2 y se creó su propuesta en `gates/pending/`.
  - Se aprobó y ejecutó `T-20261201-003`: se creó el ejecutor de sandbox con allowlist, copia descartable, entorno mínimo, timeout, límite de salida y `shell=False`.
  - Se agregaron 7 tests del sandbox y se ejecutó el piloto dentro de una copia descartable.
  - Se comprobó que Docker no está disponible en la máquina; el fallback local declara `security_boundary=false`.
  - Se registró `T-20261201-004` para la Fase 3 y se creó su propuesta en `gates/pending/`.
  - Se aprobó y ejecutó `T-20261201-004`: scanner local de secretos, patrones peligrosos, configuración y dependencias.
  - Se añadieron fixtures, redacción de evidencia y normalización de hallazgos con severidad, confianza y estado.
  - El análisis real de `project-pilot/` encontró 0 hallazgos, 14 archivos analizados, 8 excluidos y 2 dependencias inventariadas sin advisories.
  - Se aprobó y ejecutó `T-20261201-005`: mapper AST, reproducciones mediante sandbox y clasificador versionado.
  - La corrida completa encontró 6 archivos Python, 13 símbolos, reprodujo los 3 bugs y los clasificó como `functional`, `data-integrity` y `reliability`.
  - Se registró `T-20261201-006` para la Fase 5 y se creó su propuesta en `gates/pending/`.
  - Se aprobó y ejecutó `T-20261201-006`: métricas estáticas, benchmarks, propuestas y verificación de una mejora en copia temporal.
  - La corrida completa midió 6 archivos Python, 79 líneas no vacías, entradas de benchmark 1/10/100 y 4 propuestas.
  - La mejora de bajo riesgo pasó tests en copia, con código fuente original sin cambios.
  - Se revisó la integración Jira en modo solo lectura y se dejó pendiente la propuesta para crear `JIRA_INTEGRATION.md`.
  - Se registró `T-20261201-007` para la Fase 6: skills y agentes.
  - Se aprobó y ejecutó `T-20261201-007`: inventario de manifests, roles y matriz de brechas.
  - Se detectaron 60 manifests de skills, 55 nombres únicos y 3 roles GRAPH; ninguna capability fue ejecutada.
  - Se persistió `capabilities/inventory.json` sin credenciales ni instrucciones completas de manifests.
  - Se registró `T-20261201-008` para la Fase 7: almacén de métricas y dashboard visual.
- Se preparó la propuesta `2f7f3f40-3b34-4d47-9f0e-8c79d640e7a1` en `gates/pending/` para la Fase 7, con SQLite, JSONL, API local de lectura y dashboard React/TypeScript trazable.
- Se aprobó y ejecutó `T-20261201-008`: almacén SQLite, snapshot real, API local y dashboard Vite/React/TypeScript.
- La corrida persistió 10 métricas, 3 bugs, 0 hallazgos de seguridad, 4 mejoras, 55 skills y 3 roles de agentes.
- API y Vite respondieron `200`; `npm run build` pasó. El navegador integrado no estuvo disponible para abrir la pestaña automáticamente.
- Tareas completadas:
  - [x] `T-20261201-001` — Fase 0 completada; 3 tests pasan y 3 defectos intencionales quedan registrados como `xfail`.
  - [x] `T-20261201-002` — inventario de `project-pilot/` completado.
  - [x] `T-20261201-003` — sandbox local y controles de ejecución completados; Docker queda pendiente como frontera de seguridad fuerte.
  - [x] `T-20261201-004` — análisis local de seguridad y vulnerabilidades completado con limitaciones documentadas.
  - [x] `T-20261201-005` — comprensión, reproducción y clasificación completadas.
  - [x] `T-20261201-006` — mejoras y escalabilidad analizadas; cambio aislado verificado.
  - [x] `T-20261201-007` — inventario de skills/agentes y brechas completado.
  - [x] `T-20261201-008` — almacén de métricas y dashboard visual completados.
- Tareas pendientes que siguen en `tasks.md`:
  - [ ] `<tarea 1>` y `<tarea 2>` — placeholders heredados de la plantilla
- Por qué (si algo se cortó por circuit breaker, referenciar el evento en `graph/history/circuit-breaker-events.jsonl`):
  - No se activó el circuit breaker. La instalación editable de la Fase 0 se detuvo tras quedar sin salida durante más de dos minutos; pytest ya estaba instalado y las verificaciones de las Fases 0–2 pasaron.

## Próxima sesión debería
- Ejecutar verificaciones opt-in sobre un proyecto seleccionado y conectar adaptadores de advisories/runtime antes de afirmar bugs confirmados o CVEs.

## Notas adicionales
- Se aprobó y ejecutó `T-20261202-008`: se adaptó la capa LLM de CodeLoom dentro de VERA como paquete propio `llm/`, sin importar el repositorio hermano ni copiar credenciales.
- La IA queda apagada por defecto y se habilita solo con `VERA_LLM_ENABLED=true`; admite Azure OpenAI o Anthropic mediante variables del backend, con presupuesto por análisis y sin botón adicional en el dashboard.
- El pipeline construye un dossier acotado y redactado, valida evidencia real, revisa propuestas, registra modo/proveedor/consumo/archivos enviados y degrada al análisis estático ante cualquier error.
- El dashboard muestra el estado de interpretación IA y el informe Markdown incluye modo, proveedor, propuestas, archivos enviados y advertencias; las propuestas siguen pendientes de revisión y no modifican proyectos.
- Verificación Fase 10: `39 passed, 3 xfailed` en la suite completa, `npm run build` del dashboard pasa y el smoke test con IA apagada no envía archivos ni realiza llamadas externas. El detector visual Impeccable no se ejecutó porque requiere una página conectada por CDP.
- Se cargó el `.env` local de VERA sin imprimir valores; se mapearon los alias de CodeLoom (`LLM_API_KEY`, `LLM_PROVIDER`, `AZURE_OPENAI_*`, `AZURE_OPENAI_DEPLOYMENT`) y se instalaron los SDK opcionales.
- Prueba real autorizada contra Azure OpenAI: el proveedor respondió y recibió un dossier de 16 archivos; una corrida quedó `llm-degraded` por formatos variables de la respuesta y luego se corrigió el guard para normalizar rutas con línea, evidencia textual, confianza cualitativa y verificaciones textuales.
- Nueva prueba real: modo `llm`, proveedor `azure_openai`, 16 archivos enviados, sin advertencias; esa corrida no propuso cambios. La API quedó reiniciada en `127.0.0.1:8765` con IA habilitada para la prueba del usuario.
- Verificación final actualizada: `40 passed, 3 xfailed`, build frontend correcto y `/health` responde `status=ok`.
- Se corrigió el fallo reportado en la detección de rutas: `WebMapper` pasaba un `frozenset` directamente a `str.endswith`; ahora usa una tupla de sufijos y tiene regresión para `pages/index.tsx`. Verificación actualizada: `41 passed, 3 xfailed`; API reiniciada y `/health` responde `status=ok`.
- Se registro, aprobó y ejecutó `T-20261202-004` para la Fase 8: diagnóstico accionable y comprensión del proyecto. Gate aprobado: `8c4c7b3d-8bde-4d53-9e7f-4a14d6f7c9a2`.
- Se agregó un grafo de imports con aliases, extensiones, índices, entrypoints y confianza; la corrida real de Research ya no marca `src/screens/Oferta/index.ts` como huérfano.
- Cada hallazgo de calidad, usabilidad, seguridad y mejora conserva descripción, impacto, evidencia, origen y verificación; la flecha abre un drawer de detalle.
- Seguridad ahora separa scanner de código fuente completado, advisories/CVE no evaluados y exposición runtime no evaluada. El cero solo aplica al scanner ejecutado.
- Se detectan checks permitidos y aparecen en Verificaciones; su ejecución requiere confirmación explícita y corre en una copia descartable con timeout, salida, código y duración trazables.
- Escalabilidad agrega fan-in/fan-out, hotspots, imports no resueltos y benchmark separado. Skills y agentes muestran descripción, uso, permisos y estado.
- La corrida real final de Research registró 143 archivos fuente, 9 candidatos de calidad, 3 de usabilidad, 12 mejoras, 7 candidatos de grafo, 4 checks no ejecutados, 0 hallazgos de patrones de seguridad y 3 áreas de seguridad no evaluadas.
- Verificación Fase 8: `21 passed` en suites de análisis/dashboard/security/sandbox, `npm run build` pasa, detector Impeccable devuelve `[]`, API responde y la corrida real completó.
- Se ejecutó `T-20261202-005`: el dashboard permite borrar snapshots/métricas/evidencia/uploads de VERA sin tocar proyectos fuente y descargar la corrida actual en JSON, XML o Markdown.
- Los informes marcan `apply_mode: manual_review` y contienen mejoras con archivo, línea, impacto y verificación; no se presentan como parches ejecutables.
- Verificación de exportación: los tres formatos responden con `Content-Disposition: attachment`; DELETE sin `confirm=true` responde `400` y no borra la corrida.
- Se aprobo y ejecuto `T-20261202-003`: analisis profundo estatico y dashboard comprensible.
- La corrida real de `Research` registro 143 archivos fuente, 2 carpetas generadas excluidas, 25 rutas, 18 endpoints, 0 hallazgos de seguridad de codigo fuente, 43 candidatos de calidad, 3 de usabilidad y 46 mejoras.
- La reproduccion, tests, lint, typecheck, build y advisories/CVE quedan explicitamente como no evaluados o no consultados cuando corresponde.
- El Home ya no presenta una tabla vacia de bugs reproducidos: muestra hallazgos que requieren atencion y separa capacidades de VERA del estado del proyecto.
- Verificacion: `npm run build` pasa; `pytest` devuelve 28 passed y 3 xfailed; API y Vite responden 200; detector Impeccable sin hallazgos.
- Fase 7.1 ejecutada: se agregó entrada por ruta y por botón de carpeta, upload seguro, detección inicial de stack y corridas separadas; la prueba end-to-end completó ambas modalidades.
- La Fase 7.1 admite ruta local o carpeta seleccionada; el upload usa copia temporal y no expone la ruta absoluta del equipo.
- Tarea completada: `T-20261202-002` — entrada y análisis inicial de proyectos reales.
- El piloto usa Python compatible con 3.12–3.14 + pytest, sin red ni dependencias runtime externas.
- La Fase 7 recomienda React/TypeScript para la UI y mantiene el análisis/orquestación en Python; la UI está en `dashboard/frontend/`.
- Se registró `T-20261202-002` para la Fase 7.1: entrada y análisis de proyectos reales.
- Se registró `T-20261202-003` para la Fase 7.2: análisis profundo y dashboard comprensible.
- Se creó la propuesta `5f0a44d8-4be3-4e11-9a6d-2b5f0e8b7d31` en `gates/pending/`; todavía no se ejecutó.
- Se creó la propuesta `7b0c3d8e-6d66-4e2d-bb28-8f1f6c21a902` en `gates/pending/`; queda pendiente de aprobación antes de implementar la entrada de proyectos reales.
- Se registró `T-20261202-006` para la Fase 9: ejecución real, pruebas de runtime y bugs reproducibles.
- Se preparó la propuesta `b6a2d7e4-3c91-4f20-9b8e-6d5a1c7f2e44` en `gates/pending/`; requiere aprobación humana antes de iniciar procesos del proyecto analizado.
- La revisión del informe de TELMA confirmó que la Fase 9 es necesaria: el scanner incluyó `telma-backend/venv`, no detectó el monorepo anidado y no ejecutó backend, frontend, tests ni flujos browser.
- Se aprobó y ejecutó `T-20261202-006`: Fase 9 de ejecución real, runtime y bugs reproducibles.
- El detector ahora separa `telma-backend` y `telma-frontend`, excluye `venv`, `node_modules`, `.next`, `.tmp`, `reducto-out`, caches y builds, y conserva el alcance funcional dentro de `app`, `src`, `features`, `components` y rutas equivalentes.
- La corrida real de TELMA analizó 210 archivos de fuente, excluyó 13 carpetas generadas, encontró 5 hallazgos de seguridad de código fuente, 70 candidatos de calidad, 3 de usabilidad, 4 checks y 2 servicios runtime.
- Se ejecutaron 45 tests de backend: 43 pasaron y 2 fallaron reproduciblemente. VERA registró dos bugs funcionales estables: contrato de respuesta del asistente de centrales y reconstrucción de nombre de calle en CSV.
- Se ejecutaron 219 tests del frontend: 45 suites pasaron; el build pasó; el lint falló por `components/buttons/CancelButton.tsx` (`@typescript-eslint/no-empty-object-type`). Ese fallo queda como evidencia de check, no como bug funcional.
- Backend FastAPI y frontend Next se iniciaron en copias descartables, respondieron HTTP y fueron detenidos después de la observación. El proceso-copy declara `security_boundary=false` porque Docker no está disponible.
- La métrica de bugs y reproducción se recalcula a partir de resultados reales; repetir checks reemplaza evidencia obsoleta y no duplica bugs. Los flujos browser interactivos quedan declarados como no evaluados: esta fase implementa readiness HTTP, no automatización Playwright.
- Verificación final: `34 passed, 3 xfailed` en VERA; `npm run build` del dashboard pasa; detector Impeccable sin hallazgos regex en `dashboard/frontend/src`.
- Se agregó progreso de análisis en vivo al modal: el backend publica fases, porcentaje, contador de etapas, mensaje actual y eventos recientes; el frontend los consulta cada 500 ms y muestra una bitácora legible sin exponer el contenido del código.
- Validación del flujo de progreso: una corrida de `project-pilot/` produjo 10 eventos desde preparación hasta completado, con conteos reales de archivos fuente y archivos revisados por seguridad.
- Se corrigió la generación de mejoras: los marcadores `TODO/FIXME/HACK/XXX` solo se detectan en comentarios, no en strings como `"Mostrar Todo: CTOs"`; las propuestas ahora incluyen cambio concreto, plan, motivo y verificación.
- Nueva corrida de TELMA: el falso positivo de `telma-backend/app/main.py:415` desapareció; las propuestas restantes apuntan a comentarios reales y la suite completa de VERA queda en `35 passed, 3 xfailed`.
- Se aprobó y ejecutó `T-20261202-009`: Fase 11 de benchmarks reales de rendimiento.
- Se detectan benchmarks locales declarados por `npm run benchmark`, `npm run bench`, `npm run perf`, `npm run performance` y scripts Python `benchmark.py`, `bench.py` o `performance.py`.
- La ejecución requiere confirmación explícita, usa una copia descartable del proyecto, timeout de 300 segundos y salida limitada; no usa producción ni red por defecto y declara `security_boundary=false` cuando corre con process-copy.
- El resultado separa `not_configured`, `detected_not_executed`, `blocked`, `completed`, `completed_without_metrics`, `failed` y `timeout`. Solo una línea `VERA_BENCHMARK_JSON` del benchmark puede aportar throughput, errores, p50, p95, p99, memoria y resultados por tamaño.
- El dashboard agregó una acción visible para ejecutar benchmarks y explica por qué no hay medición cuando el proyecto no declara uno; la sección separa escalabilidad estructural de rendimiento ejecutado.
- El informe Markdown ahora incluye el estado, interpretación y métricas del benchmark; JSON y XML ya transportaban el snapshot completo.
- Verificación Fase 11: `44 passed, 3 xfailed`, `npm run build` del dashboard pasa y la API fue reiniciada en `127.0.0.1:8765`.
- Se aprobó y ejecutó `T-20261203-001`: Fase 12 de repositorios remotos y diffs accionables.
- Se agregaron adaptadores GitHub/GitLab de solo lectura con tokens únicamente en backend, soporte de `.env` local, límites de respuesta y errores normalizados sin credenciales.
- VERA puede listar repositorios autorizados, comparar referencias base/head, descargar un archive temporal, excluir dependencias/artefactos y analizar únicamente sin ejecutar código remoto.
- Se agregó `RemoteView` al dashboard: conexión, repositorio, referencias, diff por archivo/hunk/línea, resumen y hallazgos vinculados a archivos modificados.
- Se agregó `integrations/README.md` con scopes mínimos y configuración; `dashboard/data/remote-analysis.json` queda excluido de Git por contener evidencia potencialmente privada.
- Se agregó el asesor de refactorización para `Archivo grande`: detecta React/TypeScript, Python, Node/JavaScript u otros stacks y muestra plan, archivos candidatos, criterio de separación, ejemplo ilustrativo y verificación sin aplicar cambios.
- No se habilitaron push, merge, commits, ramas, PR/MR ni comentarios remotos. La etapa IA no se activa automáticamente sobre código remoto.
- Verificación Fase 12: `53 passed, 3 xfailed`, `npm run build` del dashboard pasa, `/health` responde `status=ok` y los proveedores aparecen como `read_only`/`not_configured` sin tokens configurados.
- Se reorganizó el modal inicial de análisis en tres fases: origen (carpeta, ruta o repositorio), configuración específica y lectura con logger/progreso. Las tres rutas conservan el nombre visible opcional; repositorio reutiliza GitHub/GitLab y permite base/head.
- Se corrigió el caso de análisis remoto sin corridas locales: el frontend ahora detecta `/api/remote-analysis` cuando `/api/dashboard` devuelve 404 y abre el resultado remoto en lugar de mostrar un dashboard vacío. El backend seguía sano (`status=ok`, `runs=0`).
- Se registró `T-20261204-002`: sincronización automática del backlog GRAPH con un Jira personal.
- Se preparó la propuesta `deaa3c82-e711-48a6-b813-efd45ed1a484` en `gates/pending/` (severidad `critical`: llamadas externas con efectos laterales + nueva acción `jira_task_sync` en `policy.yml`). Diseño recomendado: script REST con stdlib + hook PostToolUse no bloqueante + comando `#jira-sync`; `tasks.md` sigue siendo la fuente de verdad. Pendiente de aprobación y de credenciales en `.env`; todavía no se ejecutó nada contra Jira.
- El usuario aprobó el gate `deaa3c82` (movido a `approved/`). Se ejecutó `T-20261204-002` como executor: módulo `integrations/jira/` (config, cliente REST, parser del backlog, motor de sync, CLI y hook), `jira_task_sync: low` en `policy.yml`, regla en `AGENTS.md`, sección Jira en `integrations/README.md` y nodo `integrations/jira` en knowledge. Detalle en `history/2026-12-04-jira-task-sync.md`.
- Verificación de T-20261204-002: 18 tests de Jira pasan, suite completa `84 passed, 3 xfailed`; `--check` contra el espacio real VERA OK (tipo Tarea, columnas Por hacer / En curso / Listo); `--dry-run` sin escrituras. Falta el visto bueno del usuario para la primera sincronización real y para activar el hook.
- Tarea completada: `T-20261204-002` — sincronización GRAPH → Jira en producción. Primera corrida real con `--backfill`: VERA-1 a VERA-21 (20 históricas en Listo, cada una con su comentario de progreso). La segunda corrida no hizo ninguna llamada. El hook PostToolUse de `.claude/settings.json` se disparó solo al editar `tasks.md` y subió la nota a VERA-11 en segundo plano. Al marcar esta tarea `[x]`, VERA-11 pasa a Listo sin intervención.
- Se registró `T-20261204-003` (pedido del usuario vía `#task`): sincronización bidireccional con Jira, es decir, traer a `tasks.md` los movimientos manuales del tablero y las tareas creadas o asignadas al usuario. El hook la creó sola en Jira como VERA-22. Al ejecutarla requiere gate, porque agrega escrituras de Jira hacia `tasks.md`.
- Se registró `T-20261204-004`, ya redactada con el formato propuesto: formato profesional para las tareas y actualización de su redacción en Jira. Propuesta `e5acb67b-60c7-4058-8545-f14427a8608c` en `gates/pending/` (severidad `high`: toca `AGENTS.md` y amplía el alcance de `jira_task_sync` en `policy.yml`). Pendiente de aprobación.
- Tarea completada: `T-20261204-004`, formato profesional de tareas (gate `e5acb67b`). Plantilla en `.agents/graph/templates/task-template.md`, regla en `AGENTS.md` y descripción de Jira por secciones con actualización automática de título y descripción (23 issues refrescados). `T-20261204-003` reescrita con el formato nuevo.
- Tarea completada: `T-20261204-003`, lectura del tablero de Jira hacia el backlog (gate `2f1dddb7`). El backlog local manda: una tarjeta movida en Jira deja una nota `Jira:` y no se revierte. Se importa lo que está a nombre del usuario en todos sus espacios (los ajenos a VERA quedan de solo lectura) y las tareas con `parent` se crean como subtareas. KAN-1 se importó como `T-20261204-005`. Verificación: 32 tests de Jira, suite `98 passed, 3 xfailed`, corrida real "al día" en la segunda pasada. Detalle en `history/2026-12-04-jira-pull-y-formato.md`.
- Se registró `T-20261204-006` (pedido del usuario vía `#task`): reemplazar el `window.confirm` de borrado del historial (`clearAnalyses` en `dashboard/frontend/src/App.tsx`) por un modal del dashboard. Tiene dos preguntas abiertas (texto de los botones y título del modal) que hay que responder antes de `#run`.
- Primera verificación real de la lectura del tablero: el usuario movió VERA-22 a "En curso" en Jira. La tarea `T-20261204-003` recibió la nota `Jira:`, siguió como completada en el backlog y la tarjeta no se revirtió.
- `#done T-20261204-003`: la tarea ya estaba completada en el backlog, y el usuario confirmó ese estado después de mover VERA-22 a "En curso" en Jira. Se volvió a aplicar el estado local en Jira (VERA-22: En curso → Listo) limpiando el estado sincronizado de esa tarea en `jira-map.json` y corriendo `--task T-20261204-003`.
- `T-20261204-006`: el usuario respondió las preguntas abiertas (botones «Borrar historial», destacado como destructivo, y «Cancelar»; título «Borrar historial»), que quedaron como `decisions`. Se pidió `#run` y se preparó la propuesta `gates/pending/2026-12-04-modal-borrar-historial.yml` (severidad medium: edita el frontend).
- Se registró `T-20261204-007` (pedido del usuario vía `#task`): asignar un responsable a cada tarea y mostrarlo en su tarjeta de Jira (por defecto, el usuario de la integración, o una persona del equipo indicada por email). Antes se leyó el tablero: las 24 tarjetas de VERA están sin asignar. Tiene 5 preguntas abiertas que hay que responder antes de `#run`.
- `T-20261204-007`: el usuario respondió las 5 preguntas (campo nativo «Persona asignada»; usuario por defecto = cuenta de `JIRA_EMAIL`; se asignan también las existentes; si el email no existe, va al usuario por defecto; los cambios hechos en Jira dejan una nota). Quedaron como `decisions` y se preparó `gates/pending/2026-12-04-jira-responsable.yml` (high).
- `T-20261204-006` implementada (gate `89bf6148`): modal `ConfirmClearDialog` en lugar de `window.confirm`, botón destructivo `.danger-button.solid`, foco en Cancelar y Escape para cancelar. `npm run build` correcto. Primera tarea ejecutada con el flujo nuevo: pasó a «Tareas en curso» (VERA-24 → En curso) y espera la prueba del usuario y la confirmación de `#done`. Detalle en `history/2026-12-04-modal-borrar-historial.md`.
- Se registró `T-20261204-008` (pedido del usuario: «la mejora del run hacela»): `#run` con paso por en curso y confirmación de `#done`, más el atajo `#subtask`. Propuesta en `gates/pending/2026-12-04-run-en-curso-y-subtask.yml` (high, porque cambia reglas de `AGENTS.md`).
- Tarea completada: `T-20261204-006` (modal de borrado del historial). El usuario la marcó `[x]` a mano en `tasks.md` y se tomó como su `#done`. La sincronización pasó VERA-24 a Listo.
- `T-20261204-008` ejecutada (gate `beb87bbe`): ciclo de ejecución en `AGENTS.md` (`#run` → en curso → pregunta de `#done`; `#run-all` pregunta una vez al final) y atajo `#subtask`. Queda en curso hasta que el usuario confirme el `#done`.
- `T-20261204-007` ejecutada (gate `d9145787`): responsable como «Persona asignada» (por defecto la cuenta de `JIRA_EMAIL`, o `assignee: <email>`), con vuelta al usuario por defecto y aviso, y nota `Jira:` ante reasignaciones en el tablero. 26/26 tarjetas asignadas, 41 tests de Jira, suite `107 passed, 3 xfailed`. Queda en curso hasta que el usuario confirme el `#done`. Detalle en `history/2026-12-04-jira-responsable-y-ciclo-run.md`.
- Tareas completadas por `#done` del usuario: `T-20261204-007` (responsable en las tarjetas) y `T-20261204-008` (ciclo de `#run` con en curso y confirmación de `#done`, más `#subtask`). Es la primera vez que se cierra con el flujo nuevo: ejecución → pregunta → confirmación del usuario.
- `#skip T-20261204-005`: tarea importada de KAN-1 ("VERA", espacio "Mi espacio de Kanban") salteada con motivo "era una prueba". Se movió a «Tareas salteadas». Como es de otro espacio (solo lectura), la sincronización no toca KAN-1 en Jira: si se quiere cerrar allá, se hace a mano.
- Se registró `T-20261204-009` (pedido del usuario vía `#task`): sistema de variables de diseño en el root del CSS y separación de estilos por responsabilidad, con la guía de Impeccable. Análisis previo de `styles.css`: 2271 líneas, 11 variables de color (257 usos), 67 hex sueltos (104 usos), 35 combinaciones de font, 15 tamaños, 101 espaciados, 6 sombras, 5 z-index; border-radius casi no se usa (diseño de esquinas rectas). Tiene 5 preguntas abiertas antes de `#run`.
- `T-20261204-009`: el usuario respondió 5 de las preguntas (escala de border-radius sí; display no se tokeniza y se documentan patrones de layout; CSS dividido en archivos; se aceptan cambios mínimos de tono; medidas en rem). Quedó abierta una sola: si también se divide `App.tsx`. Propuesta en `gates/pending/2026-12-04-design-tokens-dashboard.yml` (medium), con tokens en dos capas (paleta y semánticos) y `DESIGN.md` en formato Impeccable.
- Se registró `T-20261204-010` (pedido del usuario vía `#task`): dividir `App.tsx` en componentes, hooks, interfaces y servicios. El análisis previo encontró 23 componentes, 22 `fetch()` inline, ningún hook propio, tipos duplicados con `AnalyzeProjectDialog.tsx` y unas 230 líneas sin uso (`AnalyzeDialog`, `AnalyzeProjectDialog` y `AnalysisProgress` en `App.tsx`). Tiene 3 preguntas abiertas.
- `#run T-20261204-009`: la pregunta abierta quedó resuelta por el propio usuario al crear `T-20261204-010` (dividir `App.tsx` va aparte). Gate `a30fc253` aprobado. Tarea movida a «Tareas en curso».
- `T-20261204-009` ejecutada (gate `a30fc253`, con la guía Impeccable): tokens en dos capas en `src/styles/tokens.css`, CSS separado en base/layout/17 componentes/responsive, medidas en rem, `DESIGN.md` en la raíz (Creative North Star "El Laboratorio Nocturno", acento "Lima Señal", componentes "técnicos y directos") y `.impeccable/design.json`. Verificación: 1338 declaraciones idénticas, 28 usos de color unificados con ΔE ≤ 2.86, 0 diferencias no admitidas, 0 hex fuera de tokens, 0 conflictos de cascada (uno real resuelto separando `analyze-dialog.css`), build OK. Queda en curso hasta el `#done` del usuario. Detalle en `history/2026-12-04-design-tokens-dashboard.md`; herramientas en `.tmp/t-009-tokens/`.
- Tarea completada por `#done` del usuario: `T-20261204-009` (tokens de diseño, CSS separado por responsabilidad y `DESIGN.md`). Se marcó `[x]` en «Tareas en curso»; la sincronización pasa VERA-27 a Listo.
- `T-20261204-010` ejecutada (gate `89341087`): `App.tsx` pasó de 2950 a 183 líneas y solo compone la página. El frontend quedó en `interfaces/`, `constants/`, `utils/`, `services/` (único lugar con `fetch()`), 6 hooks propios y `components/<sección>/` con un componente por archivo (50 archivos). Se eliminó el código sin uso y se corrigieron los dos textos con la codificación rota. Verificación: build y `tsc --noUnusedLocals` OK, 0 exports huérfanos, DOM idéntico entre la versión vieja y la nueva en 25 estados y 6 flujos remotos (mismas llamadas a la API, 0 errores de consola). Ejecutar un check y borrar el historial quedan para la prueba manual: el clasificador de permisos bloqueó la prueba automática. Respaldo en `.tmp/t-010-backup/` (no se commiteó). Queda en curso hasta el `#done` del usuario. Detalle en `history/2026-12-04-dividir-app-tsx.md`.

## Sesión 2026-12-09 - `#run T-20261209-001` (plugin Jira reutilizable)

- Se ejecutó el gate `680d512c-8ff9-4a03-bf47-ceb6c12f4a4c` aprobado por el usuario.
- El motor Jira, OAuth/API token, mappings, estados, responsables, comentarios, subtareas, backfill y CLI se extrajeron a `plugins/jira_sync/`.
- `integrations/jira/` queda como capa fina de compatibilidad para VERA; GRAPH es opcional mediante `GraphMarkdownAdapter` y `tasks.md`/`progress.md`.
- Se agregó `JsonBacklogAdapter` y contratos `BacklogAdapter`/`CardProvider` para permitir otros formatos y proveedores sin rutas hardcodeadas de VERA.
- Se agregó empaquetado Python, README, CLI independiente y tests de uso sin GRAPH. El wheel `vera_jira_sync-0.1.0` se construyó correctamente.
- Verificación: `compileall`, smoke tests de adaptadores y dry-run sin escrituras; `plugins.jira_sync --check` confirmó OAuth contra el sitio real en solo lectura.
- La suite pytest completa queda pendiente porque los intérpretes disponibles no tienen pytest instalado.
- Detalle: `history/2026-12-09-jira-plugin-extraction.md`.

## Sesión 2026-12-04 - migración Jira a OAuth 2.0 3LO
- Se ejecutó el gate `17744d10-ba67-47de-a898-80c059ab392e` aprobado por el usuario.
- La integración Jira ahora soporta OAuth 2.0 Authorization Code / 3LO con callback local, descubrimiento de cloud ID, refresh y rotación segura del refresh token.
- El cliente REST usa Bearer contra `api.atlassian.com/ex/jira/<cloud-id>` y conserva API Token solo como compatibilidad explícita.
- Se agregó `--reinitialize-site`: respalda el mapping histórico y reinicia solo el proyecto para evitar mezclar mappings del Jira anterior con `one-atlas-csoh.atlassian.net`.
- Se documentó el flujo `oauth login -> --check -> --dry-run -> sincronización real`; no se escribió Jira todavía.
- Verificación: `112 passed, 3 xfailed`, `compileall` correcto.
- Pendiente operativo: registrar la app OAuth en Atlassian Developer Console, completar `.env`, ejecutar login, revisar `--dry-run --backfill` y recién después confirmar la primera escritura real.

## Para retomar (corte de sesión 2026-12-04, el usuario apaga la máquina)
- **Cerrada:** `T-20261204-009` (tokens y DESIGN.md), confirmada con `#done` por el usuario.
- **Cerrada:** `T-20261204-010` (dividir `App.tsx`). Está ejecutada, verificada y confirmada con `#done` por el usuario.
- **Sugerencias de Impeccable para una tarea futura de pulido:** quitar eyebrows y bordes de un solo lado. No se pidieron.
- Archivo suelto inofensivo para borrar: `dashboard/frontend/src/.agents/` (estado del circuit breaker creado por los hooks).

## Sesión 2026-12-04 - `#run T-20261204-011` (OAuth local de Jira)
- `#run T-20261204-011` (gate `17744d10`): tarea movida a «Tareas en curso».
- Callback local corregido en `integrations/jira/oauth.py`: puerto exclusivo (sin `SO_REUSEADDR`, con `SO_EXCLUSIVEADDRUSE` en Windows) y error `oauth_port_busy` si está ocupado; ignora pedidos fuera del path (favicon) y callbacks con `state` de sesiones anteriores sin abortar.
- El primer login falló porque Atlassian no devolvió refresh token: faltaba el scope `offline_access`. Ahora el login lo pide siempre y el error distingue `oauth_missing_refresh_token`.
- Segundo login correcto: `JIRA_CLOUD_ID` y `JIRA_OAUTH_REFRESH_TOKEN` guardados en `.env` (no se muestran).
- `--check` OK contra `one-atlas-csoh.atlassian.net`, espacio VERA; ahora muestra «Autenticación: OAuth 2.0 (3LO)».
- `--dry-run --backfill`: 38 acciones simuladas, ninguna borra ni modifica VERA-1 a VERA-8. Importaría VERA-1..8 a `tasks.md` como pendientes (T-20261204-012..019) y crearía 30 tarjetas nuevas. También crearía `T-20261204-005` (KAN-1, salteada, de otro espacio) como tarjeta «VERA». `jira-map.json` sin cambios.
- Tests: `115 passed, 3 xfailed` (2 tests nuevos del callback).
- Pendiente: revisión humana del dry-run antes de la primera sincronización real.
- Primera sincronización real ejecutada por el hook al registrar el `#run` en este archivo, antes de la revisión humana del dry-run prevista por el gate (error del agente: no desactivó `JIRA_SYNC_ENABLED` antes de escribir). Sin borrados: se crearon VERA-9 a VERA-38 y se importaron las 8 tarjetas de onboarding a `tasks.md`.
- Tarea completada por `#done` del usuario: `T-20261204-011` (OAuth local de Jira). Se marcó `[x]` en «Tareas en curso»; la sincronización pasa VERA-22 a Listo.
- El usuario pidió borrar las tarjetas de onboarding VERA-1 a VERA-8: es una escritura `critical` fuera del alcance de la sincronización, así que se propuso un gate en `gates/pending/`.
- Gate `59d1311d` aprobado por el usuario y ejecutado: con `JIRA_SYNC_ENABLED=false` durante la operación, se verificó que las 8 tarjetas de onboarding fueran del espacio VERA, sin etiquetas `graph-*` ni subtareas, y que las épicas VERA-1 a VERA-3 solo contuvieran a VERA-4..8. Se borraron VERA-1 a VERA-8 en Jira (hijas primero) y se quitaron sus 8 tareas importadas de `tasks.md` y del mapping (respaldo en `jira-map.backup-2026-12-04-pre-borrado-onboarding.json`). Sincronización reactivada; `--dry-run --backfill`: «ya están al día». En Jira quedan 30 tarjetas, VERA-9 a VERA-38.
