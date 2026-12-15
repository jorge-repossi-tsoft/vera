# VERA

**VERA** significa *Vigilancia, Evidencia, Reparación y Aprobación*.

VERA es una plataforma local que analiza proyectos de software y presenta sus
resultados como evidencia verificable. Lee el código, detecta riesgos,
identifica rutas y dependencias, encuentra candidatos de calidad y propone
mejoras sin asumir que todo hallazgo automático ya es un bug confirmado.

Su objetivo es responder:

- ¿Qué contiene el proyecto y cómo están conectados sus archivos?
- ¿Qué rutas, endpoints, tests y scripts se pueden detectar?
- ¿Qué riesgos de seguridad aparecen en el código fuente?
- ¿Qué parte requiere una revisión manual o una ejecución autorizada?
- ¿Qué mejoras pueden hacerse y cómo se podrían verificar?

VERA separa explícitamente **hechos**, **candidatos heurísticos**,
**propuestas**, **no evaluado** y **confirmado**.

## Qué puede hacer hoy

### Analizar proyectos reales

Desde el dashboard se puede elegir:

- una carpeta local indicando su ruta, o
- una carpeta completa mediante carga de archivos.

El análisis estático puede descubrir:

- stacks de Python, Node.js, Java, Go y Rust;
- monorepos y varias raíces dentro de una misma carpeta;
- archivos fuente, imports y relaciones entre módulos;
- rutas de frontend y endpoints detectados;
- tests, scripts de lint, typecheck, build y compile;
- servicios HTTP reconocibles;
- dependencias, archivos generados y artefactos excluidos.

La ejecución inicial es de lectura. VERA no inicia servicios ni ejecuta tests
sin una autorización explícita.

### Comprender el programa

El análisis construye información de:

- estructura de archivos y carpetas;
- módulos, clases y funciones;
- imports resueltos y imports no resueltos;
- entry points y rutas web;
- endpoints detectados;
- archivos de test;
- grafo de relaciones entre archivos;
- fan-in, fan-out y posibles hotspots.

El grafo ayuda a distinguir hechos observados de conclusiones heurísticas.

### Analizar seguridad

El scanner local revisa patrones de código fuente como:

- secretos expuestos;
- claves privadas;
- `shell=True`, `os.system`, `eval` y `exec`;
- configuración debug;
- deshabilitación de verificación TLS;
- orígenes wildcard;
- dependencias declaradas.

Los hallazgos conservan categoría, severidad, confianza, estado, archivo,
línea, evidencia y recomendación.

El scanner no consulta advisories por red y no afirma CVE sin una fuente
conectada. Los resultados de seguridad de código fuente no representan una
prueba completa de vulnerabilidades, runtime o exposición externa.

### Mostrar calidad y usabilidad

El dashboard incluye secciones separadas para:

- candidatos de calidad;
- candidatos de usabilidad;
- mejoras propuestas;
- funcionalidades que requieren reproducción;
- seguridad y vulnerabilidades;
- escalabilidad estructural;
- skills y agentes disponibles;
- evidencia y trazas.

Cada candidato explica su fuente y puede abrirse como detalle en el
dashboard. Un resultado heurístico no se convierte automáticamente en bug
confirmado.

### Ejecutar verificaciones bajo autorización

La sección **Verificaciones** muestra scripts detectados en el proyecto.
El usuario puede ejecutar uno de forma opt-in.

Los checks admitidos incluyen test, lint, typecheck, build, check y compile.
Cada ejecución conserva:

- comando y directorio de trabajo;
- código de salida;
- stdout y stderr;
- duración;
- timeout;
- límites de salida;
- estado de aislamiento;
- workspace descartado.

Las ejecuciones usan una copia temporal y no trabajan directamente sobre el
proyecto fuente.

### Probar servicios runtime

Cuando VERA detecta un servicio compatible, como FastAPI o un script Node,
puede mostrarlo en la sección **Runtime**.

El inicio de un servicio también requiere confirmación. VERA:

- usa una copia temporal;
- busca un puerto local disponible;
- espera readiness durante un tiempo limitado;
- observa el servicio brevemente;
- detiene el proceso de forma controlada;
- conserva URL, salida, estado y duración.

Las credenciales reales, servicios externos, Docker con aislamiento fuerte y
dependencias de producción no se dan por supuestos.

### Exportar y limpiar resultados

Cada corrida puede descargarse como:

- JSON;
- XML;
- Markdown.

Los informes contienen el snapshot, mejoras propuestas, evidencias y
limitaciones, pero no son parches ejecutables.

Desde el dashboard también se puede borrar el historial local de VERA:
snapshots, métricas, evidencias y uploads temporales. La limpieza exige
confirmación explícita y no modifica los proyectos analizados.

## Arquitectura

```text
Ruta local o carpeta cargada
            |
            v
Entrada y detección de stacks
            |
            +--> Mapa web/Python y grafo de imports
            +--> Scanner de seguridad
            +--> Calidad y usabilidad
            +--> Verificaciones detectadas
            +--> Servicios runtime detectados
            |
            v
Snapshot de la corrida
            |
            +--> SQLite
            +--> dashboard.json
            +--> exportación JSON/XML/Markdown
            |
            v
API local + dashboard React/TypeScript
```

