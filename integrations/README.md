# Integraciones de repositorios

VERA puede leer GitHub y GitLab en modo solo lectura. La credencial se configura únicamente en el backend; nunca se ingresa en el dashboard.

## Configuración local

```env
VERA_GITHUB_TOKEN=ghp_...
VERA_GITLAB_TOKEN=glpat-...
```

Los tokens deben tener únicamente permisos de lectura de repositorios. Para GitHub se requiere acceso de lectura al contenido y metadatos del repositorio. Para GitLab se requiere `read_api` o el permiso mínimo equivalente para listar proyectos, comparar referencias y descargar el archivo del repositorio.

Opcionalmente se pueden cambiar los endpoints para una instancia empresarial:

```env
VERA_GITHUB_API_URL=https://api.github.com
VERA_GITLAB_API_URL=https://gitlab.example.com/api/v4
```

## Flujo

1. Abrir **Repositorios remotos** en VERA.
2. Seleccionar GitHub o GitLab y un repositorio accesible.
3. Indicar la referencia base y la referencia objetivo.
4. Ejecutar **Analizar diff**.
5. Revisar archivos modificados, hunks, hallazgos y mejoras vinculadas.

VERA descarga una copia temporal, no ejecuta el código remoto y no activa la etapa IA automáticamente para código remoto. La fase no realiza push, merge, commits, ramas, PR/MR ni comentarios.

## Datos que no deben compartirse

No guardar tokens en el frontend, snapshots, informes, logs ni archivos versionados. El token no forma parte del contrato de respuesta de la API y los errores remotos se normalizan para no repetir credenciales.

# Jira: espejo del backlog GRAPH

VERA consume el paquete instalable `jira-sync` (versión mínima `0.6.0`).
`integrations/jira/` conserva la entrada y los flags históricos de VERA, pero
el CLI delega al motor neutral del paquete. El código de `plugins/jira_sync/`
queda aislado como compatibilidad durante la migración y no es el motor usado
por el comando.

```powershell
py -3 -m pip install --editable C:\Telefonica\jira-sync
py -3 -m pip install --editable .\plugins\jira_sync
py -3 -m integrations.jira --check
py -3 -m integrations.jira --dry-run --backfill
```

Para una instalación distribuida, el paquete `jira-sync` debe estar disponible
en el registro configurado para VERA. No se usa `PYTHONPATH` ni una importación
por ruta oculta.

`integrations/jira/` copia `.agents/graph/sessions/tasks.md` a un espacio de Jira Cloud. El original es `tasks.md` y Jira se actualiza a partir de él. Gate: `.agents/graph/gates/approved/2026-12-04-jira-task-sync.yml`.

## Configuración (`.env`, nunca en el chat ni en archivos versionados)

### Migración Fase 11

Durante la migración se conserva sin reescribir el mapping histórico
`.agents/graph/sessions/jira-map.json`. El paquete nuevo usa
`.jira-sync/mapping.json`, ignorado por Git, y reconoce los labels históricos
`graph-T-...` además de los nuevos `jira-sync-t-...`; así puede enlazar cards
existentes sin duplicarlas. La primera prueba real debe ser siempre:

```powershell
py -3 -m integrations.jira --check
py -3 -m integrations.jira --dry-run --backfill
```

No ejecutar el comando sin `--dry-run` hasta revisar ese plan.

```env
JIRA_BASE_URL=https://<sitio>.atlassian.net
JIRA_PROJECT_KEY=VERA

# Opcion recomendada cuando TSOFT bloquea API tokens
JIRA_AUTH_MODE=oauth
JIRA_CLOUD_ID=<cloud id que devuelve el login OAuth>
JIRA_OAUTH_CLIENT_ID=<client id de Atlassian Developer Console>
JIRA_OAUTH_CLIENT_SECRET=<client secret local>
JIRA_OAUTH_REDIRECT_URI=http://127.0.0.1:8765/oauth/callback
JIRA_OAUTH_REFRESH_TOKEN=<lo escribe el login OAuth; no lo compartas>

# Scopes por defecto: read:jira-user read:jira-work write:jira-work

# Compatibilidad anterior; no usar si JIRA_AUTH_MODE=oauth
JIRA_EMAIL=<email de la cuenta Atlassian>
JIRA_API_TOKEN=<token de https://id.atlassian.com/manage-profile/security/api-tokens>
# Opcionales
JIRA_SYNC_ENABLED=true        # false apaga todo; el hook queda inerte
JIRA_SYNC_PROGRESS=true       # false: no sube líneas de progress.md como comentarios
JIRA_ISSUE_TYPE=Tarea         # por defecto se detecta solo (Tarea/Task)
```

