# Fase 11 — benchmarks reales de rendimiento

- **Tarea:** `T-20261202-009`
- **Gate:** `.agents/graph/gates/approved/2026-12-02-fase-11-benchmarks.yml`
- **Estado:** completada

## Resultado

VERA ahora detecta benchmarks locales autorizables sin confundirlos con escalabilidad estructural. Para Node reconoce scripts `benchmark`, `bench`, `perf` y `performance`; para Python reconoce entrypoints de benchmark explícitos.

La ejecución corre en una copia descartable mediante la política existente del sandbox. No se invoca un shell, se limita el tiempo a 300 segundos, se limita la salida a 256 KiB y se exige `confirm=true`. Un benchmark debe emitir una línea `VERA_BENCHMARK_JSON` para que VERA registre métricas cuantificables; si no lo hace, el resultado queda como `completed_without_metrics`.

El dashboard muestra el estado `No configurado`, `Detectado · no ejecutado`, `Bloqueado`, `Medido` o `Termino sin metricas`, con una acción visible para ejecutar el benchmark. La tarjeta conserva la distinción entre huella estructural, workload y límites de la medición.

## Verificación

- `44 passed, 3 xfailed` en la suite completa.
- `npm run build` correcto en `dashboard/frontend`.
- API reiniciada y `/health` responde `status=ok` en `127.0.0.1:8765`.

## Limitaciones

- No se crea un benchmark automáticamente: el proyecto analizado debe declarar uno.
- El modo `process-copy` no es una frontera de seguridad fuerte; Docker sigue pendiente.
- Sin `VERA_BENCHMARK_JSON`, VERA no inventa throughput, percentiles ni errores.
