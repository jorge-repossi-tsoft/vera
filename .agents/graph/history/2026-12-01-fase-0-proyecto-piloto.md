# Fase 0 — proyecto piloto

## Qué se hizo

- Se creó `project-pilot/` como aplicación Python compatible con 3.12–3.14.
- Se implementó un dominio determinístico de catálogo y pedidos.
- Se documentaron tres defectos intencionales: `BUG-001`, `BUG-002` y `BUG-003`.
- Se agregaron tests base y tests de defectos conocidos con `xfail(strict=True)`.
- Se definieron cinco contratos JSON: análisis, hallazgo, reproducción, skill/agente y traza.
- Se definieron categorías, severidades, confianza y fórmulas de métricas.
- Se agregó `.gitignore` para no versionar el entorno virtual ni cachés.
- Se indexó el proyecto piloto en el knowledge graph.

## Verificaciones

- Python: `3.14.3` dentro del entorno virtual del piloto.
- pytest: `8.4.2`.
- Contratos y configuración: `7 JSON files parsed`.
- Compilación: `python -m compileall -q src` sin errores.
- Tests: `3 passed, 3 xfailed`.

## Pendientes

- La instalación editable `pip install -e ".[test]"` quedó detenida después de más de dos minutos sin salida; la suite se ejecutó directamente con pytest instalado en el entorno virtual.
- El dashboard y su frontend no forman parte de esta fase.
- La Fase 1 debe inventariar el repositorio y validar el proyecto piloto como entrada.
