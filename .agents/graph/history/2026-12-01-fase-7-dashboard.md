# Fase 7 — almacén y dashboard

## Qué se hizo

- Se creó `dashboard/` con un almacén SQLite de corridas, métricas y evidencia.
- Se creó un ingestor determinístico que ejecuta una lectura real del piloto usando los analizadores de las Fases 2 a 6.
- Se generó `dashboard/data/dashboard.json` y `dashboard/data/metrics.sqlite3` con la corrida `analysis-20261201T210903Z`.
- Se creó una API local de solo lectura en `dashboard/api.py`.
- Se creó un frontend Vite + React + TypeScript en `dashboard/frontend/`.
- Se implementó Home y las secciones separadas de errores, funcionalidades rotas, bugs, seguridad, vulnerabilidades, escalabilidad, mejoras, skills, agentes y evidencia.
- Se aplicaron semántica HTML, metadata, estados vacíos y responsive según la revisión de accesibilidad.

## Resultados reales

- Corridas persistidas: `1`.
- Métricas expuestas: `10`.
- Bugs reproducidos y clasificados: `3`.
- Hallazgos de seguridad: `0` en `project-pilot/`.
- Skills observadas: `55` nombres únicos.
- Roles de agentes: `3`.
- Propuestas de mejora: `4`.
- Archivos Python analizados: `6`.
- Tasa de reproducción: `100%` sobre `3` intentos.
- Dependencias inventariadas sin advisories: `2`.

## Verificaciones

- Generación del snapshot: correcta.
- API `http://127.0.0.1:8765/health`: `200`, `runs=1`.
- API `http://127.0.0.1:8765/api/dashboard`: `200`.
- Vite `http://127.0.0.1:5173/`: `200`.
- `npm run build`: correcto.
- Detector mecánico de impeccable: sin hallazgos en `App.tsx` y `styles.css`.
- El navegador integrado no pudo abrir la URL porque no había backends disponibles en la sesión.

## Límites

- La tendencia histórica no se calcula con una sola corrida.
- No se consultan advisories externos ni se asignan CVE automáticamente.
- La API y el frontend son locales y de lectura; no ejecutan comandos ni crean issues de Jira.
- La ausencia de Docker continúa registrada como `security_boundary=false`.
