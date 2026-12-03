# Fase 7.1 — entrada y análisis de proyectos reales

## Qué se hizo

- Se reemplazó el flujo exclusivo de `project-pilot` por una entrada general de proyecto local.
- Se agregó `dashboard/project_analysis.py` con validación de rutas, detección inicial de stack y snapshot por `project_id`/`run_id`.
- Se agregó `POST /api/analyses` para analizar una carpeta por ruta en modo lectura.
- Se agregó `POST /api/analyses/upload` para recibir una carpeta seleccionada con `webkitdirectory`.
- Se agregó el botón `＋ Analizar proyecto` y el botón `⌁ Buscar carpeta` dentro del modal.
- Las cargas se almacenan en `dashboard/data/uploads/` como copia temporal de análisis; no modifican el proyecto original.
- Se excluyen `.git`, `.venv`, `node_modules`, `__pycache__`, `.pytest_cache`, `dist` y `build`.
- Se mantiene el límite de 128 MiB, límite de 5000 archivos, lectura sin red y sin comandos arbitrarios.

## Verificaciones

- Tests nuevos de entrada/proyecto: `3 passed`.
- Build frontend: `npm run build` correcto.
- Detector de impeccable: sin hallazgos en `App.tsx` y `styles.css`.
- Corrida por ruta: completada con `project_id=project-8d508a0aef16`.
- Corrida por carpeta cargada: completada con `2` archivos y `project_id=project-a64f0240cfa5`.
- API: `200`, `runs=4`.
- Vite: `200`.

## Límites

- El navegador entrega archivos y estructura relativa, no la ruta absoluta; el upload analiza una copia local temporal.
- La primera corrida de proyectos reales es estática: detecta tests, pero no los ejecuta automáticamente.
- La reproducción automática de bugs y benchmarks requiere adaptadores por stack/proyecto.
- El sandbox continúa declarando `security_boundary=false` porque Docker no está disponible.
