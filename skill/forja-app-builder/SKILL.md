---
name: "forja-app-builder"
description: "Crea apps Forja de un solo HTML (es/en/pt, ORCID, GitHub Pages, Zenodo DOI) a partir de una idea, cuaderno, rúbrica o la Guía Docente de una asignatura (autopsia, sistema de aprendizaje adaptativo, coautoría)."
---

# Forja App Builder

Convierte una idea (a menudo de otra persona: un profesor, un cuaderno, una rúbrica, **la Guía Docente de una asignatura**) en una app Forja: **un solo HTML**, que funciona en el navegador con la clave de IA de cada persona, con **autores con ORCID visibles y citables**, probada y publicable con DOI.

Úsala siempre que pidan construir una app, herramienta o aplicación estilo Forja; cuando mencionen autores, coautores u ORCID de una app; cuando quieran generalizar la idea de otra persona a más asignaturas, grados o másteres; cuando pidan **el sistema de aprendizaje de una asignatura a partir de su Guía Docente** (o un análisis crítico de la guía para construirlo); o cuando pidan publicar, añadir un autor o un ORCID, o sacar una nueva versión. Úsala aunque no digan skill ni Forja: cualquier «hazme una app para esto» en contexto académico entra aquí.

Todo lo que hay aquí sale de construir y publicar más de una docena de apps así. Los atajos que se tomaron mal (y se corrigieron) están en `references/`.

## Resultado esperado

1. Un proyecto con `index.html` autocontenido, `README.md`, `CITATION.cff` y `LICENSE` (MIT) coherentes con los autores.
2. Portada con tarjetas de autor (nombre, afiliación, ORCID enlazado) y, si procede, el crédito de la idea original.
3. **Tres idiomas de serie: español (por defecto), inglés y portugués** (y, si se piden, **català, euskara y galego**: `langs` admite es, ca, eu, gl, en, pt), con selector en la barra superior; todo el texto de la interfaz, los mensajes, el ejemplo y la respuesta de la IA en el idioma elegido (patrón 14).
4. Un ejemplo que funciona **sin clave de IA**, en cada idioma.
5. Pruebas pasadas con IA simulada (y capturas revisadas), incluidas las de idiomas.
6. Si el usuario lo pide: repo + Pages + DOI + ficha del catálogo, verificados.
7. En **modo asignatura** (ver sección propia): además, la autopsia de la Guía Docente, el currículo como datos (`src/curriculum.js`) y las pruebas de accesibilidad, sin red y en gama baja.

## Flujo

### 1. Entender la idea y a las personas
- Si hay un fichero adjunto (cuaderno `.ipynb`, Word, rúbrica, Guía Docente…), **léelo entero antes de preguntar**: `extract-text` o el skill `file-reading`. Resume su idea en 4-5 líneas y devuélvesela al usuario: es lo que hace que las preguntas sean buenas.
- Si el material es una **Guía Docente** o piden «la app de la asignatura X», pasa al **modo asignatura** (más abajo): la Fase 0 va antes de preguntar y antes de escribir código.
- **Busca claves de API en texto plano** en lo que te den (`sk-…`, `AIza…`). Si las hay: no las repitas jamás, avisa y pide que se revoquen. En la app, la clave siempre la pone cada persona.
- Anota **quién aporta qué**: idea original, desarrollo, supervisión. Eso decide el orden de autores y el crédito de la portada.
- Mira qué existe ya en el catálogo (`fborrasumh.github.io/ia`, repos) para no duplicar nombre ni función. Propón un nombre con sufijo `IA` y compruébalo (repo y catálogo).

### 2. Preguntar lo que cambia la arquitectura (máx. 3 preguntas, con `ask_user_input_v0`)
Antes del bloque de preguntas, di en un párrafo qué has entendido y **qué vas a dar por hecho** (defaults). Pregunta solo decisiones que cambian de verdad la app; el banco, por tipo de app, está en `references/questions.md` (y, para asignaturas, en la sección del modo asignatura). No preguntes lo que puedes decidir tú ni lo que el usuario ya dijo.

