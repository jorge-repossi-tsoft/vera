# Comprensión, reproducción y clasificación

La Fase 4 agrega tres salidas separadas:

1. `ProgramMapper`: hechos AST del programa, imports, símbolos y entry points.
2. `BugReproducer`: tests `xfail` forzados mediante `--runxfail` dentro del sandbox.
3. `BugClassifier`: categorías, etiquetas, severidad, confianza, estado y evidencia.

Los resultados separan hechos observados, inferencias y datos no comprobados.
El mapa no intenta resolver llamadas dinámicas ni afirmar comportamiento de
producción.
