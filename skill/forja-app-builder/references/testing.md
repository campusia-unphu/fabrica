# Pruebas

Contenido: arnés · qué comprobar siempre · IA simulada · trampas conocidas · revisión visual.

## Arnés (`scripts/forja_test.py`, copiado a `tests/`)
```python
from forja_test import Harness
async def reply(prov, system, user, info):            # prov: openai|gemini|anthropic
    return ('j', {...})                                # JSON  ·  ('t', 'texto')  ·  ('err', 429, '{"error":{"message":"quota"}}')
async with Harness('index.html', reply, init_scripts=["localStorage.setItem('ia_openai_key','sk-test')"]) as h:
    await h.page.click('#btnEjemplo'); await h.esp("step===2")        # sondeo de condición JS
    await h.csp_bloquea(); await h.descarga('#btnCsv', '/tmp/x.csv'); await h.desborde_movil("go(2)")
    h.seen[-1]   # {'prov','model','system','user','imgs','json','auth'} de la última petición a un proveedor
```
Sirve las librerías de lectura desde `node_modules` **solo para sus URLs exactas** de `LIB`/`LIB_ESPEJO` (`NODE_MODULES=/ruta`; instala `mammoth@1.6.0 jszip@3.10.1 pdfjs-dist@3.11.174`); una URL de librería desconocida da 404 y se anota en `h.errors`. Con `h.sin_cdn = True` simula cdnjs y jsDelivr bloqueados y simula fuentes, OpenAI, Gemini, Claude y Crossref (`h.crossref = {doi: 'Título'|None}`). Requiere `pip install playwright` y `playwright install chromium`. Para ffmpeg/PIL (generar audio, vídeo, imágenes de prueba) úsalos aparte.

## Siempre
1. **CSP**: `fetch` a otro origen debe fallar. Y la app no carga recursos de otros orígenes salvo cdnjs/jsDelivr (solo si lee ficheros) y Google Fonts.
2. Sin errores de página (`h.errors == []`), también en el flujo de ejemplo.
3. El **ejemplo funciona sin clave**.
4. Flujo con IA simulada de punta a punta, incluido el **aviso previo** y el cierre con Escape.
5. **La IA miente en la prueba**: devuelve una cita inventada, un recuento inflado, un id repetido, un JSON roto una vez, un 429 sin saldo. Comprueba que el código los detecta y el mensaje es comprensible.
6. Los tres proveedores: la petición lleva la clave en la cabecera esperada (nunca en el cuerpo), el modelo configurado, JSON cuando se pide, y las imágenes en el formato del proveedor. `anthropic-dangerous-direct-browser-access` presente en Claude.
7. **Privacidad**: lo que viaja no contiene el nombre del estudiante ni correos; no hay `data:image` si el usuario desactivó imágenes.
8. Exportaciones: descarga real, abre el Word con `python-docx` (y, si hay LibreOffice, conviértelo a PDF y mira la captura), repite la descarga de Word con `h.sin_cdn = True`, parsea el CSV (BOM, `;`), el JSON se vuelve a importar.
9. **Persistencia**: recargar conserva el trabajo (incluido justo tras una llamada de IA).
10. Móvil (390px): sin desborde horizontal ni tras cargar datos, y con el menú/stepper completo.
11. Casos límite: fichero de formato no admitido (error, no excepción), entrada vacía, entrada enorme, quitar lo último, deshacer.
12. Si hay algoritmo: casos de verdad conocida y determinismo.
13. **Selector de modelos:** `ops = await h.modelos('openai'|'gemini'|'anthropic')` abre los ajustes, pega una clave, pulsa «Ver los modelos de mi clave» y devuelve las opciones del desplegable; el arnés simula los listados (`h.models`, incluye modelos que no son de texto para comprobar el filtro). Comprueba en los tres proveedores que aparecen, que elegir uno cambia `getMod()` y que «Otro modelo» abre el campo libre.
14. **Idiomas (es/en/pt; y ca/eu/gl si están activos):** `await h.faltan_traducciones() == []`; `await h.idioma('en')` / `'pt'` cambia portada, barra y ayuda y al volver a `'es'` se restaura el original; persiste al recargar y con `?lang=pt`; el ejemplo existe y sus citas se verifican en cada idioma; cambiar de idioma repinta resultados ya guardados; el prompt a la IA lleva el idioma pedido (`'English' in h.seen[-1]['user']`) y las citas se siguen verificando; un error de IA (429) sale traducido; móvil sin desborde en los tres idiomas.