### 3. Autores con ORCID — antes de escribir código
- Pide **nombre completo, afiliación y ORCID** de cada autor. **Nunca inventes** un ORCID, una afiliación ni una conformidad con la licencia.
- Valida: `python3 scripts/validate_orcid.py 0000-0002-5519-4573 …` (formato y dígito de control).
- Un autor sin ORCID se admite (se añade luego con una versión nueva), pero dilo.
- Antes de publicar con MIT, el usuario debe confirmar que cada coautor está de acuerdo. Detalles y decisiones de orden en `references/authors-orcid.md`; para coautores que se suman a lo largo del tiempo, ver «Gobernanza de la coautoría» en el modo asignatura.

### 4. Crear el proyecto
```bash
cp <skill>/assets/scaffold/app.example.json app.json     # edítalo: slug, name, textos, authors, catalog, langs e i18n (portada en en/pt)
python3 <skill>/scripts/new_app.py --config app.json --out ./miapp
```
Genera `miapp/` con `forja/` (CSS, iconos y módulos JS del skill), `src/` (`body.html`, `app.css`, `app.js`: lo que editas), `tests/`, `build.py` y el `index.html` ya montado. El esqueleto **ya funciona** (analiza un texto y verifica citas); edítalo, no lo escribas desde cero.

Módulos (en `forja/js/`, se concatenan en este orden; quita los que no uses en `app.json → modules`):
`00-utils` · `10-persist` (IndexedDB) · `20-providers` (OpenAI/Gemini/Claude, visión) · `30-verify` (citas, cifras, anonimización, Markdown) · `40-extract` (Word/PDF/PowerPoint/imágenes) · `50-transcribe` (audio/vídeo, opcional) · `60-nav` (stepper, modales, ajustes de IA con desplegable de los modelos de cada clave) · `65-i18n` (idiomas es/en/pt: `t()`, selector, diccionario base; **siempre se incluye**) · `70-report` (Word, ZIP y CSV **escritos en el propio navegador, sin librerías ni red**: `wordDeMarkdown`, `wordDeXml` + `wPara`/`wTabla`, `zipDe`).
**Idiomas:** `app.json → langs` (por defecto `["es","en","pt"]`; el español va primero) e `i18n.en` / `i18n.pt` con `eyebrow`, `h1`, `lede` (y `title`) de la portada: `new_app.py` **se niega a generar** la app si faltan. Los diccionarios de la app viven en `src/i18n.js` (se genera) y se incluyen solos en el montaje.
La CSP se genera sola con solo los orígenes que usan los módulos incluidos.
Para apps STEM con solución calculable (problemas, exámenes individualizados) mira el patrón 16 de `references/patterns.md`. Opciones útiles de `app.json`: `app_js` (lista de ficheros de `src/` que se concatenan tras los módulos; úsalo cuando la app es grande y la divides en `datos.js`, `nucleo.js`, `ui.js`…; en modo asignatura, `curriculum.js` va primero), `capture_src: true` (guarda una copia fiel del HTML para generar «páginas para el alumnado»), y en `60-nav.js` la constante opcional `HUBS` para **secciones fuera del recorrido lineal** (glosario, práctica, progreso, profesorado), con `data-step` ≥ `STEPS.length`. Separa la lógica pura (validación, rutas, rúbrica, retos, modelo de dominio) de la interfaz: se puede probar en Node sin navegador.

### 5. Construir
Lee `references/design-system.md` (componentes, clases reservadas de Forja que no debes reutilizar) y `references/patterns.md` (los patrones que hacen fiable una app con IA). Resumen de principios:

