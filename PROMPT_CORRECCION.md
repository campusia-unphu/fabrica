Trabajas sin nadie al otro lado: no hagas preguntas, decide con las reglas de abajo y sigue hasta terminar.

En app/ está la app publicada de la asignatura {codigo} (un solo index.html, ya montado). Su responsable la ha revisado en el panel del profesorado y ha pedido corregir los contenidos que lista CORRECCIONES.md, cada uno con su id y una nota que dice qué cambiar. La skill forja-app-builder (.claude/skills/forja-app-builder) explica cómo están hechas estas apps.

## Qué hacer
- Corrige en app/index.html exactamente esos contenidos, siguiendo la nota del responsable. Si el contenido existe en los tres idiomas (es, en, pt), corrígelo en los tres.
- No cambies ningún id, ni ningún otro contenido, ni la estructura de la app.
- No toques app/revision.json, la línea `const EN_REVISION = …;`, los autores, LICENSE, CITATION.cff ni README.md.
- Si una nota no se puede aplicar (contradice la guía, es ambigua o pide algo que la app no puede hacer), no inventes: deja ese contenido como estaba y explícalo.
- No hagas commits ni toques git: eso lo hace la fábrica.

## Antes de terminar
- Comprueba con Playwright que app/index.html carga sin errores de consola y que cada contenido corregido se ve con el texto nuevo. NODE_MODULES={node_modules}.
- Escribe app/docs/RESULTADO-CORRECCIONES.md: para cada id, qué cambiaste (antes → después, resumido) o por qué no lo cambiaste.
