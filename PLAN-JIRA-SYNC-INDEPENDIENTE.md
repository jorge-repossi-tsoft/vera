# Plan: `jira-sync` como proyecto independiente

## 1. Objetivo

Crear una librería y CLI independientes de VERA para conectar Jira Cloud con cualquier proyecto que tenga un backlog configurable.

VERA será uno de los primeros consumidores mediante un adaptador GRAPH, pero el núcleo no debe conocer `tasks.md`, `.agents/graph`, la estructura de VERA ni sus comandos internos.

El resultado esperado es poder instalar el paquete en otro proyecto y ejecutar una sincronización sin copiar código desde VERA.

## 2. Decisión de alcance

El proyecto se llamará inicialmente `jira-sync`.

OAuth será un módulo de autenticación, no parte del nombre del producto. El paquete podrá conservar API Token como compatibilidad, pero OAuth 2.0 será el mecanismo principal.

La primera versión se enfocará en:

- Jira Cloud.
- OAuth 2.0 Authorization Code / 3LO.
- Un backlog JSON genérico.
- CLI y API Python.
- Creación, actualización y sincronización de tarjetas.
- Estados, responsables, comentarios y mapeos persistentes.
- `check`, `dry-run` y backfill.
- Adaptador GRAPH opcional para VERA.

Quedan fuera de la primera versión:

- Soporte universal para cualquier proveedor de tarjetas.
- Soporte para Jira Server/Data Center.
- Integración MCP obligatoria.
- Escrituras en GitHub, GitLab u otros sistemas.
- Automatizaciones específicas de cada asistente.
- Una interfaz web propia.

## 3. Estado de partida en VERA

VERA ya contiene una extracción inicial en `plugins/jira_sync/` con:

- cliente Jira Cloud;
- configuración OAuth/API Token;
- CLI;
- adaptador JSON;
- adaptador GRAPH;
- mapeos persistentes;
- sincronización de estados, responsables y comentarios;
- `dry-run` y `check`;
- tests básicos y empaquetado preliminar.

Esta implementación sirve como referencia funcional, pero no se debe copiar sin refactorizar. Todavía contiene acoplamientos a VERA/GRAPH, por ejemplo:

- labels `graph-*`;
- textos que mencionan el backlog GRAPH;
- rutas `.agents/graph`;
- referencias a `integrations.jira`;
- un `pyproject.toml` que construye desde la estructura padre de VERA;
- un contrato de proveedor que todavía expone operaciones muy específicas de Jira.

## 4. Arquitectura objetivo

```text
jira-sync/
├── pyproject.toml
├── README.md
├── CHANGELOG.md
├── LICENSE
├── src/
│   └── jira_sync/
│       ├── __init__.py
│       ├── cli.py
│       ├── config.py
│       ├── models.py
│       ├── engine.py
│       ├── state.py
│       ├── errors.py
│       ├── auth/
│       │   ├── __init__.py
│       │   ├── oauth.py
│       │   └── api_token.py
│       ├── providers/
│       │   ├── __init__.py
│       │   ├── contracts.py
│       │   └── jira_cloud.py
│       └── adapters/
│           ├── __init__.py
│           ├── contracts.py
│           ├── json_backlog.py
│           └── graph.py
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/
└── examples/
    ├── jira-backlog.json
    └── .env.example
```

### Responsabilidades

- `models.py`: tareas, estados, tarjetas, acciones y reportes.
- `engine.py`: reglas de sincronización sin saber cómo se lee el backlog ni cómo se llama la API remota.
- `providers/jira_cloud.py`: REST de Jira, estados, issues, usuarios, comentarios y transiciones.
- `auth/`: obtención y renovación de credenciales.
- `adapters/json_backlog.py`: formato genérico inicial.
- `adapters/graph.py`: compatibilidad opcional con VERA.
- `state.py`: mapeo entre ID local e issue remoto.
- `cli.py`: comandos de uso desde cualquier proyecto.

## 5. Fases de ejecución

### Fase 0 — Definir el contrato mínimo

Objetivo: cerrar qué significa sincronizar antes de mover código.

Definir:

- estados locales soportados: `pending`, `in_progress`, `done`, `skipped`;
- identificador estable de cada tarea;
- reglas de creación y actualización;
- comportamiento cuando una tarjeta se mueve manualmente en Jira;
- política de no borrado;
- formato de comentarios;
- ubicación del mapping;
- variables de configuración;
- permisos mínimos de OAuth.

