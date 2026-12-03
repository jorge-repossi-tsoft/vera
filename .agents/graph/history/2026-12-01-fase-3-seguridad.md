# Fase 3 — seguridad y vulnerabilidades

## Qué se hizo

- Se creó `security/` como scanner local sin dependencias runtime adicionales.
- Se implementó inventario de dependencias desde `pyproject.toml`.
- Se agregaron detecciones de secretos, claves privadas, `shell=True`, `os.system`, `eval/exec`, debug habilitado, TLS inseguro y origins wildcard.
- Se redactan valores sensibles antes de guardar evidencia o serializar reportes.
- Los hallazgos se normalizan con ID, categoría, severidad, confianza, estado, archivo, línea, evidencia, herramienta y recomendación.
- Se agregaron fixtures positivos y negativos para controlar falsos positivos.
- El scanner no usa red, no ejecuta el código analizado y no afirma CVEs sin una base de advisories.

## Verificaciones

- Tests de seguridad, sandbox y piloto: `14 passed, 3 xfailed`.
- Análisis real de `project-pilot/`: `0` hallazgos.
- Archivos analizados: `14`.
- Archivos excluidos: `8` artefactos o formatos no incluidos.
- Dependencias inventariadas: `2` (`pytest` opcional y `setuptools` de build), ambas con `advisory_status=not_checked`.
- No se encontraron valores sensibles sin redactar en el reporte de fixtures.

## Limitaciones

- No existe todavía una base local de advisories/CVEs.
- Las reglas de patrones son heurísticas; todos los hallazgos quedan como `suspected`.
- El análisis de dependencias es inventario, no verificación de vulnerabilidades conocidas.
