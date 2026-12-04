# Fase 11.1 — benchmark real y resultados comprensibles

- **Tarea:** `T-20261204-001`
- **Gate:** `.agents/graph/gates/approved/2026-12-04-fase-11-1-benchmark-real.yml`
- **Estado:** completada

## Resultado

VERA ahora valida la línea `VERA_BENCHMARK_JSON` sin convertir valores faltantes en cero. Cada métrica conserva fuente, unidad y estado; los resultados registran workload sintético, real o no declarado, objetivo, entradas, archivo/configuración, comando, duración, stdout, stderr, código de salida, aislamiento y frontera de seguridad.

La ejecución separa medición válida, advertencia, contrato inválido, bloqueo, timeout, fallo y advertencia de dependencias Node. Un benchmark sin métricas o sin tipo de workload produce una acción siguiente verificable y no se presenta como bug ni como buen rendimiento.

Las corridas quedan en `benchmark_results` y pueden compararse solo cuando comparten benchmark, tipo de workload y unidades compatibles. Las métricas faltantes, unidades incompatibles y workloads no declarados quedan como no comparables.

El dashboard muestra evidencia, métricas disponibles, advertencias, clasificación de fallo, próximo paso y comparación. Cuando no hay benchmark declarado, conserva una guía copiable con `workload_type` y el contrato de métricas.

## Verificación

- `66 passed, 3 xfailed` en la suite completa.
- `python -m compileall -q dashboard integrations tests` correcto.
- `npm run build` correcto en `dashboard/frontend`.

## Limitaciones

- `process-copy` mantiene `security_boundary=false`; Docker sigue siendo la frontera de seguridad fuerte pendiente.
- Un workload real local no representa automáticamente producción.
- La comparación depende de que el proyecto declare el tipo de workload y emita unidades compatibles.
- La automatización browser/frontend sigue fuera del alcance de esta fase.