- **La IA propone, el código comprueba.** Toda cita, cifra o recuento que afirme la IA se contrasta por código con el material; lo que no se puede comprobar se marca, no se oculta.
- **Privacidad por defecto.** Procesa en el navegador. Lo que sale hacia un proveedor sale **enmascarado** (`scrub`) y **tras un aviso previo con muestra** (`pideEnvio`). Las imágenes no se pueden enmascarar: avísalo.
- **El ejemplo funciona sin clave** y sin red. Es lo primero que probará quien llegue.
- **El usuario decide.** Si es evaluación, la IA no pone la nota; si es tutoría, no escribe el trabajo. Que quede registrado quién decidió qué.
- **Guarda en cuanto pagas.** Tras una llamada de IA, `await guardaYa()`.
- **Dilo con honestidad:** límites visibles en la app (ayuda y README), nunca "certifica", "garantiza" o "valida" lo que solo es una guía.
- **Tres idiomas desde el primer momento** (español por defecto, inglés y portugués): el español se escribe en el HTML y el JS, y se traduce con `data-i18n` / `t('…')` y los diccionarios de `src/i18n.js`. Nada de texto de interfaz sin marcar, nada de frases ya traducidas guardadas en el estado (se traducen al pintar), y a la IA se le pide el idioma con `INSTR_IDIOMA()` dejando las citas literales en su idioma original. Detalle en `references/patterns.md` §14.
- Una pantalla por intención, 3-8 pasos; `go(i)` repinta; cualquier cosa que mida el ancho (lienzos) se recalcula al entrar en su pantalla.

### 6. Probar de verdad
Copia/amplía `tests/smoke_test.py` y usa `tests/forja_test.py` (IA simulada de los tres proveedores, bloqueo de CSP, descargas, móvil). Checklist y trampas en `references/testing.md`. Incluye siempre en la IA simulada **una cita inventada** y **un recuento erróneo** y comprueba que el código los pilla. Comprueba el desplegable de modelos en los tres proveedores (`h.modelos()`) y los idiomas: `h.faltan_traducciones()` debe dar `[]`, cada idioma repinta todas las pantallas y el ejemplo existe en los tres. Revisa capturas de portada, pantalla de trabajo y resultados en escritorio y móvil; arregla antes de entregar. En modo asignatura añade las pruebas de accesibilidad, sin red y gama baja (ver más abajo).
```bash
cd miapp && python3 build.py && node --check all.js
NODE_MODULES=/ruta/node_modules python3 tests/smoke_test.py   # mammoth@1.6.0 jszip@3.10.1 pdfjs-dist@3.11.174 (solo para LEER ficheros)
```

### 7. Entregar
Copia a `/mnt/user-data/outputs/<slug>/index.html` y `present_files`. El mensaje final (breve, sin relleno) dice: qué hace; qué verifica el código y qué hace la IA; privacidad; **límites reales y qué no se probó** (p. ej. "no con clave real"); y qué falta para publicar (conformidad MIT, ORCID pendientes). Ofrece publicar; no publiques sin que lo pidan.

### 8. Publicar (solo si lo piden)
```bash
python3 <skill>/scripts/publish_app.py --project ./miapp --env-file tokens.sh --dry-run   # ensayo
python3 <skill>/scripts/publish_app.py --project ./miapp --env-file tokens.sh             # repo + Pages + DOI + catálogo
```
Aborta si hay claves en `index.html`/`README.md`, si el README tiene texto de plantilla o si falta la ficha del catálogo; crea repo, sube `index.html`/`README`/`LICENSE`, activa Pages, acuña el DOI **con todos los autores**, pone el DOI en el README, valida `CITATION.cff` y verifica Zenodo, borradores huérfanos, catálogo y Pages. Para añadir un autor/ORCID o cambiar la app después: `scripts/zenodo_new_version.py` (nueva versión; el DOI de concepto no cambia). Más en `references/publishing.md`.
Los tokens viven solo en el entorno del proceso. Nunca los muestres; al terminar, recuerda al usuario revocarlos si los pegó en el chat.

## Cuando hay otra persona detrás de la idea
Generalizar la idea de un colega (cuaderno, rúbrica) es el caso habitual. Reglas: conserva sus principios pedagógicos, dale **crédito explícito** (portada, README, meta, JSON exportado), no cambies su criterio sin decirlo (si su cuaderno daba feedback sin notas, la app no pone notas), y conviértelo en herramienta para **todos** sus casos de uso (otras asignaturas, grados, idiomas) con perfiles/plantillas en vez de código a medida.

