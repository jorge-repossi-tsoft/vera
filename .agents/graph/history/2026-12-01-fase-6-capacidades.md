# Fase 6 — skills y agentes

## Qué se hizo

- Se creó `capabilities/` para leer manifests de skills y registros de agentes sin ejecutarlos.
- Se inspeccionaron los roots locales de `.codex/skills`, `.agents/skills`, plugins cacheados y `.agents/roles` del proyecto.
- Se normalizaron nombre, versión, ubicación, descripción, tags de capability y permisos observados.
- Se registraron los roles GRAPH `planner`, `executor` y `reviewer`.
- Se generó `capabilities/inventory.json` con el resumen real de la máquina.
- Se compararon las necesidades de las Fases 0–5 con las capabilities encontradas.

## Resultados

- Manifests de skills: `60`.
- Nombres únicos: `55`.
- Roles de agente: `3`.
- Capabilities ejecutadas durante el inventario: `0`.
- Dashboard visual: `covered` por `impeccable`, `visualize`, `react-architecture` y `seo-accessibility`.
- Gobernanza de agentes: `covered` por GRAPH y sus roles.
- Jira: `partial`; Atlassian MCP está disponible como opción, pero no instalado/conectado.
- Seguridad especializada, sandbox fuerte y comprensión general de programas: `missing` en skills instaladas; el proyecto ya tiene implementaciones locales para las primeras fases.

## Verificaciones y límites

- Suite: `23 passed, 3 xfailed`.
- `capabilities/inventory.json` parsea correctamente.
- No se instalaron, activaron ni ejecutaron skills o agentes.
- No se recolectaron tokens, contraseñas ni API keys.
- Las tags son inferencias de nombres/descripciones; deben validarse antes de usarlas para automatización.
