# Sistema de tokens de diseño y CSS por responsabilidad

- **Tarea:** `T-20261204-009`
- **Gate:** `.agents/graph/gates/approved/2026-12-04-design-tokens-dashboard.yml` (`a30fc253`, medium, aprobado por el usuario)
- **Rol:** executor, con la guía Impeccable (flujos extract y document)
- **Estado:** implementada y verificada. Queda **en curso** hasta que el usuario confirme el `#done`.

## Qué se hizo

- `dashboard/frontend/src/styles.css` ahora es solo un **índice de imports**. Primero las fuentes de Google y después tokens → base → layout → 17 componentes → responsive.
- `src/styles/tokens.css`: dos capas en `:root`.
  - **Paleta** `--palette-*`: 41 colores crudos.
  - **Semánticos por función:** `--color-*` (superficies, bordes, texto, acento, estados; las transparencias con `color-mix()` sobre la paleta), `--font-*`, `--text-*` (9 tamaños), `--weight-*`, `--leading-*`, `--tracking-*`, `--space-*` (base 4px con pasos 2-5, 3-5 y 4-5), `--radius-small/base/big/round` (la escala que pidió el usuario, sin uso todavía), `--shadow-*`, `--z-*`, `--duration-*` y `--ease-out`.
- `src/styles/base.css`, `layout.css`, `responsive.css` y `components/*.css` (status, detail-drawer, export-menu, buttons, hero, metrics, panel, charts, data-table, ai-summary, dialog, analysis-progress, action-center, benchmark, refactor-advisor, remote, analyze-dialog).
- Medidas en rem exactos (px/16) sin redondear. Bordes y outline siguen en px, igual que los `@media`.
- **Colores unificados:** 54 opacos pasaron a 28 grupos, solo los casi iguales (ΔE CIE76 ≤ 3, el mayor fue 2.86). En total 28 usos cambiaron de tono de forma imperceptible.
- `DESIGN.md` en la raíz con el formato Impeccable: frontmatter YAML con los tokens y las 8 secciones canónicas. Las elecciones del usuario fueron la Creative North Star **"El Laboratorio Nocturno"**, el acento **"Lima Señal"** y componentes **"técnicos y directos"**.
- `.impeccable/design.json` (sidecar): rampas tonales OKLCH, sombras, movimiento, quiebres, 8 componentes de muestra y la narrativa.

## Cómo se verificó

Las herramientas están en `.tmp/t-009-tokens/` (ignorado por Git): `migrate.py`, `nesting.py`, `verify.py` y `styles.orig.css`, que es el original.

- **Equivalencia** (`verify.py`): resuelve var() y color-mix(), pasa rem a px y compara por (@media, selector, propiedad). Dio **1338 declaraciones idénticas**, 28 usos con color unificado (ΔE ≤ 2.86), **0 diferencias no admitidas** y **0 hex fuera de tokens**.
- **Cascada** (`migrate.py`): al separar en archivos cambia el orden de las reglas, así que se detectaron los pares con igual especificidad que podían matchear el mismo elemento. El detector usa las combinaciones reales de `className` de los TSX y el árbol de componentes React. Un conflicto era **real**: `.remote-mode-options label` está dentro de `.remote-modal-form`. Se resolvió separando `dialog.css` (modal genérico) de `analyze-dialog.css` (modal de análisis). Los falsos positivos se verificaron contra el JSX y quedan listados en `VERIFIED_NOT_NESTED`. Resultado final: **0 conflictos**.
- `npm run build` correcto. El CSS compilado pasó de 33 KB a 48 KB (de 7.2 KB a 8.6 KB con gzip) por la verbosidad de `var()`.
- Capturas con `impeccable shot` del servidor de desarrollo del usuario (127.0.0.1:5173), a 1440×900 y 390×844: renderiza bien. Sin datos solo se ve la pantalla vacía.
- El hook de diseño Impeccable no encontró problemas en `tokens.css`.

## Observaciones para después

- La guía Impeccable **prohíbe los eyebrows** (etiqueta sobre un título, como "NUEVA CORRIDA" o "HISTORIAL LOCAL") y desaconseja **los bordes de un solo lado** (borde izquierdo lima en `.nav-item.active` y superior en `.dialog`). Son parte del diseño actual y no se tocaron porque esta tarea no rediseña. Quedan como posible tarea de pulido.
- `.signal` parece no usarse en ningún TSX. No se borró, porque estaba fuera de alcance.
- Apareció `dashboard/frontend/src/.agents/graph/history/.circuit-breaker-state.json`: estado de los hooks de template-ia creado cuando la terminal estaba en `src`. Es inofensivo y se puede borrar.