## Modo asignatura: de la Guía Docente al sistema de aprendizaje

Cuándo: adjuntan una Guía Docente, piden «la app / el sistema de aprendizaje de la asignatura X», o llega un prompt grandilocuente del tipo «forja el referente absoluto / estándar mundial». **Aprovecha la exigencia y traduce la retórica en criterios comprobables.** Ni en el chat, ni en la app, ni en el README escribas «superior a todo lo existente», «definitivo», «estándar mundial» o «revolucionario»: afirma solo lo que se ha medido, frente a qué y con qué datos. Una app que promete más de lo que demuestra pierde la confianza del profesorado que tendría que adoptarla.

### Fase 0 — Autopsia de la Guía Docente (antes de preguntar y antes del código)
Lee la guía entera. Si no está adjunta, pídela; **nunca** reconstruyas una guía de memoria ni supongas el código o el nombre de la asignatura. Entrega en el chat (o en un documento si el usuario lo quiere conservar) un análisis con:
1. **Ficha** copiada literalmente: código y nombre exactos, titulación, curso, semestre, ECTS, carácter, idioma, profesorado. Lo que no aparece se marca «no consta».
2. **Matriz de alineación constructiva**: resultados de aprendizaje (RA) / competencias ↔ contenidos ↔ actividades ↔ instrumentos de evaluación (con su peso). Señala RA que nada evalúa, evaluación que no mide ningún RA y competencias declaradas sin actividad.
3. **Carga real**: horas por ECTS (25-30 h en España) frente a las actividades declaradas; reparto presencial / autónomo; semanas con picos.
4. **Evaluación**: pesos que no suman 100, criterios vagos («participación», «actitud»), falta de evaluación continua o de feedback antes de la nota, recuperación y convocatoria extraordinaria poco claras.
5. **Ambigüedades**: RA con verbos no observables («conocer», «comprender») y su reescritura medible propuesta (taxonomía de Bloom revisada); prerrequisitos implícitos; bibliografía antigua o inexistente (comprueba los DOI con Crossref; no inventes alternativas).
6. **Accesibilidad y equidad**: materiales, adaptaciones, dependencia de horarios o dispositivos.
7. **Palancas**: dónde la práctica de recuperación, el espaciado o el feedback inmediato rendirían más (temas de alta dificultad, RA con mucho peso y poca práctica).
Reglas: cada hallazgo cita la **sección o página** de la guía y, si cita texto, es literal (la IA propone, el texto lo comprueba). Crítica dura con el documento, respetuosa con quien lo escribió.
Cierra con **un único golpe de timón**: una propuesta concreta que quepa en una app Forja, con el problema que ataca (con su referencia en la guía), cómo se medirá su efecto y su riesgo principal. Ejemplo: «Banco de práctica de recuperación espaciada por RA, con diagnóstico inicial y ruta adaptativa, para los RA 3-5 que suman el 60 % de la nota y no tienen práctica evaluable». Después pide luz verde, autores y ORCID.

### Fase 1 — Visión por actor
Un párrafo para estudiante, profesorado, institución y sociedad: qué cambia para cada uno y con qué indicador se sabrá. Sin promesas que no tengan indicador.