Resultado: documento de contrato y ejemplos de entrada/salida.

### Fase 1 — Crear el repositorio independiente

Objetivo: que el paquete pueda instalarse sin VERA.

Pasos:

1. Crear un repositorio separado llamado `jira-sync`.
2. Usar estructura `src/`.
3. Configurar `pyproject.toml` con un nombre de paquete neutral.
4. Eliminar el `package-dir` relativo a VERA.
5. Agregar comando de build para wheel y source distribution.
6. Crear un entorno virtual limpio para validar la instalación.

Criterio de terminado:

```powershell
python -m build
python -m venv .venv-test
.\.venv-test\Scripts\python -m pip install dist\*.whl
```

La instalación debe funcionar sin tener VERA clonado ni presente en `PYTHONPATH`.

### Fase 2 — Extraer el núcleo neutral

Objetivo: separar reglas de sincronización de Jira y de GRAPH.

Implementar contratos para:

- `BacklogAdapter`: leer tareas, progreso y guardar imports;
- `CardProvider`: operaciones remotas necesarias;
- `SyncStateStore`: leer y guardar mappings;
- `AuthProvider`: entregar credenciales válidas al proveedor.

El motor debe recibir esas dependencias por constructor. No debe importar:

- `integrations.jira`;
- `plugins.jira_sync` desde VERA;
- `.agents`;
- rutas del proyecto consumidor.

Criterio de terminado: un test con un `FakeCardProvider` puede ejecutar una sincronización completa sin red.

### Fase 3 — Implementar Jira Cloud como proveedor

Objetivo: encapsular toda la lógica específica de Jira.

Mover al proveedor Jira:

- REST v3;
- ADF para descripciones y comentarios;
- búsqueda JQL;
- tipos de issue y subtareas;
- categorías de estado y transiciones;
- asignación por `accountId`;
- labels e identificación remota;
- mensajes de error de Jira.

El núcleo no debe saber que existe JQL, ADF, `accountId` o `issueType`.

### Fase 4 — Implementar OAuth como flujo independiente

Objetivo: autenticar desde cualquier proyecto consumidor.

Comandos previstos:

```powershell
python -m jira_sync oauth login
python -m jira_sync check
```

El flujo debe:

- abrir o mostrar la URL de autorización;
- usar `state` contra CSRF;
- recibir el callback local;
- solicitar `offline_access`;
- guardar el refresh token únicamente en `.env` o en un almacén indicado por el usuario;
- renovar access tokens en memoria;
- no escribir tokens en logs, mappings ni reportes;
- distinguir errores de configuración, autorización y expiración.

El paquete no debe mostrar mensajes que indiquen comandos de VERA.

### Fase 5 — Crear el adaptador JSON como integración de referencia

Objetivo: tener un formato simple para probar el paquete desde otro proyecto.

Ejemplo:

```json
[
  {
    "id": "TASK-001",
    "title": "Primera tarea",
    "state": "pending",
    "metadata": {
      "priority": "medium"
    },
    "notes": [],
    "progress": []
  }
]
```

El adaptador debe poder:

- leer tareas;
- guardar tarjetas importadas;
- conservar metadata y notas;
- manejar escrituras atómicas;
- soportar archivos inexistentes o inválidos con errores claros.

### Fase 6 — Completar CLI y modos de operación

Objetivo: que otro proyecto pueda usar la librería sin escribir código.

Comandos mínimos:

```powershell
python -m jira_sync check
python -m jira_sync sync --dry-run
python -m jira_sync sync
python -m jira_sync sync --backfill
python -m jira_sync sync --task TASK-001
python -m jira_sync oauth login
```

Reglas:

- `check` nunca escribe;
- `dry-run` no escribe en Jira, backlog ni mapping;
- la escritura normal requiere configuración válida;
- los errores se devuelven con código de salida no cero;
- el reporte debe indicar acciones, advertencias y próximos pasos.

### Fase 7 — Integrar VERA como consumidor

Objetivo: comprobar que VERA puede usar el paquete sin duplicar el motor.

En VERA debe quedar solamente:

