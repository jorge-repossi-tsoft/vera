---
name: VERA
description: Dashboard de análisis de proyectos de software. Muestra evidencia de calidad, seguridad, rendimiento y mejoras sobre un fondo nocturno con una sola luz de señal.
colors:
  lima-senal: "#c8f56a"
  lima-senal-claro: "#ddff93"
  tinta-noche: "#0c0f12"
  tinta-hundida: "#0e1316"
  tinta-superficie: "#13181d"
  tinta-flotante: "#151c20"
  tinta-elevada: "#182027"
  musgo-profundo: "#111a19"
  linea-grafito: "#2a333a"
  crema-papel: "#e8e5dc"
  gris-ceniza: "#bac1c0"
  gris-niebla: "#89949b"
  gris-sombra: "#65717a"
  rojo-alerta: "#ff746d"
  verde-ok: "#72dbad"
  ambar-aviso: "#f4b95e"
  azul-dato: "#67a9ff"
typography:
  display:
    fontFamily: "Roboto, system-ui, sans-serif"
    fontSize: "clamp(1.8125rem, 3.5vw, 3rem)"
    fontWeight: 600
    lineHeight: 1.05
    letterSpacing: "-0.045em"
  headline:
    fontFamily: "Roboto, system-ui, sans-serif"
    fontSize: "1.75rem"
    fontWeight: 600
  title:
    fontFamily: "Roboto, system-ui, sans-serif"
    fontSize: "1.125rem"
    fontWeight: 600
    letterSpacing: "-0.025em"
  body:
    fontFamily: "Roboto, system-ui, sans-serif"
    fontSize: "0.8125rem"
    fontWeight: 400
    lineHeight: 1.5
  label:
    fontFamily: "DM Mono, ui-monospace, monospace"
    fontSize: "0.625rem"
    fontWeight: 500
    letterSpacing: "0.08em"
  button:
    fontFamily: "DM Mono, ui-monospace, monospace"
    fontSize: "0.6875rem"
    fontWeight: 600
rounded:
  none: "0"
  small: "0.5rem"
  base: "1rem"
  big: "1.5rem"
  round: "50%"
spacing:
  "1": "0.25rem"
  "1-5": "0.375rem"
  "2": "0.5rem"
  "2-5": "0.625rem"
  "3": "0.75rem"
  "3-5": "0.875rem"
  "4": "1rem"
  "4-5": "1.125rem"
  "5": "1.25rem"
  "6": "1.5rem"
  "8": "2rem"
  "10": "2.5rem"
  "12": "3rem"
components:
  button-primary:
    backgroundColor: "{colors.lima-senal}"
    textColor: "{colors.tinta-noche}"
    typography: "{typography.button}"
    rounded: "{rounded.none}"
    padding: "0.5625rem 0.75rem"
  button-primary-hover:
    backgroundColor: "{colors.lima-senal-claro}"
  button-ghost:
    backgroundColor: "transparent"
    textColor: "{colors.lima-senal}"
    rounded: "{rounded.none}"
  button-danger:
    backgroundColor: "transparent"
    textColor: "{colors.rojo-alerta}"
    typography: "{typography.label}"
    rounded: "{rounded.none}"
    padding: "0.5rem 0.625rem"
  button-danger-solid:
    backgroundColor: "{colors.rojo-alerta}"
    textColor: "{colors.tinta-noche}"
    typography: "{typography.button}"
    rounded: "{rounded.none}"
    padding: "0.5625rem 0.75rem"
  input:
    backgroundColor: "{colors.tinta-hundida}"
    textColor: "{colors.crema-papel}"
    rounded: "{rounded.none}"
    padding: "0.75rem"
  chip:
    backgroundColor: "transparent"
    textColor: "{colors.gris-ceniza}"
    typography: "{typography.label}"
    rounded: "{rounded.none}"
    padding: "0.25rem 0.375rem"
  panel:
    backgroundColor: "{colors.tinta-superficie}"
    textColor: "{colors.crema-papel}"
    rounded: "{rounded.none}"
    padding: "1.5rem"
  dialog:
    backgroundColor: "{colors.tinta-flotante}"
    textColor: "{colors.crema-papel}"
    rounded: "{rounded.none}"
    padding: "1.5625rem"
    width: "31.25rem"
  nav-item:
    backgroundColor: "transparent"
    textColor: "{colors.gris-ceniza}"
    padding: "0.625rem"
  nav-item-active:
    backgroundColor: "{colors.tinta-elevada}"
    textColor: "{colors.crema-papel}"