## Comandos

```bash
py -3 -m integrations.jira --check      # conexión, espacio, tipo de issue y columnas (solo lectura)
py -3 -m integrations.jira --dry-run    # qué haría, sin escribir nada
py -3 -m integrations.jira              # sincroniza
py -3 -m integrations.jira --backfill   # incluye también las tareas cerradas antes de la primera sincronización
py -3 -m integrations.jira --task T-20261204-002
py -3 -m integrations.jira.oauth login  # autoriza OAuth 3LO y guarda el refresh token local
```

### OAuth 2.0 3LO

La integracion OAuth necesita una integracion `OAuth 2.0` creada en Atlassian
Developer Console con el callback exacto configurado en
`JIRA_OAUTH_REDIRECT_URI`. El login abre el consentimiento de Atlassian en el
navegador, recibe el codigo en `127.0.0.1`, descubre el cloud ID del sitio
configurado y guarda el refresh token unicamente en el `.env` local ignorado
por Git. Los access tokens se mantienen en memoria y se renuevan cuando
caducan; si Atlassian rota el refresh token, se reemplaza de forma atomica.

Para configurar un sitio nuevo:

1. Carga el client ID y client secret en `.env`, junto con `JIRA_BASE_URL` y
   `JIRA_PROJECT_KEY=VERA`.
2. Ejecuta `py -3 -m integrations.jira.oauth login` y completa el consentimiento.
3. Ejecuta `py -3 -m integrations.jira --check`.
4. Ejecuta `py -3 -m integrations.jira --dry-run --backfill` y revisa el plan.
5. La primera sincronizacion real requiere confirmacion humana despues de
   revisar ese dry-run.

El MCP de Atlassian de Codex sirve para consultas interactivas, pero no se usa
como almacen de credenciales del hook ni del proceso Python. `tasks.md` sigue
siendo la fuente de verdad y Jira el espejo.

## Qué se sincroniza

| En `tasks.md` | En Jira |
|---|---|
| Tarea nueva con ID `T-YYYYMMDD-NNN` | Issue `[T-…] título`, tipo Tarea, labels `graph` y `graph-T-…` |
| `[ ]` en pendientes | columna de categoría *Por hacer* |
| `[ ]` en `### Tareas en curso` | columna de categoría *En curso* |
| `[x]` | columna de categoría *Listo* |
| `[-]` salteada | *Listo* + label `graph-skipped` + comentario con el motivo |
| `- note: …` (`#note`) | comentario (una sola vez) |
| líneas de `progress.md` que mencionan el ID | comentario agrupado (una sola vez por línea) |

- Las columnas se eligen por **categoría** de estado de Jira y no por nombre, así que funciona con Jira en cualquier idioma.
- Solo se mueve una tarjeta cuando su estado **cambia en `tasks.md`**. Si alguien la mueve a mano en Jira, se respeta hasta el próximo cambio en el backlog.
- El mapeo `T-ID → clave Jira` vive en `.agents/graph/sessions/jira-map.json` (versionado, sin secretos). Si se pierde, el label `graph-T-…` evita duplicados.
- Las tareas ya cerradas en la primera sincronización no se suben salvo con `--backfill`.

## Disparo automático

