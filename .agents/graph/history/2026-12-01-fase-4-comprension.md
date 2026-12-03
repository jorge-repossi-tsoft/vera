# Fase 4 — comprensión, reproducción y clasificación

## Qué se hizo

- Se creó `analysis/mapper.py` para extraer módulos, imports, clases, funciones, líneas y entry points mediante AST.
- Se separaron hechos observados, inferencias y comportamiento no verificado.
- Se definieron contratos JSON para mapa, reproducción y clasificación.
- Se creó `BugReproducer`, que ejecuta los tests conocidos con `--runxfail` dentro del sandbox y no modifica el piloto.
- Se creó `BugClassifier` con reglas versionadas, categorías principales, etiquetas, severidad, confianza, estado y relación con el símbolo fuente.
- Se agregaron tests para el mapa, reproducción, clasificación y contratos.

## Verificaciones

- Suite completa: `18 passed, 3 xfailed`.
- Archivos Python del piloto mapeados: `6` incluyendo tests.
- Símbolos extraídos: `13`.
- Bugs intentados: `3`.
- Bugs reproducidos: `3`.
- Clasificaciones:
  - `BUG-001`: `functional`.
  - `BUG-002`: `data-integrity`.
  - `BUG-003`: `reliability`.
- El archivo fuente del piloto permaneció sin cambios después de las reproducciones.

## Limitaciones

- No se resuelven llamadas dinámicas, imports condicionales ni comportamiento de producción.
- La reproducción utiliza `process-copy` y conserva `security_boundary=false` mientras Docker no esté disponible.
- La clasificación de esta fase usa reglas determinísticas; todavía no incorpora un modelo ni aprendizaje histórico.
