# Cliente sintetico de VERA

## Perfil

Soy un lider tecnico que recibe un repositorio desconocido y necesita saber:

- que contiene y que se analizo;
- que se ejecuto y con que evidencia;
- que fallo realmente;
- que quedo bloqueado por dependencias, permisos o red;
- que debe arreglar primero;
- como verificar que el arreglo funciono.

No debo instalar dependencias ni modificar el proyecto original para que VERA pueda analizarlo.

## Criterios de aceptacion P0

- Un proyecto sin `node_modules` no aparece como fallo de codigo: queda bloqueado por dependencias y ofrece preparacion temporal.
- `build`, `lint` y `test` conservan comando, cwd, gestor, lockfile, stdout, stderr, codigo de salida, duracion y aislamiento.
- Un test fallido puede crear un bug reproducible solo cuando existe evidencia concreta; un build o lint fallido no se convierte automaticamente en bug funcional.
- Home y cada seccion se actualizan despues de ejecutar una accion.
- La ausencia de tests, advisories o runtime se muestra como no evaluada, nunca como seguridad o calidad completa.
- Ninguna preparacion o ejecucion modifica el proyecto original.

## Estados que el cliente debe entender

`Comprobado`, `Fallo del proyecto`, `Bloqueado por dependencias`, `Bloqueado por permisos`, `No ejecutado`, `No evaluado` y `Candidato heuristico`.

## Regla de confianza

VERA debe cerrar el circuito:

```text
Deteccion -> plan -> autorizacion -> preparacion -> ejecucion -> evidencia -> accion -> verificacion
```

Si una etapa no ocurre, el dashboard debe decirlo y ofrecer el siguiente paso posible.
