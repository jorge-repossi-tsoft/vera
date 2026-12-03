# Tests del ejecutor seguro

Estos tests comprueban allowlist, directorio de trabajo, copia descartable,
entorno mínimo, timeout, límite de salida y trazabilidad.

El ejecutor local declara `security_boundary=false`: sin Docker no puede
impedir que un proceso Python intente acceder a rutas del host. Este modo sirve
para validar el contrato y los controles operativos; el adaptador Docker será
necesario antes de ejecutar código no confiable.
