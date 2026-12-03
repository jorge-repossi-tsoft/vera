# Exportación y limpieza de corridas

- Tarea: `T-20261202-005`
- Fecha: 2026-12-02

## Resultado

Se agregaron acciones de producto para comenzar un análisis nuevo y conservar los resultados fuera del dashboard. `Borrar análisis` elimina únicamente snapshots, métricas, evidencia y uploads temporales gestionados por VERA. Los proyectos fuente quedan intactos.

La corrida actual puede descargarse como JSON, XML o Markdown. Los tres formatos incluyen los resultados medidos y las propuestas de mejora; el informe declara que su aplicación requiere revisión, aprobación, ejecución en el proyecto y una nueva corrida.

## Verificación

- `30 passed, 3 xfailed`.
- `npm run build` pasa.
- Detector Impeccable sin hallazgos.
- Los tres endpoints de exportación responden con descarga y extensión correcta.
- La limpieza sin confirmación responde `400` y no elimina datos.
