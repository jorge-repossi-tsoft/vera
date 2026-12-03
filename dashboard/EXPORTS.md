# Exportar, limpiar y aplicar resultados

## Desde el dashboard

1. Abrí una corrida.
2. Presioná `↓ Informe`.
3. Elegí `JSON`, `XML` o `Markdown`.
4. El navegador descarga un archivo con el identificador de la corrida.

Para empezar desde cero:

1. Presioná `Borrar análisis`.
2. Confirmá la advertencia.
3. VERA elimina sus snapshots, métricas, evidencias y uploads temporales.
4. El proyecto analizado no se modifica.
5. Desde la pantalla vacía presioná `Analizar proyecto` y elegí una ruta o carpeta.

## Qué contiene cada formato

- `JSON`: snapshot completo para automatizaciones o para crear una tarea posterior.
- `XML`: el mismo contenido con estructura XML para integraciones.
- `Markdown`: informe legible para compartir y revisar manualmente.

## Aplicar mejoras a un proyecto

Los informes no son parches ejecutables. Las mejoras incluyen archivo, línea,
descripción, impacto, beneficio esperado y pasos de verificación. El flujo
seguro es:

1. Descargar el JSON o Markdown.
2. Revisar cada propuesta en el proyecto correspondiente.
3. Crear una tarea aprobada con las mejoras elegidas.
4. Aplicar el cambio en una rama o copia del proyecto.
5. Ejecutar los checks autorizados.
6. Volver a analizar el proyecto y comparar la nueva corrida.

También existe el endpoint local:

```text
GET /api/analyses/{run_id}/export?format=json
GET /api/analyses/{run_id}/export?format=xml
GET /api/analyses/{run_id}/export?format=md
```

La limpieza requiere una confirmación explícita:

```text
DELETE /api/analyses
{"confirm": true}
```
