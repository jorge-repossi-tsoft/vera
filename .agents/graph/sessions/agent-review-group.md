# Grupo de revision sintetica

El grupo revisa el mismo snapshot sin modificar codigo ni hacer push.

- Cliente sintetico: valida objetivos, lenguaje y criterios de aceptacion.
- Agente de evidencia: separa dependencia faltante, fallo de herramienta y fallo real.
- Agente de arquitectura: propone adaptadores para gestores y stacks sin tocar el proyecto original.
- Agente QA: diseña casos locales/remotos, con y sin lockfile, sin red, con timeout y con resultados reales.

## Reglas de consenso

- Un bug funcional requiere reproduccion real.
- Un build/lint/typecheck fallido es una verificacion fallida, no automaticamente un bug.
- Dos sospechas no convierten una heuristica en confirmacion.
- Todo desacuerdo queda visible como requiere revision.
- Cada recomendacion debe incluir evidencia, riesgo, accion y verificacion.
- Process-copy no se presenta como frontera de seguridad fuerte: el resultado debe conservar `security_boundary=false` hasta disponer de sandbox real.

## Priorizacion

Se usa FMEA/preflight determinista para bloqueos y seguridad. Monte Carlo queda reservado para estimar latencias, tiempos de instalacion o probabilidad de timeout cuando VERA tenga historial medido.
