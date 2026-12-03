# Fase 12 — repositorios remotos y diffs accionables

- **Tarea:** `T-20261203-001`
- **Gate:** `.agents/graph/gates/approved/2026-12-03-fase-12-repositorios-remotos.yml`
- **Estado:** completada

## Resultado

VERA ahora dispone de adaptadores de lectura para GitHub y GitLab. El backend lista repositorios accesibles, compara una referencia base con una referencia objetivo, descarga un archive temporal y normaliza el diff por archivo, hunk y línea.

La copia remota se analiza estáticamente con los componentes existentes. No se ejecuta código descargado, no se activan benchmarks ni tests del repositorio y la etapa IA no se dispara automáticamente sobre código privado. Los tokens se leen únicamente desde variables del backend o `.env` local, no forman parte del snapshot, respuesta, frontend ni logs.

El dashboard incorpora **Repositorios remotos** con selección de proveedor, repositorio, base y head. Muestra archivos cambiados, líneas agregadas/eliminadas, diff, hallazgos de calidad/seguridad y mejoras vinculadas al archivo seleccionado.

También se incorporó un asesor para `Archivo grande`. Según el stack propone separar componentes, hooks y servicios en React/TypeScript; servicios, IO y modelos en Python; controller, service y repository en Node/JavaScript; o módulos cohesivos en otros stacks. El ejemplo es ilustrativo y queda marcado como no aplicado/no verificado.

## Límites explícitos

- No hay push, merge, commits, ramas, PR/MR ni comentarios remotos.
- Los permisos recomendados son lectura mínima: GitHub `Contents: read` y `Metadata: read`; GitLab `read_api` o equivalente de lectura.
- Un repositorio privado puede contener información sensible; el archivo `dashboard/data/remote-analysis.json` queda fuera de Git y debe limpiarse si ya no se necesita.

## Verificación

- `53 passed, 3 xfailed`.
- `npm run build` correcto en `dashboard/frontend`.
- `/health` responde `status=ok` en `127.0.0.1:8765`.
