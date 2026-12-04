# Plantilla de tarea del backlog GRAPH

Se usa cada vez que llega un `#task` (gate `e5acb67b`). Cualquier asistente que trabaje en este proyecto (Claude Code, Cursor, Copilot, Antigravity) redacta la tarea con este formato antes de registrarla en `.agents/graph/sessions/tasks.md`. La sincronización con Jira convierte cada campo en una sección de la descripción del issue.

## Regla de oro

**Reformular no es agregar requisitos.** Se ordena y se aclara lo que pidió el usuario. Todo lo que el pedido no dice (alcance dudoso, prioridad, criterios que no mencionó, decisiones técnicas) va a `questions` y **nunca se inventa**. El pedido textual se conserva en `original`.

## Antes de redactar

1. **Leé el tablero.** Corré `py -3 -m integrations.jira` y revisá las notas `Jira: ...` y las tareas importadas (`origin: jira`). Puede que la tarea ya exista o que alguien haya movido algo.
2. **Decidí el tipo de tarea:**
   - **Trabajo sobre una tarjeta que ya existe** (corregir, completar, ajustar): va como **subtarea**, con `parent: T-...` o `parent: VERA-N`. Se crea como subtarea también en Jira. El atajo es `#subtask <T-ID|VERA-N> <texto>`.
   - **Tarea distinta o segunda fase de otra**: va como **tarea nueva**, con `requires: T-...`.

## Formato

```markdown
- [ ] <Verbo en infinitivo + objeto concreto, máximo ~90 caracteres>
    - id: T-YYYYMMDD-NNN            ← lo genera el gestor, nunca a mano
    - type: <categoría corta, ej. integration-jira, frontend, bugfix>
    - priority: <high | medium | low>   ← solo si el usuario la indicó
    - assignee: <email de alguien del equipo>  ← solo si el usuario lo indicó; sin esto, el responsable es el usuario por defecto
    - parent: <T-ID o clave Jira>        ← solo si es subtarea
    - requires: <T-ID, T-ID>             ← dependencias
    - context: <por qué hace falta: qué pasa hoy y qué problema causa>
    - goal: <resultado esperado, una oración observable>
    - scope: <qué incluye> | <otro punto> | <otro punto>
    - out_of_scope: <qué NO incluye> | <otro punto>
    - decisions: <decisión ya tomada por el usuario> | <otra>
    - acceptance: Cuando <acción> → <resultado verificable> | Cuando ... → ...
    - questions: <duda a resolver antes de #run> | <otra>
    - original: <pedido del usuario, textual>
```

### Reglas de redacción

- **Título:** verbo en infinitivo + objeto ("Sincronizar…", "Corregir…", "Agregar…"). Nada de "Revisar cosas de…". No uses `palabra:valor` pegados en el título, porque el gestor los toma como metadata.
- **Listas** (`scope`, `out_of_scope`, `decisions`, `acceptance`, `questions`): elementos separados por ` | `, una sola línea. En Jira se muestran como viñetas.
- **`acceptance`:** cada criterio tiene que poder comprobarse sí/no, en formato "Cuando X → Y".
- **`questions`:** si tiene algo, la tarea **no se ejecuta** con `#run` hasta que el usuario responda. Las respuestas pasan a `decisions` y se borran de `questions`.
- **Sin saltos de línea dentro de un campo**, y sin comillas dobles si se registra con el gestor (`key:"valor"`).
- **Español claro**, sin jerga innecesaria y sin inventar nombres de archivos que no existen.

## Cómo registrarla

Con el gestor de template-ia, que asigna el ID estable:

```bash
py -3 <ruta-plugin>/scripts/graph-prompt.py "<raíz del repo>" '#task <Título> type:<tipo> requires:<T-ID> context:"..." goal:"..." scope:"a | b" acceptance:"Cuando x → y | Cuando z → w" original:"<pedido textual>"'
```

Después mostrale al usuario cómo quedó: título, objetivo, criterios y preguntas abiertas. Si corrige algo, editá la tarea en `tasks.md`. Jira se actualiza solo (título y descripción).

## Ejemplo

Pedido del usuario: *"che fijate que el login con google a veces no anda"*

```markdown
- [ ] Corregir el inicio de sesión con Google cuando falla de forma intermitente
    - id: T-20261205-001
    - type: bugfix
    - context: El usuario reporta que el login con Google a veces no funciona. No hay todavía un mensaje de error ni un paso a paso para reproducirlo.
    - goal: Que el inicio de sesión con Google funcione siempre, o que muestre un error claro cuando el proveedor falla.
    - scope: Reproducir la falla | Identificar la causa | Corregirla con un test que la cubra
    - out_of_scope: Otros proveedores de login | Rediseño de la pantalla de login
    - acceptance: Cuando inicio sesión con Google 10 veces seguidas → entra las 10 | Cuando Google no responde → se muestra un mensaje de error comprensible
    - questions: ¿En qué entorno pasa (local, staging, producción)? | ¿Hay algún mensaje de error o captura?
    - original: che fijate que el login con google a veces no anda
```
