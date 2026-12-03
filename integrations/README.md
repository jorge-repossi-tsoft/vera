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