En Claude Code, el hook `PostToolUse` de `.claude/settings.json` corre `integrations/jira/hook.py`. El hook solo actúa si se tocó `tasks.md` o `progress.md`: lanza la sincronización en segundo plano, nunca bloquea al agente y deja los errores en `logs/jira-sync.log`. Un lock en `.tmp/jira-sync/` evita sincronizaciones simultáneas. Otros asistentes siguen la regla de `AGENTS.md`.

## Qué sale de la máquina

Título, ID y metadata de la tarea (`type`, `priority`, `path`, `description`, `acceptance`, `requires`, `gate`), notas, motivos de salteo y líneas de `progress.md` que mencionan el ID. **No** sale código, `history/`, `knowledge/`, `.env` ni resultados de análisis.

## Lectura del tablero (Jira → tasks.md)

Gate `2f1dddb7`. Cada sincronización empieza leyendo Jira con una búsqueda paginada: `assignee = currentUser() OR reporter = currentUser() OR (project = VERA AND labels = graph)`.

- **Tarjeta movida a mano.** Si la tarjeta tiene en Jira un estado distinto al del backlog y el backlog no cambió, se agrega a la tarea `- note: Jira: VERA-N figura en 'En curso' en el tablero; en el backlog está pendiente. Cambio hecho desde Jira (fecha)`. Se agrega una sola vez por estado observado. **El backlog local manda**: no cambia el estado local, no se revierte la tarjeta y la nota no vuelve a Jira como comentario.
- **Tarea creada en Jira a tu nombre** (reporter o assignee), en cualquier espacio. Se importa a `tasks.md` con ID estable y metadata `jira`, `origin: jira`, `jira_type`, `jira_project` (si no es VERA), `parent` y `context` (la descripción de Jira). Va a *Tareas en curso* si está en curso, y si no a *Tareas pendientes* (`[x]` si ya está hecha). No se reescribe su título ni su descripción en Jira.
- **Otros espacios: solo lectura.** Nunca se mueven, comentan ni editan.
- **Subtareas.** Una tarea con `parent: T-…` o `parent: VERA-N` se crea en Jira como subtarea de ese issue. Si el padre no está en Jira o es de otro espacio, se crea como tarea normal y se avisa.
- **Escritura segura.** `tasks.md` se relee justo antes de escribir y los IDs nuevos se asignan en ese momento. Se conserva el fin de línea del archivo (CRLF/LF).
- `JIRA_SYNC_PULL=false` en `.env` (o `--no-pull`) apaga la lectura.

## Formato de las tareas

Gate `e5acb67b`. Las tareas se redactan con `.agents/graph/templates/task-template.md`. Cada campo es una sección de la descripción en Jira: *Contexto, Objetivo, Alcance, Fuera de alcance, Decisiones, Criterios de aceptación, Preguntas abiertas, Pedido original* y *Datos*. Las listas separadas por ` | ` se muestran como viñetas. Si cambia el título o algún campo en `tasks.md`, en la próxima sincronización se actualizan el título y la descripción del issue: se guarda una huella en `jira-map.json` para no repetir.

## Responsable de cada tarea

Gate `d9145787`. Cada tarjeta del espejo queda con **«Persona asignada»**, que en la tarjeta se ve como un avatar:

- Si la tarea no tiene `assignee`, va a la cuenta de `JIRA_EMAIL` (el **usuario por defecto**).
- `assignee: <email>` en la metadata asigna a esa persona del equipo, que se busca con `GET /user/search`. Si el email no existe, o Jira no deja asignarla (por ejemplo, porque no es miembro del espacio), va al usuario por defecto y queda un aviso en el reporte y en `logs/jira-sync.log`.
- Si cambia el `assignee` en `tasks.md`, se reasigna en la próxima sincronización. Si alguien la reasigna **en Jira**, se agrega una nota `Jira: VERA-N está asignada a <nombre> en el tablero…` y no se revierte (el backlog local manda).
- Los issues creados en Jira (`origin: jira`) conservan la persona asignada que tienen.
- Limitación: si un email no se encontró, la tarea queda con el usuario por defecto hasta que se cambie su `assignee`; no se reintenta en cada corrida.
