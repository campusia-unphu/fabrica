# Autores con ORCID

Contenido: qué pedir · validación · orden · crédito de la idea · nombres · licencia · dónde aparecen · autores que se suman después.

## Qué pedir a cada autor
Nombre completo (tal como quiere firmar), **afiliación**, **ORCID** y, si la idea es suya, qué aportó. Si no lo dan, no lo supongas: en las sesiones reales se supuso una afiliación y hubo que corregirla. Si el usuario dice "es de la UMH como yo", eso **sí** es una afiliación dada.
Si el usuario te da solo "Augusto" o "Manolo", pregunta o deduce del material el nombre completo (en un caso el nombre real era "Manuel"; el usuario lo corrigió). Mantén **exactamente** la grafía que digan.

## Validación
`python3 scripts/validate_orcid.py <orcid>…` comprueba formato `0000-0000-0000-000X` y el dígito de control ISO 7064 mod 11-2. Los ORCID recientes pueden empezar por `0009-` (válidos). Un ORCID bien formado puede no existir: si hay duda, que el autor lo confirme.
Si alguien aún no tiene ORCID: se publica sin él (`"orcid": null`) y se añade después con una **nueva versión** (`zenodo_new_version.py`). Se le puede sugerir crearlo en orcid.org (es gratis).

## Orden de autores
Lo decide el usuario. Reglas por defecto cuando no dice nada: si la idea original es de otra persona y el usuario la desarrolla, pregunta o sigue el orden en que el usuario los nombró ("autores los dos: Augusto y Fernando" → Augusto primero). El orden debe ser **el mismo** en portada, README, `CITATION.cff` y Zenodo (`publish_app.py` lo respeta).

## Crédito de la idea original
`idea_credit` en `app.json`: una frase en portada (p. ej. "A partir del ejercicio «…» de …, del Máster …"). Repítelo en README ("Origen de la idea"). Describe fielmente qué era la idea (cuaderno, rúbrica, protocolo) y qué se generaliza. No exageres ni minimices.

## Nombres y apellidos
`forja_authors.split_name` aplica la regla española (con 3+ palabras, los dos últimos son apellidos). Falla con nombres compuestos ("José Alberto García Avilés" → nombre "José Alberto", apellidos "García Avilés": correcto) pero no con "María del Carmen Lillo Navarro" ("María del", "Carmen Lillo"… ✗) ni con apellidos con partícula. Para esos casos fija `given` y `family` en `app.json`. Zenodo recibe `Apellidos, Nombre`.

## Licencia
MIT por defecto en el catálogo. **Antes de publicar, el usuario confirma que cada coautor acepta la licencia** (ocurre que "ya hablé con ella"); no lo des por hecho. El copyright de `LICENSE` lista a todos los autores (`mit_license()`). Si el código parte de una obra ajena (p. ej. una app previa de otro autor), pregunta por su autoría y licencia antes de relicenciar y atribúyelo en el pie y el README.

## Dónde aparecen (que coincidan en todos)
1. Portada: tarjetas con afiliación y ORCID enlazado; pie de página.
2. `<meta name="author">`.
3. JSON/Word exportados por la app (campo `authors`), si procede.
4. README: sección Autoría (+ línea ORCID) y "Cómo citar".
5. `CITATION.cff`: bloque `authors` con `orcid: "https://orcid.org/…"`.
6. Zenodo: `creators` con `name`, `affiliation`, `orcid`.
7. `LICENSE`: línea de copyright.
8. Ficha del catálogo (descripción, con el crédito de la idea si procede).

## Añadir un autor o un ORCID después
Actualiza `app.json` (autores), `index.html` (si la portada lo muestra) y ejecuta `zenodo_new_version.py --version X.Y.Z --nota "…"`: sube los ficheros, regenera `CITATION.cff` (con el DOI de concepto), crea la versión en Zenodo con el ZIP actualizado y comprueba que no quedan borradores. Una versión nueva evita que el ZIP archivado difiera del repo. Si solo hay que corregir un metadato (p. ej. afiliación) y el usuario prefiere no crear versión, se puede editar el registro publicado (`actions/edit` → PUT metadatos → `actions/publish`), sabiendo que el ZIP archivado no cambia.