---

# Design System: VERA

## Overview

**Creative North Star: "El Laboratorio Nocturno"**

VERA es un instrumento de precisión que trabaja de noche. El fondo es tinta profunda y casi todo lo que hay arriba es una gradación de esa misma oscuridad: superficies apenas más claras, bordes de grafito, texto en crema y una escala de grises para lo secundario. Sobre ese silencio hay **una sola luz de señal**, el Lima Señal, que marca lo accionable y lo vivo: el botón principal, el foco, el ítem activo, el indicador "en vivo".

Los componentes son **técnicos y directos**: esquinas rectas, bordes de 1px, etiquetas en DM Mono en mayúsculas y números grandes en Roboto con tracking negativo. Es una herramienta densa para leer evidencia y actuar, no una página para impresionar. La profundidad se construye con capas tonales, y la sombra queda reservada a lo que flota (diálogos, drawer, menús).

Todo valor visual sale de un token definido en `dashboard/frontend/src/styles/tokens.css`. La paleta (`--palette-*`) guarda los valores crudos y los tokens semánticos (`--color-*`, `--text-*`, `--space-*`…) dicen para qué sirve cada uno.

**Key Characteristics:**
- Fondo nocturno con capas tonales (de `--color-bg` a `--color-surface-raised`) en lugar de sombras.
- Un único acento, Lima Señal, usado con escasez.
- Estados con su propio color (rojo, verde, ámbar, azul), nunca el acento.
- Esquinas rectas y bordes finos en todo componente.
- Dos voces tipográficas: Roboto para leer, DM Mono para etiquetar y medir.

## Colors

Paleta nocturna y fría, con un acento eléctrico y cuatro colores de estado.

