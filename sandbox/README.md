# Sandbox y ejecutor de comandos

La Fase 2 agrega un ejecutor sin terminal libre. Solo acepta aliases de una
allowlist, ejecuta con `shell=False`, usa un entorno mínimo, copia el workspace
a una carpeta temporal, aplica timeout y limita la salida capturada.

El resultado incluye comando, estado, código de salida, stdout/stderr,
duración, flags de timeout y límite de salida, timestamps y una indicación de
si existe una frontera de seguridad real.

## Límite importante

El modo actual es `process-copy` y `security_boundary=false`. Docker no está
disponible en esta máquina, por lo que este modo no debe utilizarse para
ejecutar código hostil o no confiable. Antes de habilitar ese uso se debe
implementar y verificar un adaptador Docker sin red, sin secretos, sin socket
de Docker, con usuario sin privilegios y con límites de recursos.

## Verificación

Desde la raíz del proyecto, usando el entorno virtual de `project-pilot`:

```powershell
& .\project-pilot\.venv\Scripts\python.exe -m pytest tests\sandbox project-pilot\tests
```
