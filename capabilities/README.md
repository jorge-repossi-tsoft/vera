# Inventario de skills y agentes

El inventario lee únicamente manifests y registros locales. No ejecuta skills,
no instala plugins, no activa agentes y no copia credenciales.

La matriz distingue:

- `covered`: existe una capacidad adecuada instalada;
- `partial`: existe algo relacionado, pero falta conexión, validación o alcance;
- `missing`: no se observó una capability suficiente.

Las propuestas de creación de skills/agentes deben permanecer en estado
`proposed` hasta tener revisión humana, permisos mínimos y tests propios.