### Fase 2 — Arquitectura que cabe en Forja
- **Currículo como datos**: `src/curriculum.js` generado de la guía (RA con su texto literal, temas, ítems vinculados a un RA y a un nivel de Bloom, pesos de evaluación). Otra universidad adopta la app cambiando este fichero, no el código.
- **Adaptación real y explicable**: modelo de dominio por RA en lógica pura (p. ej. Elo o BKT simplificado, con olvido por tiempo); reglas deterministas para elegir la siguiente actividad; la ruta se recalcula tras cada respuesta y el estudiante ve **por qué** le toca lo que le toca. La IA genera variantes y feedback; el código comprueba las soluciones (patrones 15 y 16).
- **Ciencia del aprendizaje con evidencia sólida**, no «neuro-marketing»: práctica de recuperación, espaciado, intercalado, ejemplos resueltos con retirada gradual, feedback elaborado inmediato, gestión de la carga cognitiva. Nada de estilos de aprendizaje ni mitos similares. Cada mecanismo, con su referencia real y DOI comprobado en la ayuda de la app.
- **Evaluación continua y multimodal**: ítems autocorregidos por código + respuestas abiertas, imágenes o audio con feedback de la IA que **confirma el profesorado** (patrones 8 y 10). La IA nunca pone la nota.
- **Offline-first y gama baja**: un HTML, sin frameworks; banco de ítems, práctica y progreso funcionan sin clave y sin red; solo la IA necesita conexión. Presupuesto orientativo: HTML < 1,5 MB y primera pantalla útil en < 3 s con la CPU ralentizada ×4. Un service worker o un manifest son ficheros extra en Pages: opcionales, y solo si se prueban.
- **Accesibilidad**: objetivo **WCAG 2.2 AA verificado** más los criterios AAA que son viables (contraste 7:1 en texto, sin límites de tiempo, objetivos táctiles grandes, ayuda contextual, foco visible). No afirmes «AAA» de toda la app: el W3C no lo considera alcanzable como requisito general; di qué criterios AAA se cumplen.
- **Datos y evidencia**: registro local de eventos (JSON tipo xAPI) en IndexedDB; exportación **voluntaria y anonimizada** por el estudiante (seudónimo, sin texto libre por defecto), con diccionario de datos; el profesorado agrega los ficheros (patrón 17). La app produce el dataset y el script de análisis; **no** produce por sí sola «evidencia publicable». Para publicar hacen falta aprobación del comité de ética (OEP en la UMH), consentimiento informado, RGPD y, idealmente, un diseño preregistrado (OSF) con grupo de comparación. Dilo en la ayuda y en el README.
- **Mejora continua, con humano en el bucle**: panel del profesorado con analítica de ítems (dificultad, discriminación, distractores que nadie elige, RA con dominio bajo) que **propone** cambios; el profesorado los acepta y cada cambio aceptado sale como versión nueva en Zenodo con su nota de cambios. Nada de código que se reescribe solo.
- **Interoperabilidad realista**: exporta el banco de ítems a Moodle XML o GIFT y los resultados a CSV. LTI, SSO institucional (SIR, eduGAIN) e identidad federada necesitan servidor: no caben en un HTML; dilo en lugar de simularlo. ORCID y DOI se integran en autoría, citas y publicación.

### Gobernanza de la coautoría (profesorado que se suma)
- La licencia MIT **no requiere firma**; lo que se registra es la **conformidad** de cada coautor con publicar su aportación bajo MIT. Mecanismo recomendado: un commit con `Signed-off-by: Nombre <correo>` (estilo DCO) o una issue/PR desde su cuenta de GitHub, con su ORCID; la firma criptográfica (commit firmado con SSH/GPG, o certificado FNMT) es opcional y se dice que lo es.
- «Inmutable» significa: historial de git + versiones de Zenodo con DOI, que no se pueden borrar. Cada incorporación = versión nueva (`zenodo_new_version.py`) con el autor añadido en portada, README, `CITATION.cff` y Zenodo.
- Explicita quién es **autor** y quién **colaborador**, y qué hizo cada uno con roles CRediT (conceptualización, software, recursos, validación…) en el README.
- Para los **datos y contenidos pedagógicos**, avisa de que MIT es una licencia de software: lo habitual es CC BY 4.0 (contenidos) y CC0 o CC BY (datos). Decide el usuario; si mantiene MIT para todo, se respeta.

### Preguntas propias del modo asignatura (máx. 3)
¿Qué parte de la asignatura ataca la primera versión (el golpe de timón / un bloque de temas / todos los RA)? · ¿quién la usa primero (solo alumnado / alumnado + panel del profesorado)? · ¿se va a investigar con ella (sí, con comité de ética / quizá más adelante / no)? — esta última decide si se incluye registro de eventos y exportación anonimizada.

