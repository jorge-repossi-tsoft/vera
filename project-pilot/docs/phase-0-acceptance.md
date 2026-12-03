# Criterios de aceptación de la Fase 0

La Fase 0 se considera completa cuando se cumplen todos estos puntos:

- [x] Existe un proyecto piloto aislado en `project-pilot/`.
- [x] El proyecto declara Python `>=3.12,<3.15` y pytest 8.x como dependencia de test.
- [x] El dominio es determinístico y no necesita red, secretos ni servicios externos.
- [x] Hay tres defectos intencionales documentados con identificadores estables.
- [x] Hay tests base que describen comportamiento normal.
- [x] Cada defecto tiene un test reproducible marcado como `xfail(strict=True)`.
- [x] Existen contratos JSON para análisis, hallazgos, reproducciones, skills/agentes y trazas.
- [x] Las categorías y severidades iniciales están definidas en JSON.
- [x] Las fórmulas de las métricas iniciales están definidas, incluyendo denominadores y el caso de denominador cero.
- [x] `python -m pytest` pasa en un entorno con pytest instalado.
- [x] La ejecución queda registrada con versión del entorno y resultado.

Verificación realizada el 2026-12-01: Python 3.14.3, pytest 8.4.2, 3 tests pasaron y 3 defectos conocidos quedaron como `xfailed` de forma estricta.