### Primary
- **Lima Señal** (#c8f56a): la única luz de la interfaz (`--color-accent`). Botón principal, foco de inputs, ítem activo de la navegación, indicadores en vivo y bordes de diálogos. Su versión clara, **Lima Señal Claro** (#ddff93, `--color-accent-hover`), es el hover del botón principal. El texto sobre lima siempre es Tinta Noche (`--color-on-accent`).

### Neutral
- **Tinta Noche** (#0c0f12): fondo de la aplicación (`--color-bg`).
- **Tinta Hundida** (#0e1316): campos de texto, bloques de código y logs (`--color-surface-inset`); se leen "por debajo" de la superficie.
- **Tinta Superficie** (#13181d): paneles y tarjetas (`--color-surface`).
- **Tinta Flotante** (#151c20): diálogos, drawer de detalle y menús (`--color-surface-overlay`).
- **Tinta Elevada** (#182027): hover de la navegación y superficies elevadas (`--color-surface-raised`).
- **Musgo Profundo** (#111a19): superficies teñidas para la IA, guías y popovers (`--color-surface-tint`), con borde musgo (`--color-border-tint`).
- **Línea Grafito** (#2a333a): bordes y divisores (`--color-border`).
- **Crema Papel** (#e8e5dc): texto principal (`--color-text`).
- **Gris Ceniza** (#bac1c0), **Gris Niebla** (#89949b) y **Gris Sombra** (#65717a): texto secundario de mayor a menor énfasis (`--color-text-soft`, `--color-text-muted`, `--color-text-subtle`).

### Estados
- **Rojo Alerta** (#ff746d): riesgo alto, error y acciones destructivas (`--color-danger`).
- **Verde OK** (#72dbad): éxito y código agregado (`--color-success`).
- **Ámbar Aviso** (#f4b95e): advertencias y candidatos (`--color-warning`).
- **Azul Dato** (#67a9ff): información y observaciones (`--color-info`).

Cada estado tiene una variante de línea al 40% (`--color-*-line`) para bordes de chips. Las variantes con transparencia se derivan de la paleta con `color-mix()`, así que cambiar un color base actualiza también sus variantes.

### Named Rules
**The One Signal Rule.** Lima Señal es el único acento y marca solo lo accionable o vivo. Nunca se usa para decorar ni para indicar estado (para eso están rojo, verde, ámbar y azul).

**The Function Name Rule.** Los componentes usan tokens semánticos por función (`--color-surface-inset`), nunca hex ni nombres por valor. Un hex fuera de `tokens.css` es un error.

## Typography

**Display Font:** Roboto (con system-ui, sans-serif)
**Body Font:** Roboto (con system-ui, sans-serif)
**Label/Mono Font:** DM Mono (con ui-monospace, monospace)

**Character:** Roboto lleva la lectura y los números grandes con tracking negativo. DM Mono etiqueta, mide y nombra acciones, como las marcas de un instrumento.

### Hierarchy
- **Display** (600, clamp(1.8125rem, 3.5vw, 3rem), 1.05, -0.045em): título principal de la portada y de cada sección.
- **Headline** (600, 1.75rem): título de diálogos. Las cifras de las tarjetas de métricas usan 2.125rem con -0.04em.
- **Title** (600, 1.125rem, -0.025em): encabezados de paneles.
- **Body** (400, 0.8125rem, 1.5): texto de lectura y descripciones. En filas y listas densas baja a 0.6875rem (`--text-xs`).
- **Label** (DM Mono 500, 0.625rem, 0.08em a 0.14em, mayúsculas): encabezados de tabla, etiquetas de navegación, chips y metadatos.

La escala completa está en `--text-3xs` (9px) a `--text-2xl` (18px), los pesos en `--weight-*`, el interlineado en `--leading-snug`/`--leading-normal` y el tracking en `--tracking-wide`/`--tracking-wider`.

### Named Rules
**The Two Voices Rule.** Roboto para lo que se lee y DM Mono para lo que se etiqueta o se mide (labels, chips, botones, código). No mezclar ambas en un mismo texto.

## Layout

Interfaz de aplicación con barra lateral fija, barra superior y un contenedor de contenido de hasta 90rem (1440px) con 2.75rem de margen superior. Las secciones se arman con grillas (métricas, paneles inferiores, cobertura) y filas `flex` con `gap`. El diseño es denso y prioriza la lectura rápida.

**Espaciado.** La escala `--space-*` tiene base 4px (`--space-1` = 0.25rem) e incluye pasos intermedios (`--space-2-5`, `--space-3-5`, `--space-4-5`) porque 10, 14 y 18px son los ritmos más usados del dashboard. El código existente conserva algunos valores fuera de escala (5, 7, 13 y 15px) convertidos a rem exactos para no alterar el diseño. El código nuevo usa solo la escala.

**Unidades.** Todo se mide en rem para respetar el tamaño de letra que elija el usuario en el navegador. Las excepciones son los anchos de borde y outline (px, para que las líneas finas no se vean borrosas) y los quiebres de `@media` (px).

**Patrones de layout.** `display` no se tokeniza, porque es estructura y no estilo. Para estructuras nuevas se reutilizan estos patrones:
- **Fila con separación:** `display: flex; align-items: center; gap: var(--space-2-5)`. Se usa en acciones de la barra superior y en encabezados con botones.
- **Grilla de tarjetas:** `display: grid; grid-template-columns: repeat(auto-fit, minmax(…, 1fr)); gap: var(--space-4-5)`. Se usa en métricas y cobertura.
- **Pila vertical:** `display: grid; gap: var(--space-2-5)`. Se usa en listas de hallazgos y formularios.

**Responsive.** Hay quiebres en 1050px, 900px y 720px, y viven en `styles/responsive.css`, al final de la cascada. Debajo de 720px la barra lateral pasa a ser una barra fija superior (`--z-sticky`).

## Elevation & Depth

El sistema es **plano con capas tonales**. La jerarquía la dan los saltos de tinta: Hundida (inputs y código), Noche (fondo), Superficie (paneles), Flotante (diálogos y menús) y Elevada (hover). Solo lo que flota sobre la página lleva sombra, y la capa de apilamiento la deciden los tokens `--z-*`.

### Shadow Vocabulary
- **Popover** (`box-shadow: 0 0.75rem 1.875rem #00000055`, `--shadow-popover`): ayuda contextual flotante.
- **Floating** (`box-shadow: 0 1.125rem 3.125rem #00000066`, `--shadow-floating`): menú de exportación.
- **Drawer** (`box-shadow: -1.25rem 0 4.375rem #00000066`, `--shadow-drawer`): panel lateral de detalle.
- **Dialog** (`box-shadow: 0 1.375rem 5rem #00000088`, `--shadow-dialog`): diálogos modales.
- **Accent halo** (`box-shadow: 0 0 0 0.1875rem` lima al 9%, `--shadow-accent-halo`): pulso de los indicadores "en vivo".

### Named Rules
**The Flat-By-Default Rule.** Paneles y tarjetas nunca llevan sombra; se separan por tinta y borde. La sombra se reserva para capas que flotan sobre la página.

## Shapes

Formas rectas y técnicas: esquinas a 0 en paneles, botones, inputs, chips y diálogos, con bordes de 1px. Los círculos (`--radius-round`) quedan para puntos de estado e indicadores. La escala `--radius-small` (0.5rem), `--radius-base` (1rem) y `--radius-big` (1.5rem) existe para componentes futuros que lo necesiten. Hoy no se usa, y usarla sería una decisión de diseño, no un retoque.

## Components

### Buttons
Técnicos y directos, en DM Mono y sin esquinas redondeadas.
- **Shape:** rectos (0), borde de 1px.
- **Primary:** fondo Lima Señal y texto Tinta Noche, DM Mono 600 a 0.6875rem, padding 0.5625rem × 0.75rem. Hover: Lima Señal Claro.
- **Ghost / Text:** sin fondo, texto Lima Señal a 0.75rem; hover subrayado.
- **Danger:** sin fondo, texto y borde rojo (borde al 40%), DM Mono 500 a 0.625rem. Hover: lavado rojo al 8%.
- **Danger solid:** la acción destructiva confirmada (por ejemplo «Borrar historial»). Fondo Rojo Alerta, texto Tinta Noche, mismo tamaño que Primary.
- **Disabled:** opacidad 0.45 y cursor bloqueado.

### Chips
- **Style:** sin fondo, borde de 1px (`--color-border-chip`), texto Gris Ceniza en DM Mono a 0.625rem, padding 0.25rem × 0.375rem.
- **State:** el estado cambia el color del texto y el borde a su color de estado con línea al 40% (confirmado = rojo, candidato o propuesto = ámbar, observado o registrado = azul).

### Cards / Containers
- **Corner Style:** recto (0).
- **Background:** Tinta Superficie. Las variantes teñidas (IA, guías y callouts) usan Musgo Profundo.
- **Shadow Strategy:** ninguna (ver The Flat-By-Default Rule).
- **Border:** 1px Línea Grafito.
- **Internal Padding:** 1.5rem (`--space-6`).

### Inputs / Fields
- **Style:** fondo Tinta Hundida, borde de 1px Línea Grafito, texto crema en DM Mono a 0.75rem, padding 0.75rem y sin outline del navegador.
- **Focus:** el borde pasa a Lima Señal.
- **Disabled:** texto `--color-text-disabled`.

### Navigation
- **Style:** barra lateral sobre `--color-surface-sunken`, con ítems de ancho completo y padding de 0.625rem en Gris Ceniza.
- **Hover:** texto crema sobre Tinta Elevada.
- **Active:** texto crema sobre `--color-surface-selected`, con borde izquierdo en Lima Señal.
- **Mobile:** debajo de 720px pasa a barra superior fija.

### Dialog
- Fondo Tinta Flotante, ancho máximo de 31.25rem, padding de 1.5625rem, borde de 1px `--color-border-overlay` con borde superior de 3px en Lima Señal y `--shadow-dialog`. El fondo de página se oscurece con `--color-scrim`.
- Accesibilidad: `role="dialog"`, `aria-modal`, título con `aria-labelledby`, foco inicial en la opción segura y Escape para cerrar en las confirmaciones.

## Do's and Don'ts

### Do:
- **Do** tomar cada color, tamaño, espaciado, sombra, capa y duración de `styles/tokens.css`, usando el token semántico por función (`var(--color-text-muted)`, `var(--space-3)`).
- **Do** agregar primero un color nuevo a la paleta (`--palette-*`) y después darle un rol semántico (`--color-*`).
- **Do** derivar las variantes con transparencia con `color-mix(in srgb, var(--palette-…) N%, transparent)`.
- **Do** usar Lima Señal solo en lo accionable o vivo, y los colores de estado para el estado.
- **Do** crear los componentes nuevos en `styles/components/<componente>.css` e importarlos en `styles.css` respetando el orden de la cascada.
- **Do** escribir las medidas nuevas en rem sobre la escala (`--space-*`, `--text-*`), salvo bordes y outline.

### Don't:
- **Don't** escribir hex, rgb ni px de espaciado sueltos en los componentes.
- **Don't** nombrar tokens por su valor (`--bg-primary: #c8f56a`): el lima es acento, no fondo.
- **Don't** usar Lima Señal como color de estado o decoración.
- **Don't** agregar sombras a paneles o tarjetas.
- **Don't** convertir `display` en variable: es estructura, no estilo.
- **Don't** redondear esquinas de los componentes existentes sin una decisión de diseño explícita.
