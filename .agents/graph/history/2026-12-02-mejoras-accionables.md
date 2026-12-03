# Mejoras accionables y falsos positivos

Se corrigió un problema observado en TELMA: el detector de deuda técnica buscaba `TODO`, `FIXME`, `HACK` y `XXX` dentro de cualquier texto. Eso convertía valores como `"Mostrar Todo: CTOs"` en mejoras falsas.

Ahora:

- los marcadores se aceptan solo en líneas de comentario;
- las propuestas incluyen `change`, `plan`, `recommendation` y pasos de verificación;
- una mejora debe conservar archivo y línea de origen;
- la ausencia de un marcador no implica que el código esté libre de problemas: los bugs funcionales se confirman mediante tests, runtime o evidencia específica.

La corrida corregida de TELMA eliminó el falso positivo de `telma-backend/app/main.py:415`. Las mejoras restantes corresponden a comentarios reales y quedan como propuestas de revisión, no como parches automáticos.
