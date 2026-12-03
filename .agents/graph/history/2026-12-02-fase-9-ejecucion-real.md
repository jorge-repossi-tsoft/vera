# Fase 9 — ejecución real, runtime y bugs reproducibles

## Resultado

Se ejecutó `T-20261202-006` sobre TELMA sin modificar su código fuente.

- Se detectaron las raíces `telma-backend` y `telma-frontend`.
- Se excluyeron `venv`, `node_modules`, `.next`, `.tmp`, `reducto-out`, caches, builds y coverage.
- Se analizaron 210 archivos fuente, con 13 carpetas generadas excluidas.
- Se detectaron 4 verificaciones: pytest backend, test frontend, build frontend y lint frontend.
- Se detectaron 2 servicios runtime: FastAPI y Next.

## Evidencia de ejecución

- Backend: 45 tests, 43 pasados y 2 fallidos.
- Frontend: 45 suites y 219 tests pasados.
- Build frontend: completado.
- Lint frontend: fallido por `components/buttons/CancelButton.tsx`, regla `@typescript-eslint/no-empty-object-type`.
- Runtime backend: proceso listo y respuesta HTTP 404 en `/`, válida como evidencia de que el servidor estaba escuchando.
- Runtime frontend: proceso Next listo y respuesta HTTP 404 en `/`, válida como evidencia de que el servidor estaba escuchando.

Los dos fallos de pytest se registran como bugs funcionales reproducidos con evidencia y recomendaciones. Los fallos de lint se mantienen como evidencia de verificación, no como bugs funcionales.

## Límite declarado

La fase implementa readiness HTTP y detención controlada en copia descartable. No ejecuta todavía flujos browser interactivos con Playwright. La ejecución usa `process-copy` y declara `security_boundary=false` porque Docker no está disponible.
