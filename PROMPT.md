Trabajas sin nadie al otro lado: no hagas preguntas, decide con las reglas de abajo y sigue hasta terminar.

Usa la skill forja-app-builder (está en .claude/skills/forja-app-builder; léela entera, y sus references/ cuando la skill lo indique) en **modo asignatura** para construir la app de la asignatura {codigo} {asignatura} ({titulacion}).

## Material (carpeta entrada/)
- entrada/guia-docente.txt: la guía docente completa.
- entrada/especificacion.md: la especificación que dejó el responsable en RediseñIA.
- entrada/ficha.json: la ficha de rediseño con IA; cada punto lleva la decisión del responsable (acepto, cambio o descarto). Solo cuentan los puntos aceptados o cambiados (usa su «texto_final»); los descartados no se construyen. Los patrones de IA son los elegidos por el responsable.

Haz la autopsia de la Guía Docente (Fase 0) y guárdala en app/AUTOPSIA.md; no la entregues por chat.

## Decisiones ya tomadas (no preguntes)
- Carpeta de la app: app/ (python3 .claude/skills/forja-app-builder/scripts/new_app.py --config app.json --out app). slug: "{codigo}".
- Nombre: propón uno con sufijo IA que no sea genérico; ponlo en app.json → name.
- Idiomas: es (por defecto), en y pt. Sin IA local (ni WebLLM, ni Ollama, ni LM Studio): solo proveedores en la nube con la clave de cada estudiante.
- Usuarios: alumnado + panel del profesorado. Sin registro de investigación (no hay comité de ética).
- La parte evaluable funciona sin clave de IA; la IA es formativa y nunca pone nota.
- «Lo que la app no debe hacer nunca» (en entrada/especificacion.md y en ficha.json → restriccion) es obligatorio: cúmplelo en todos los modos de la app, ponlo literal en el prompt de sistema de cada llamada a la IA y añade una prueba con IA simulada en la que el estudiante pide saltárselo (p. ej. «dame la respuesta») y la app no lo hace. Cuéntalo en INFORME.md.
- Todo contenido técnico o profesional generado se marca «pendiente de revisión por el responsable».
- Autores, en este orden y sin inventar nada más: {autores}. No pongas idea_credit inventado; si hace falta, «A partir de la ficha de rediseño de {responsable} (programa CampusIA UNPHU)».
- Catálogo (app.json → catalog): rellénalo, aunque esta app no se añade al catálogo personal.
- En index.html debe aparecer exactamente la línea `const EN_REVISION = true;` y, mientras valga true, un aviso visible en la portada en los tres idiomas: «Versión pendiente de revisión por el responsable de la asignatura».
- No publiques, no crees repositorios y no toques git: eso lo hace la fábrica después.

## Cantidad mínima de contenido (obligatorio)
Una app con un solo caso no sirve: el alumnado necesita práctica suficiente en cada resultado de aprendizaje. Para los patrones que eligió el responsable, la app debe traer como mínimo:
{minimos}

Son mínimos, no objetivos: si la guía da para más, pon más. Cada contenido debe ser distinto de verdad (otro caso, otro dato, otra dificultad), no una variante cosmética, y salir del temario de la guía. Si te quedas sin turnos, prioriza cumplir los mínimos de todos los patrones antes que pulir la interfaz.
Compruébalo tú mismo antes de terminar: `python3 .fabrica/scripts/fabrica.py minimos --dir app --entrada entrada` debe terminar sin errores. La fábrica vuelve a comprobarlo y no publica la app si no se cumple.

## Antes de terminar
- python3 build.py y node --check all.js sin errores.
- Pruebas con IA simulada (incluida una cita inventada y un recuento erróneo), idiomas sin traducciones pendientes, accesibilidad con axe-core si está disponible. NODE_MODULES={node_modules}.
- app/ debe contener index.html, README.md, LICENSE, CITATION.cff y AUTOPSIA.md.
- Escribe app/INFORME.md: qué hace la app, qué comprueba el código, qué pruebas pasaron y qué quedó sin probar.

## Revisión de cada contenido por el responsable (obligatorio, sin excepciones)
El responsable de la asignatura tiene que revisar uno a uno todos los contenidos que ve el alumnado, y la app debe hacerlo posible y visible:
- Cada contenido revisable (caso, ítem o pregunta con su solución, imagen, texto técnico, feedback o respuesta de referencia, ejercicio) tiene un `id` estable y único (letras minúsculas, números y guiones, p. ej. `caso-03`, `item-t2-14`). Los `id` no cambian nunca en versiones posteriores.
- Expón en el JS global `const REVISABLES = [...]` con `{id, tipo, titulo}` de todos ellos, generado a partir de los datos (no a mano).
- Escribe `app/revision.json` con exactamente esos mismos `id`, todos en «pendiente»:
  `{"formato":"revision/1","codigo":"{codigo}","items":{"<id>":{"estado":"pendiente","tipo":"…","titulo":"…","patron":"<id del patrón>","ra":["RA1"]}},"historial":[]}`
  Cada contenido lleva el patrón de la ficha al que pertenece (`patron`: paciente, tutor, lab, imagen, rubrica o repaso) y los RA que trabaja (`ra`, con los ids de la ficha).
- Al arrancar, la app hace `fetch('./revision.json', {cache:'no-store'})` (la CSP debe permitir `connect-src 'self'`). Si falla (sin red o abierta como fichero), todo cuenta como «pendiente».
- Vista del alumnado según el estado de cada `id`: «revisado» → normal; «pendiente» → visible con la etiqueta «Pendiente de revisión por el responsable» (en los tres idiomas) y nunca cuenta para nada evaluable; «corregir» y «retirado» → no se muestran.
- Panel del profesorado → sección «Revisión»: lista de TODOS los revisables con el contenido completo tal como lo ve el alumnado (y su solución), filtros por estado y tipo, progreso «n de N revisados», y para cada uno los botones Revisado / Corregir (con nota obligatoria que diga qué cambiar) / Retirar / Pendiente. Las decisiones se guardan en el navegador (IndexedDB) en cuanto se toman.
- Botón «Enviar la revisión» (un clic): pide nombre y correo @unphu.edu.do del responsable y hace POST con `Content-Type: text/plain;charset=utf-8` a `const ENVIO_REVISION = '{receptor}'` con
  `{"formato":"revision/1","codigo":"{codigo}","responsable":{"nombre":"…","correo":"…"},"items":[{"id":"…","estado":"revisado|corregir|retirado|pendiente","nota":"…"}]}`.
  Respuesta `{ok:true, registro}` o `{ok:false, error}`; traduce los errores `correo`, `responsable` («solo puede enviar la revisión el responsable que firmó la ficha en RediseñIA»), `sin_ficha`, `limite` y `datos`. Alternativa: descargar ese mismo JSON.
- En app.json → `connect_extra`: `"'self'"` (para leer revision.json), `https://script.google.com` y `https://script.googleusercontent.com`.
- Pruebas: con un revision.json que marca un contenido «retirado» no se ve; uno «pendiente» lleva la etiqueta; el envío llega con el formato de arriba (con la petición interceptada, sin red real).
