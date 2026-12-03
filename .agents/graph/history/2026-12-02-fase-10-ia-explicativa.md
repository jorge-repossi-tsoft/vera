# Fase 10 — IA explicativa y propuestas accionables

## Tarea

`T-20261202-008`, gate crítico aprobado antes de integrar una llamada potencial
a un proveedor externo.

## Decisión

Se reutilizó el diseño de la capa LLM de CodeLoom, pero se implementó como
paquete propio de VERA. No se importa `C:/Telefonica/CodeLoom` en tiempo de
ejecución y no se copian claves, `.env` ni configuraciones privadas.

La IA no tiene botón propio en el dashboard. El análisis normal ejecuta la etapa
solo cuando el backend tiene `VERA_LLM_ENABLED=true`; el valor por defecto es
apagado.

## Implementación

- `llm/provider.py`: Azure OpenAI, Anthropic y proveedor simulado para tests.
- `llm/dossier.py`: selección de archivos de código, exclusiones y redacción.
- `llm/guard.py`: evidencia verificable, descarte de contenido inseguro y límites.
- `llm/pipeline.py`: generación, revisión, presupuesto y degradación segura.
- `dashboard/deep_analysis.py`: integración en el snapshot y progreso de etapas IA.
- `dashboard/frontend/src/App.tsx`: resumen visible del modo, consumo y archivos.
- `dashboard/exports.py`: sección IA en el informe Markdown.

La IA interpreta evidencia; no confirma bugs sin ejecución, no ejecuta comandos y
no aplica cambios automáticamente.

## Verificación

- Suite completa: `39 passed, 3 xfailed`.
- Suite completa actualizada: `40 passed, 3 xfailed` después de normalizar las respuestas reales del modelo.
- Build frontend: `npm run build` correcto.
- Smoke test estático: `mode=static`, proveedor `none`, cero archivos enviados.
- Prueba real autorizada: Azure OpenAI respondió, recibió un dossier de 16 archivos y una corrida terminó en modo `llm`; el modelo no generó propuestas en esa corrida concreta.
- Incidente posterior: un proyecto con rutas `pages/` fallaba antes de la IA porque `endswith` recibía un `frozenset`. Se corrigió a `tuple(SOURCE_SUFFIXES)` y se agregó una prueba de regresión.
- Detector visual: no ejecutado porque la herramienta solicitó una página del
  dashboard conectada por CDP; el build TypeScript/Vite sí pasó.
- Verificación posterior: `41 passed, 3 xfailed`; API reiniciada después del fix.

## Límites

La redacción de secretos es heurística. La calidad de propuestas reales y el
costo/latencia del proveedor deben evaluarse con un proyecto autorizado antes
de habilitar la IA en un entorno compartido.