### Fase 3 — Primer artefacto vivo
El golpe de timón construido con el flujo normal (pasos 2-8): `curriculum.js` desde la guía, ejemplo sin clave con ítems ficticios marcados, lógica pura probada en Node (modelo de dominio: mismos eventos → misma ruta) y estas pruebas extra en Playwright:
- **Accesibilidad**: inyecta `axe-core` (npm) en cada pantalla e idioma; cero infracciones AA. Navegación completa solo con teclado.
- **Sin red**: `context.set_offline(True)` tras cargar; la práctica y el progreso siguen funcionando.
- **Gama baja**: CDP `Emulation.setCPUThrottlingRate` ×4 + perfil móvil; mide el tiempo hasta la primera pantalla útil.

### Fase 4+ — Ciclos
Cada versión cierra con: qué se midió (y con cuántas personas), qué cambió, qué evidencia hay y cuál no, y el siguiente paso concreto. La adopción por otras universidades se facilita con una guía de adopción en el README (cambiar `curriculum.js`, traducir, publicar), no con proclamas.

## Cuándo leer cada referencia
| Necesitas… | Lee |
|---|---|
| Componentes, tokens, clases a evitar, responsive | `references/design-system.md` |
| Verificación por código, privacidad, lotes, modo alumnado, registro de autoría, IA con imágenes/audio | `references/patterns.md` |
| Idiomas (es/en/pt, y ca/eu/gl opcionales), `t()`, diccionarios, idioma de la IA | `references/patterns.md` §14 |
| Selector de modelos de la clave (y por qué no `<datalist>`) | `references/patterns.md` §4 |
| Tutor que no sopla la solución; problemas con solución calculada | `references/patterns.md` §15-16 |
| Herramienta de equipo sin servidor: expediente JSON en Drive/OneDrive, fusión y copias | `references/patterns.md` §17 |
| ORCID, orden de autores, licencia, nombres, `CITATION.cff` | `references/authors-orcid.md` |
| Arnés de pruebas, checklist, fallos típicos | `references/testing.md` |
| GitHub, Pages, Zenodo, catálogo, nuevas versiones, tokens | `references/publishing.md` |
| Qué preguntar según el tipo de app | `references/questions.md` |
| Guía Docente, autopsia, adaptación, evidencia, coautoría que crece | sección «Modo asignatura» de este fichero |

## Reglas de oro (por qué importan)
- Un ORCID inventado o una afiliación supuesta quedan archivados en Zenodo con DOI; corregirlos exige una versión nueva.
- Una clave en el HTML publicado es una clave comprometida: queda en GitHub, en Zenodo y en cachés.
- Una cita "verificada" que no se verificó destruye la confianza en toda la app: si el código no puede comprobarlo, la interfaz lo dice.
- Una app solo en español deja fuera a buena parte del público iberoamericano y de las colaboraciones internacionales: los tres idiomas son parte del producto, no un extra. Un hueco de traducción se ve como mezcla de idiomas y se detecta con `i18nFaltan()`.
- Cada llamada a la IA cuesta dinero a otra persona: aviso previo, estimación de uso y opción de probar con un solo elemento.
- **Descargar nunca depende de la red.** Word, ZIP y CSV se generan con `70-report` sin cargar nada; no vuelvas a `cargaLib([LIB.docx])` ni a JSZip para escribir. Si un informe necesita algo más (tablas, estilos), amplía `wordDeXml`. Un «No se pudo cargar una librería» al pulsar «Descargar Word» fue un fallo real: una URL de cdnjs que las pruebas no detectaban.
- **Una autopsia sin cita a la guía es opinión.** Cada hallazgo señala su sección; lo que no consta se dice, no se rellena.
- **Superioridad se demuestra, no se declara.** Ni «AAA», ni «evidencia científica», ni «mejor que X» sin la prueba, el estudio o la comparación que lo respalde.