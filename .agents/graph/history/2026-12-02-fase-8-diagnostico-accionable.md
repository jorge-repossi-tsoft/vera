# Fase 8 — diagnóstico accionable y comprensión del proyecto

- Tarea: `T-20261202-004`
- Gate aprobado: `8c4c7b3d-8bde-4d53-9e7f-4a14d6f7c9a2`
- Fecha: 2026-12-02

## Resultado

Se reemplazaron listas sin contexto por diagnósticos navegables: el análisis conserva un grafo de imports y entrypoints, cada fila abre evidencia e impacto, y las verificaciones detectadas pueden ejecutarse individualmente con confirmación.

La seguridad declara su cobertura real, las capacidades de VERA explican cuándo se usan y la sección de escalabilidad muestra hotspots por fan-in, fan-out e imports no resueltos, sin confundir estructura con benchmark.

## Corrida real de validación

Proyecto: `Research` (`project-188bb949f2dc`)

- 143 archivos fuente
- 9 candidatos de calidad
- 3 candidatos de usabilidad
- 12 mejoras propuestas
- 7 candidatos de grafo; `src/screens/Oferta/index.ts` no fue marcado como huérfano
- 4 checks detectados y no ejecutados
- 0 hallazgos del scanner de patrones de código fuente
- advisories/CVE y exposición runtime: no evaluados

## Verificación

- 21 tests dirigidos pasan.
- `npm run build` del dashboard pasa.
- El detector Impeccable sobre `App.tsx` y `styles.css` devuelve `[]`.
- API local reiniciada en `127.0.0.1:8765` y corrida real completada.

## Límites

No se ejecutaron comandos del proyecto real durante la validación para no iniciar tests o scripts sin una autorización específica. La ejecución queda disponible desde la sección Verificaciones y mantiene salida, código, duración e indicación de aislamiento.
