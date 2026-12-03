# Fase 2 — sandbox y ejecución controlada

## Qué se hizo

- Se creó `sandbox/` como módulo Python estándar, sin dependencias runtime adicionales.
- Se implementó una allowlist de ejecutables y prefijos de argumentos.
- Se prohibió `shell=True` y se ejecuta con `stdin=DEVNULL`.
- Se valida el workspace y se rechazan symlinks.
- Cada ejecución usa una copia temporal descartable.
- Se construye un entorno mínimo y no se heredan variables arbitrarias ni secretos.
- Se aplican timeout y límite de salida con terminación del proceso.
- Cada resultado conserva comando, estado, salida, duración, timestamps y controles aplicados.
- Se documentó explícitamente que `process-copy` no es una frontera de seguridad fuerte.
- Se agregaron tests de allowlist, rutas, copia, entorno, timeout y límite de salida.

## Verificaciones

- Tests del sandbox: `10 passed`.
- Tests del proyecto piloto: `3 passed, 3 xfailed`.
- Ejecución del piloto dentro del sandbox: `return_code=0`, `status=completed`, `workspace_discarded=true`.
- Docker: no disponible en la máquina.

## Riesgo residual

Sin Docker u otra sandbox de sistema, un proceso Python todavía podría intentar
acceder a rutas del host. Por eso el resultado marca `security_boundary=false`.
No se debe ejecutar código no confiable en este modo. La Fase 2 queda completa
como contrato y fallback operativo; la frontera de seguridad fuerte queda
pendiente de un adaptador Docker verificable.
