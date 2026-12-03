# Mejoras y escalabilidad

La Fase 5 separa cuatro cosas que suelen confundirse:

- métricas estáticas observadas;
- benchmarks observados en un entorno concreto;
- propuestas de mejora con riesgo y esfuerzo;
- cambios verificados en una copia temporal.

El piloto no se modifica automáticamente. Las propuestas para corregir los
tres bugs quedan en estado `proposed`; una verificación de bajo riesgo prueba
un cambio de exports solo en una copia y ejecuta los tests de humo.