Los componentes principales son:

| Parte | Responsabilidad |
|---|---|
| `project-pilot/` | Aplicación Python pequeña con tres bugs intencionales. |
| `analysis/` | Mapeo AST, grafo web, calidad, reproducción y clasificación. |
| `security/` | Scanner local de patrones, configuración y dependencias. |
| `sandbox/` | Ejecución permitida, copia temporal, timeout y límites de salida. |
| `improvements/` | Métricas estáticas, benchmarks y propuestas de mejora. |
| `capabilities/` | Inventario local de skills y roles de agentes. |
| `dashboard/` | API, persistencia, análisis de proyectos, runtime, exports y UI. |
| `tests/` | Pruebas del backend, dashboard, sandbox y scanner. |

## Requisitos

- Windows con PowerShell.
- Python 3.12, 3.13 o 3.14.
- pytest 8 para el proyecto piloto.
- Node.js y npm para el frontend.
- Un entorno virtual disponible para las dependencias del piloto.

## Inicio rápido

### 1. Preparar el piloto

Desde la raíz:

```powershell
cd project-pilot
python -m pip install -e ".[test]"
python -m pytest
```

El piloto contiene tres defectos conocidos marcados como `xfail(strict=True)`.
Las pruebas normales deben pasar y los defectos deben permanecer documentados
hasta una corrección posterior.

### 2. Ejecutar las pruebas de VERA

Desde la raíz, con el entorno virtual del piloto:

```powershell
& .\project-pilot\.venv\Scripts\python.exe -m pytest tests project-pilot\tests
```

También se pueden ejecutar suites específicas:

```powershell
& .\project-pilot\.venv\Scripts\python.exe -m pytest tests\analysis
& .\project-pilot\.venv\Scripts\python.exe -m pytest tests\sandbox
& .\project-pilot\.venv\Scripts\python.exe -m pytest tests\security
& .\project-pilot\.venv\Scripts\python.exe -m pytest tests\improvements
& .\project-pilot\.venv\Scripts\python.exe -m pytest tests\capabilities
& .\project-pilot\.venv\Scripts\python.exe -m pytest tests\dashboard
```

### 3. Iniciar la API

```powershell
& .\project-pilot\.venv\Scripts\python.exe -m dashboard.api
```

La API local escucha en `http://127.0.0.1:8765`:

- `GET /health`
- `GET /api/dashboard`
- `POST /api/analyses`
- `POST /api/analyses/upload`
- `GET /api/analyses/{run_id}`
- `POST /api/analyses/{run_id}/checks`
- `POST /api/analyses/{run_id}/runtime`
- `GET /api/analyses/{run_id}/export?format=json|xml|md`
- `DELETE /api/analyses`

Las ejecuciones de checks y runtime requieren `confirm=true`.

### 4. Iniciar el dashboard

En otra terminal:

```powershell
cd dashboard\frontend
npm install
npm run dev
```

Desde la pantalla inicial se puede analizar una ruta local o cargar una
carpeta. La corrida queda disponible en la interfaz y en el almacén SQLite.

Para compilar la interfaz:

```powershell
npm run build
```

## Hecho, inferencia y límite

Cada conclusión debe interpretarse según su estado:

- **Completado:** la lectura o verificación produjo una evidencia observable.
- **Candidato:** una heurística requiere revisión humana.
- **Detectado, no ejecutado:** se encontró un comando o servicio, pero no se inició.
- **No evaluado:** no existe evidencia suficiente o no se consultó una fuente.
- **Confirmado:** existe una reproducción o fallo ejecutado que respalda el resultado.
- **Propuesta:** describe una mejora, pero no modifica el proyecto.

Esta separación evita presentar un scanner estático como una auditoría completa
o un test verde como prueba de ausencia de bugs.

## Limitaciones actuales

- el sandbox usa copia temporal de procesos y no reemplaza Docker como frontera fuerte;
- Docker y un aislamiento fuerte no están configurados en el entorno actual;
- no se ejecutan tests, lint, build ni servicios automáticamente;
- los checks y runtime son opt-in y pueden quedar bloqueados por dependencias externas;
- no se consultan CVE/advisories externos de forma automática;
- los candidatos de calidad, usabilidad y grafo son heurísticos;
- los benchmarks no representan carga de producción;
- no se usan datos de producción, secretos reales ni endpoints externos por defecto;
- no hay despliegues, merges automáticos ni cambios directos en el proyecto fuente;
- el soporte de monorepos y runtime continúa ampliándose en la Fase 9.

## Navegación

- [Proyecto piloto](project-pilot/README.md)
- [Mapa y clasificación](analysis/README.md)
- [Sandbox](sandbox/README.md)
- [Seguridad](security/README.md)
- [Mejoras](improvements/README.md)
- [Capacidades](capabilities/README.md)
- [Exportar y limpiar](dashboard/EXPORTS.md)
- [Especificación de fases](prepare.md)
- [Estado del proyecto](.agents/graph/sessions/progress.md)



# Board route
- https://one-atlas-csoh.atlassian.net/jira/software/projects/VERA/boards/179?filter=&groupBy=none -
