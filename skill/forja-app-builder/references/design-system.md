# Sistema de diseño Forja

Contenido: tokens · estructura de página · componentes · clases reservadas (¡colisiones!) · maquetación y responsive · accesibilidad · iconos.

## Tokens (en `forja/forja-base.css`)
Colores: `--tinta #0F2237` (texto y fondo oscuro), `--acero #2E4B6B`, `--acero-claro #7C93AC`, `--gris #5D7691`, `--papel #F3F6FA` (fondo), `--linea #D8E0E9`, `--linea-2 #E8EEF4`, `--brasa #E4572E` (acento principal, naranja), `--brasa-osc #C9441F`, `--brasa-suave #FDEBE4`, `--forjado #0E7C6B` (verde, "correcto"), `--forjado-suave #E0F3EE`, `--aviso #8A3617`. Acentos de sección: `#6B4FD8` violeta, `#1F6FB2` azul, `#0E8C7A` verde, `#C98200` ámbar, `#E4572E` naranja.
Tipografía: `--display` (Bricolage Grotesque, títulos), `--texto` (Instrument Sans), `--mono` (JetBrains Mono, etiquetas pequeñas). Las fuentes se piden a Google Fonts con fallback; **sin red todo sigue legible**.
Sombras `--sombra`, `--sombra-alta`; radio `--r` (14px).

## Estructura de página (la que genera `new_app.py`)
`.topbar` (logo · `.stepper` · `.tb-tools` · `.progress`) → `<main id="app">` con `<section class="screen" data-step="N">` → `<footer>` → `.bottomnav` → modales → `#toast`.
- **Pantalla 0 = portada**: `.hero` (eyebrow en mono, `h1` con `<em>` en naranja, `.lede`, botones, tarjetas de autor) + `h2.sec-title` + `.journey` (pasos) + `.zonas` ("dónde va cada cosa").
- **Pantallas de trabajo**: `header.sh` (icono de color + "Paso n de N" + `h2` + `.sh-lede`) seguido de `.card`s.
- Una sola pantalla `.on` visible; `go(i)` la cambia y repinta.

## Componentes
- **Botones**: `.btn` + `btn-primary` (naranja) · `btn-ghost` · `btn-big` · `btn-sm` · `btn-word` (azul, para Word).
- **Tarjeta**: `.card` (`h3` dentro). Aviso: `.aviso` (ámbar-rojizo). Éxito: `.okbox`. Ayuda bajo campo: `.help`. Vacío: `.empty`.
- **Campos**: `.field > label + input|select|textarea` (los estilos de formulario están en `app.css`). Fila de clave: `.keyrow` + `.eye`.
- **Journey**: `.journey > .jstop[style="--c:#6B4FD8"]` con `.jn` (número), `.ji` (icono), `b` y `span`.
- **Pestañas/segmentos**: `.tabs > button[aria-pressed]` (en `app.css`) y `.seg` (en las apps de imagen).
- **Modales**: `.modal > .modal-box > (.modal-head + .modal-body)`; se abren con `.on`. Cierre con `data-close`, clic fuera o Escape (lo gestiona `60-nav.js`).
- **Toast**: `toast('texto', ms)`.
- **Modelo de IA**: `select#selModelo` + `input#modelo[hidden]` (campo libre para «Otro modelo»). No uses `<datalist>` para listas que deben verse enteras.
- **Selector de idioma** (hasta seis: es, ca, eu, gl, en, pt): `.tb-lang > select.tb-sel#selLang` en `.tb-tools` (lo genera la plantilla; se rellena con `initI18n()` y desaparece si `langs` tiene un solo idioma). Reservadas: `tb-lang`, `tb-sel`. En móvil el selector ocupa la fila del stepper: no le añadas más botones a la barra.
- **Tarjetas de autor** (`.fa-autores`): iniciales en cuadrado de color, nombre en `--display`, afiliación, ORCID en mono verde enlazado a orcid.org. Con 2+ autores, "×" entre ellos. Crédito de la idea en `.fa-idea`.

## Clases de Forja que NO debes reutilizar para otra cosa
`row` (flex), `rec` (píldora verde), `chip`, `chips` (píldoras oscuras), `n`, `t`, `on`, `bl`, `lab`, `lbl`, `part`, `parts`, `agent*`, `doc*`, `done`, `draft`, `drop`, `err`, `note`, `res-head`, `tip`, `sum`, `stat`, `stats`, `hist`, `hidden`, `light`, `open`, `over`, `pill`, `sticky`, `cols`, `code`, `badge`, `acc`, `area`, `ai`, `emo`, `meta`.
Consecuencias reales vistas: una tabla con `<tr class="row">` se deshizo (flex); los botones `.chip` salieron oscuros con texto blanco; `.drop` tiene estilo propio. Soluciones: usa un prefijo propio (`fa-`, `nu-`, `cn-`…), sube la especificidad (`.readout .chip{…}`) o renombra (`tr.nrow`). Otra trampa: en `.card`, el `h3` es un contenedor **flex con huecos**; si metes dentro botones o términos en línea (`<h3>¿Hojas <button>opuestas</button>?</h3>`) se separan del texto y se vuelven bloques. Para títulos con contenido en línea usa un `h3` con clase propia y `display:block`. Antes de nombrar una clase nueva: `grep -c "\.nombre" forja/forja-base.css`.

## Maquetación y responsive
- Contenedor ancho máximo ~1180px; rejillas con `grid-template-columns:minmax(0,1fr)` (el `1fr` a secas se estira con contenido largo y provoca **desborde horizontal en móvil**).
- Si una pantalla tiene un **lienzo** (canvas) cuyo tamaño depende del ancho, repíntalo en `go()` al entrar; con la pantalla oculta `clientWidth` es 0.
- **Stepper con muchos pasos**: muestra solo el nombre del paso actual (regla ya en `app.css`); con 8 pasos no cabe de otro modo.
- Barra inferior fija (`.bottomnav`): deja `padding-bottom` de ~100px en el pie para que no tape contenido.
- Tablas largas: contenedor con `overflow:auto` y cabecera `position:sticky`.
- Respeta `prefers-reduced-motion`.

## Accesibilidad mínima
`aria-label` en botones solo-icono, `aria-pressed` en conmutadores, `role="status"` en toasts y estados, `aria-live` donde cambie el resultado, foco visible, contraste del texto sobre `--tinta` ≥ 4.5:1 (en la portada, `#C3D3E2` o más claro). Los diagramas/imágenes generados llevan `<title>`/`<desc>` o texto alternativo.

## Iconos
`forja/icons.svg` (símbolos `i-<nombre>`): key grid pencil sliders play rocket chat quiz cards doc bulb help right left check download upload save github archive bookmark globe sparkles eye trash up down plus user cpu form monitor tablet phone refresh flame folder shield users ext x book copy print clock target scale calendar leaf. Uso: `<svg class="i"><use href="#i-doc"/></svg>`.
Para otros, añade `src/icons-extra.svg` con `<symbol id="i-nombre" viewBox="0 0 24 24">…</symbol>` (trazo, sin relleno) y `build.py` lo incorpora. Ya probados: compass, pulse, chart, building, nucleo.
