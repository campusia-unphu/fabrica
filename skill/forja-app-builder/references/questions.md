# Banco de preguntas por tipo de app

Contenido: reglas · defaults que se anuncian · preguntas por tipo · preguntas de autoría.

## Reglas
- Máximo **3** preguntas (con `ask_user_input_v0`, 2-4 opciones cortas y mutuamente excluyentes). Una por decisión que cambie la arquitectura. Si la respuesta es obvia por el material adjunto, no preguntes.
- Antes del bloque, escribe qué has entendido de la idea y los **defaults** que adoptas (nombre propuesto y comprobado, Forja, un HTML, clave propia, interfaz en español —por defecto—, inglés y portugués, ejemplo sin clave, privacidad enmascarada). Así el usuario solo corrige lo que no le encaja.
- **Idiomas:** no se pregunta si quieren tres idiomas (es el valor por defecto). Solo se pregunta si el uso es claramente de un único país o idioma (¿reducir a uno o dos?), si el público de portugués es de Brasil (se ajusta la variante) o si hace falta otro idioma (no incluido: hay que ampliar el módulo).
- Pregunta aparte, en texto, lo que no son botones: ORCID, afiliación, nombre completo, conformidad con la licencia.

## Preguntas según el tipo de app
**Tutor / acompañamiento (TFG, TFM, prácticas)**: ¿cómo se adapta a cada titulación (perfiles por ámbito / perfiles + guía docente subida / genérico)? · ¿qué proveedores de IA (solo OpenAI / también Gemini y Claude / servidor institucional)? · ¿incluye vista para el tutor o solo informe exportable?
**Evaluación / feedback de entregas**: ¿propone nota o solo feedback (solo feedback / propuesta de nota que confirma el profesor / a elegir por actividad)? · ¿qué entregas lee (texto / + imágenes / + audio y vídeo transcritos)? · ¿lo usa también el alumnado (modo borrador con la misma actividad)? · ¿por lotes?
**Generación de materiales (explicaciones, vídeos, exámenes)**: ¿idioma/normativa (si el estándar es de un solo idioma, cómo se adapta)? · ¿qué formatos de salida (página, vídeo, ZIP, Word)? · ¿cómo se entrega (un solo HTML / ZIP / ambas)?
**Herramienta científica (imagen, datos, texto)**: ¿algoritmo determinista o IA? (preferir determinista + IA solo como asistente) · ¿una entrada o lotes? · ¿qué se exporta para reproducir el análisis? · ¿qué ocurre con datos sensibles?
**Rúbricas / evaluación por criterios**: ¿rúbrica incorporada o cargable desde Word (con validación)? · ¿el profesor confirma cada nivel o se acepta la propuesta? · ¿modo ciego / doble corrección?
**Apps de lectura de documentos**: ¿formatos admitidos? · ¿OCR (no incluido: dilo) o páginas como imágenes?

## Defaults por tipo (cuando el usuario no los fija)
- Evaluación: nunca nota automática sin confirmación; citas verificadas; seudónimos ante la IA; informe por persona + resumen del grupo.
- Tutoría: el tutor no escribe el trabajo; el estudiante decide; registro de procedencia; informe para el tutor humano; las fuentes que cite la IA se señalan y los DOI se comprueban (Crossref).
- Generación: contenido fiel al material del usuario (citas verificadas por cada idea clave), editable antes de exportar, con informe de calidad y límites.
- Ciencia/datos: determinista, reproducible, JSON con parámetros exactos, correcciones manuales registradas.

## Autoría (siempre, en texto)
Nombre completo · afiliación · ORCID de cada autor · quién aportó la idea y qué era · orden de autores · ¿está de acuerdo cada coautor con MIT? · ¿hay obra previa de otra persona cuyo código se reutiliza (y bajo qué licencia)?
