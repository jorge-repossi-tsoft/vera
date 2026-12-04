# 2026-12-04 — T-20261204-010: dividir App.tsx en componentes, hooks, servicios e interfaces

- Gate: `89341087-990e-440a-8b2c-a2bf047dee1e` (medium, `edit_non_prod_file`), aprobado por el usuario.
- Rol: executor.
- Decisiones del usuario: hooks propios + `services/`, eliminar el código sin uso, subcarpetas por sección en `components/`. Al aprobar el gate también quedó aceptada la corrección de los dos textos con la codificación rota.
- Respaldo: no se pidió commit explícito, así que se usó la alternativa del gate: copia de `dashboard/frontend/src` en `.tmp/t-010-backup/src`.

## Qué cambió

| Antes | Después |
|---|---|
| `App.tsx`: 2950 líneas, 23 componentes, 18 `useState`, 22 `fetch()` | `App.tsx`: 183 líneas; solo compone la página |
| `AnalyzeProjectDialog.tsx` (646) y `RemoteView.tsx` (644) en la raíz de `src/` | `components/analysis/` y `components/remote/` |
| Tipos duplicados entre los tres archivos | `interfaces/` (snapshot, analysis, navigation, remote), una definición cada uno |
| 30 `fetch()` en componentes; el refresco del snapshot copiado 5 veces | `services/` (api, dashboard, analyses, actions, integrations); `refreshDashboard()` una sola vez |
| Estado y efectos dentro de los componentes | `hooks/`: `useDashboardSnapshot`, `useAnalysisJob`, `useProjectActions`, `useSectionRows`, `useRemoteIntegrations`, `useRemoteView` |

- Estructura final: 50 archivos `.ts/.tsx`. `components/` tiene subcarpetas por sección: `common`, `layout`, `home`, `sections`, `security`, `scalability`, `benchmark`, `analysis`, `remote` y `history`. Hay un componente por archivo, con exports nombrados. `main.tsx` no cambió.
- Componentes nuevos que salieron del JSX inline de `App`: `Sidebar`, `Topbar`, `ExportMenu` (con su propio estado abierto/cerrado), `EmptyDashboard`, `LoadingScreen` y `ErrorScreen`.
- Código eliminado por no tener uso: `AnalyzeDialog`, `AnalyzeProjectDialog` y `AnalysisProgress` duplicados en `App.tsx`, y el `formatTime` repetido.
- Texto corregido: `readApiPayload` ahora dice «La API devolvió una respuesta inválida.» y «La API respondió HTTP …».
- `useRemoteIntegrations` unifica proveedores, repositorios y ramas del diálogo y de la página remota. Las diferencias reales entre las dos pantallas quedan como opciones explícitas: `enabled`, `loadProviders`, `initialBase`, `resetSelectionOnProviderChange` y `onProjectsError`. Así cada una conserva su comportamiento ante errores y al cambiar de proveedor.
- El CSS no se tocó: el build genera el mismo `index-DjfyvFqO.css`.

## Cómo se hizo
- Los ~25 componentes sin lógica de red se movieron con `.tmp/t-010/split.mjs`, que copia el texto tal cual y genera los imports. TypeScript 7 (nativo) no expone API de JS, así que el script detecta las declaraciones en columna 0 fuera de los template literals.
- `AnalyzeProjectDialog` y `RemoteView` se armaron con su JSX original. Solo cambiaron los nombres `remoteLoading` → `loadingProjects` y `branchesLoading` → `loadingBranches`.

## Verificación
- `npm run build` OK. `tsc --noEmit --noUnusedLocals --noUnusedParameters` OK: no hay imports ni variables sin uso.
- `fetch(` aparece solo en `src/services/`. Ningún tipo compartido está definido fuera de `src/interfaces/`. Cada archivo de `components/` exporta exactamente un componente. `App.tsx` no define otros componentes.
- `.tmp/t-010/orphans.mjs`: 79 exports, 0 huérfanos.
- Comparación de DOM con Chrome headless + CDP (`.tmp/t-010/capture.mjs` y `flows.mjs`):
  - Dev server, 25 estados (16 secciones, 5 drawers, menú de informe, modal de borrado, diálogo de análisis): 24 idénticos. El estado de «Repositorios remotos» diferió solo por tiempo: a los 2 s el código viejo seguía en «Cargando ramas…» y el nuevo ya había cargado.
  - Build de producción, versión vieja contra nueva con 8 s de espera en la sección remota: 25 de 25 estados idénticos y las mismas 5 llamadas a la API.
  - Flujos interactivos en producción (diálogo remoto, comparar dos ramas, ruta local, página remota, comparar, cambiar de repositorio): 6 de 6 idénticos y las mismas 11 llamadas a la API (2 de proveedores, 2 de repositorios, 5 de ramas).
  - 0 errores de consola en todas las corridas.
- No verificado automáticamente: ejecutar un check desde el drawer y borrar el historial. El clasificador de permisos bloqueó esas acciones porque escriben en el almacén de VERA. Quedan para la prueba manual del usuario, como prevé el gate.

## Efectos laterales
- Para tener datos que comparar se analizó `project-pilot` (solo lectura). La API local, que tenía 0 corridas, ahora tiene una. Se borra con «Borrar análisis», que es justamente la prueba manual pendiente.
- Herramientas y capturas en `.tmp/t-010/`. Respaldo en `.tmp/t-010-backup/`.

## Rollback
- Restaurar `.tmp/t-010-backup/src` sobre `dashboard/frontend/src`, borrando antes las carpetas nuevas: `components/`, `hooks/`, `services/`, `interfaces/`, `constants/` y `utils/`.