## Trampas encontradas
- **`<datalist>` «vacío»:** un `<input list>` con valor ya puesto solo sugiere las opciones que contienen ese texto; la lista de modelos parecía no cargarse aunque la llamada funcionaba. Usa `<select>` (patrón §4) y pruébalo con `h.modelos()`, no solo comprobando que la petición salió.
- **Campos obligatorios de más:** un campo secundario marcado como obligatorio (una fecha, un presupuesto) bloquea la acción con un toast que pasa desapercibido; la prueba de flujo lo destapa al esperar el aviso previo. Obligatorio solo lo imprescindible para que la IA trabaje.
- Esperar a un texto que la app ya muestra **antes** de que termine la llamada de IA (p. ej. un comentario local que luego se sustituye) produce falsos fallos intermitentes: espera a una condición de estado (`S.run.fbIA`) y repite la batería varias veces antes de darla por buena.
- El aviso previo al envío aparece una sola vez por sesión: en la prueba, acéptalo la primera vez y no lo esperes después.
- `playwright.fill` falla si el campo está en otra pantalla (no visible): navega primero.
- Esperas por `wait_for_function` con expresiones que usan `await` no funcionan: sondea con `h.esp`.
- Varios `.cn-fb`/clases repetidas en pantallas distintas hacen ambiguos los selectores: acota por contenedor (`#fbMain .cn-fb`).
- El Chromium de pruebas no decodifica H.264/AAC: genera vídeos de prueba en WebM (`ffmpeg … -c:v libvpx -c:a libopus`).
- `fileinput` en modo `webkitdirectory` no se prueba bien: simula con `webkitRelativePath` o por función.
- Heredocs en bash con Python dentro: las comillas anidadas se rompen; guarda el script en un fichero y ejecútalo.
- Un `t` local (p. ej. `const {t, n} = scrub(…)`) tapa la función de traducción y rompe `t('…')` en esa función: renómbralo.
- Módulos concatenados: `const` de la app (p. ej. `STEPS`) no existen cuando se carga un módulo; léelos dentro de funciones o inicializa desde `iniciaUI()`.
- El texto nuevo del HTML se inserta con `</script>` dentro de un literal: escríbelo `<\/script>` o `'</'+'script>'` (si no, el HTML se corta).

## Revisión visual (obligatoria)
Captura portada, pantalla de trabajo con datos, resultados y móvil (`h.shot()`); recorta capturas largas (el visor admite ≤8000px). Busca: tablas deshechas por clases de Forja, botones oscuros por `.chip`, controles sin separación, texto cortado, barra inferior tapando contenido, desbordes. Arregla y vuelve a pasar la prueba completa.

- **Elimina el código duplicado antes de montar**: si tu módulo define `esc`, `norm`, `md`… el montaje falla con «already declared». Busca en `forja/js` antes de nombrar una utilidad.
- **Prueba la lógica pura en Node con `vm`** (carga los ficheros de `app_js` en un contexto) y la interfaz en Playwright: la primera permite miles de variantes por segundo.
- **Un LU con pivote parcial debe aplicar TODOS los intercambios de filas al vector antes de la sustitución hacia delante**; si no, solo falla cuando el pivote cambia (y tus pruebas simples pasan). Prueba con circuitos aleatorios y con fuentes dependientes.
- Un cociente de verificación (residuo / corriente) carece de sentido cuando todas las magnitudes son ≈ 0: define un umbral por debajo del cual no hay nada que verificar.
- Las pruebas con ejercicios aleatorios pueden exigir sin querer una propiedad que no siempre se da (p. ej. «el enunciado contiene un decimal»): fija la semilla.

- **«No se pudo cargar una librería: ¿hay conexión?» al descargar Word.** El arnés antiguo servía cualquier URL que *contuviera* «docx» desde `node_modules`, así que la prueba pasaba aunque la ruta de cdnjs diera 404 en producción (además de bloqueadores, proxies de universidad o falta de red). Solución: Word y ZIP se escriben sin librerías (`70-report`), el arnés solo sirve URLs exactas y la prueba de humo descarga el Word con `h.sin_cdn = True` y lo abre con `python-docx`. Si añades una librería a `LIB`, añade su espejo en `LIB_ESPEJO`, su URL exacta en `Harness.LIBS` y comprueba la ruta contra el paquete npm de esa versión (`npm pack paquete@versión && tar tzf …`).
