# Análisis local de seguridad

La Fase 3 implementa un scanner local que:

- inventaría dependencias de `pyproject.toml`;
- detecta patrones de secretos, claves privadas, `shell=True`, `os.system`,
  `eval/exec` y configuraciones peligrosas;
- redacta los valores sensibles en la evidencia;
- asigna severidad, confianza, estado y recomendación;
- no ejecuta el código analizado ni usa red;
- no afirma CVEs sin una base de advisories disponible.

Los hallazgos heurísticos tienen estado `suspected` y deben ser revisados.