- configuración específica del proyecto;
- adaptador GRAPH;
- wrapper de compatibilidad `integrations.jira`;
- hook local, si VERA lo necesita;
- reglas GRAPH para `tasks.md` y `progress.md`.

La prueba debe demostrar que:

1. VERA usa el paquete instalado.
2. El wrapper mantiene los comandos actuales.
3. Se conserva el comportamiento del backlog local.
4. No hay una segunda implementación del motor Jira.

### Fase 8 — Prueba externa y publicación

Crear un proyecto de ejemplo que no tenga ninguna referencia a VERA:

```text
demo-project/
├── backlog.json
├── .env
└── .jira/
```

Validar allí:

- instalación desde wheel;
- OAuth;
- `check`;
- `dry-run`;
- creación de tarjetas;
- actualización de título y descripción;
- transición de estados;
- asignación;
- comentarios;
- backfill;
- reanudación después de un error;
- ejecución dos veces sin duplicados.

Después de esa validación:

- publicar wheel y source distribution en el registro elegido;
- documentar la instalación versionada;
- agregar changelog;
- etiquetar una versión `0.1.0`.

## 6. Configuración propuesta

```env
JIRA_BASE_URL=https://tu-sitio.atlassian.net
JIRA_PROJECT_KEY=PROJ
JIRA_AUTH_MODE=oauth
JIRA_OAUTH_CLIENT_ID=...
JIRA_OAUTH_CLIENT_SECRET=...
JIRA_OAUTH_REDIRECT_URI=http://127.0.0.1:8765/oauth/callback
JIRA_OAUTH_SCOPES=read:jira-user read:jira-work write:jira-work offline_access

JIRA_BACKLOG_FORMAT=json
JIRA_BACKLOG_FILE=backlog.json
JIRA_MAPPING_FILE=.jira/mapping.json
JIRA_RUNTIME_DIR=.jira/runtime
JIRA_LOG_FILE=.jira/sync.log
```

Los secretos deben permanecer fuera del repositorio. El proyecto debe incluir únicamente un `.env.example` sin valores reales.

## 7. Criterios de aceptación del proyecto independiente

El proyecto se considera listo para uso externo cuando se cumpla todo lo siguiente:

- Se instala en un entorno virtual limpio sin VERA.
- El paquete no importa módulos de VERA ni depende de `.agents`.
- Un proyecto con `backlog.json` puede ejecutar `check` y `dry-run`.
- OAuth funciona con una aplicación Atlassian nueva o configurada para el paquete.
- La primera sincronización crea las tarjetas esperadas.
- La segunda sincronización no duplica tarjetas ni comentarios.
- Los cambios locales actualizan Jira de forma idempotente.
- Los movimientos manuales en Jira siguen la política documentada.
- Los tokens no aparecen en logs, errores, mappings ni reportes.
- Los tests unitarios e integración pasan en CI.
- VERA funciona como consumidor mediante un adaptador, sin duplicar el motor.

## 8. Orden recomendado para retomarlo después de VERA

1. Terminar y cerrar las tareas actualmente en curso de VERA.
2. Congelar el comportamiento actual de `plugins/jira_sync` con tests y ejemplos.
3. Crear el repositorio `jira-sync`.
4. Extraer primero el núcleo y el proveedor Jira Cloud.
5. Validar el paquete con JSON en un proyecto externo.
6. Extraer OAuth y completar el CLI independiente.
7. Reemplazar en VERA el código extraído por una dependencia del paquete.
8. Agregar el adaptador GRAPH dentro de VERA o como extra opcional.
9. Publicar la primera versión.

La regla importante es que VERA no se migra hasta que el paquete funcione correctamente desde un proyecto externo. De esa forma VERA actúa como consumidor y prueba real, no como dependencia oculta del producto nuevo.

## 9. Decisiones pendientes para el inicio del proyecto

Estas decisiones no bloquean la planificación, pero deben cerrarse antes de comenzar la implementación independiente:

- Nombre final del paquete y repositorio.
- Registro de distribución: PyPI privado, GitHub Packages u otro.
- Versión mínima de Python.
- Si el mapping se versiona junto al proyecto consumidor.
- Si el hook pertenece al paquete o a cada consumidor.
- Si MCP será una integración opcional posterior.
- Si el paquete soportará únicamente Jira Cloud en `0.1.0`.

