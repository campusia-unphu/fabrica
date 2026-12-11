# Publicación: GitHub, Pages, Zenodo y catálogo

Contenido: antes de publicar · publicar una app nueva · nuevas versiones · editar solo metadatos · ficha del catálogo · verificaciones · tokens · problemas conocidos.

## Antes de publicar (checklist)
- [ ] Autores: nombres completos, afiliaciones y ORCID validados; orden acordado; **conformidad con MIT de cada coautor**.
- [ ] README con funciones reales, privacidad y **límites** (nada de texto de plantilla); "Cómo citar" con los autores.
- [ ] `index.html` y README sin claves ni tokens (el script lo comprueba).
- [ ] Pruebas pasadas y revisión visual hecha.
- [ ] Nombre de repo libre: `GET /repos/<owner>/<slug>` debe dar 404, y el título no choca con una ficha del catálogo (`ia/index.html`). Hay apps parecidas con nombres cercanos (p. ej. AdaptIA vs AdaptaAI): confirma con el usuario a cuál se refiere.
- [ ] `app.json → catalog` completo (ver abajo).

## Publicar una app nueva
```bash
python3 scripts/publish_app.py --project ./miapp --env-file tokens.sh --dry-run
python3 scripts/publish_app.py --project ./miapp --env-file tokens.sh
```
Hace, en orden: valida autores → crea el repo público → sube `index.html`, `README.md`, `LICENSE` (MIT con todos los autores) → activa Pages → ejecuta el script del plugin `zenodo-app-publisher` **parcheado con la lista completa de autores** (acuña el DOI de concepto, sube `CITATION.cff` e inserta la ficha en `ia/index.html`) → pone el DOI y la insignia en el README → valida `CITATION.cff` → verifica y muestra un informe JSON.
El plugin original solo admite un autor: por eso se parchea una copia temporal en cada ejecución. Si el plugin cambia y el parche no encuentra sus anclas, el script **aborta con un mensaje** (no publica a medias antes de acuñar).
Valores por defecto: propietario `fborrasumh` (`--owner`), licencia MIT, categoría del catálogo en `catalog.cat`.

## Nuevas versiones (añadir autor/ORCID, cambios en la app)
```bash
python3 scripts/zenodo_new_version.py --project ./miapp --version 1.0.1 --nota "Se incorpora el ORCID de …" \
   --index ./miapp/index.html --readme ./miapp/README.md --env-file tokens.sh [--dry-run]
```
Sube los ficheros, regenera `CITATION.cff` (misma `doi` de concepto) y crea la versión nueva en Zenodo con el ZIP **actualizado del repo**, con los autores de `app.json`, descripción ampliada con la novedad y fecha de hoy. Si algo falla, borra el borrador. El DOI de concepto siempre resuelve a la última versión; el catálogo apunta al de concepto, así que no se toca.
**Cuidado con cambios hechos a mano en el repo** (el usuario a veces sube una versión nueva por la web): antes de sobreescribir `index.html`, baja la versión del repo (`GET /contents/index.html`) y comprueba que coincide con la tuya; si difiere, parte de la del repo y aplica tus cambios encima.

## Editar solo metadatos de un registro publicado
`POST /deposit/depositions/{id}/actions/edit` → `PUT` con `metadata` completa (incluye `creators`) → `POST …/actions/publish`. No cambia el ZIP archivado ni crea DOI. Es válido para corregir una afiliación; si la discrepancia con el repo importa, mejor versión nueva.

## Ficha del catálogo (`catalog` en `app.json`)
`cat`: `doc` (docencia), `inv` (investigación), `eva` (evaluación) u otra existente en el catálogo · `icon`: clase Tabler (`ti-compass`, `ti-microscope`, `ti-message-dots`…) · `sub_es/sub_en` (una línea) · `desc_es/desc_en` (3-5 frases: qué hace, qué verifica el código, privacidad, crédito de la idea) · `tit_es/tit_en` (titulación o ámbito) · `comp_es/comp_en` (competencias, separadas por «·»). Texto veraz: no prometas lo que no se ha probado. La ficha lleva español e inglés; la app publicada ya viene en español, inglés y portugués (dilo en la descripción si el catálogo lo permite).

## Verificaciones tras publicar (las hace el script; revísalas)
Zenodo: título, `software`, MIT, **autores con ORCID y afiliación**, ZIP con `index.html`, `README`, `LICENSE`; DOI de concepto y de versión; **sin borradores huérfanos**. Catálogo: ficha con el DOI de concepto. Pages: `built` (si `errored`, relanzar `POST /pages/builds`). `cffconvert --validate` sobre `CITATION.cff` (instálalo con `pip install cffconvert`; si no está, el script lo indica).
Informa al usuario con una tabla: app (URL), repo, DOI de concepto, DOI de versión; autoría; licencia; catálogo; y lo que **no** se probó.

## Tokens
Variables `GITHUB_TOKEN` y `ZENODO_TOKEN`, o `--env-file` con `export GITHUB_TOKEN=… ZENODO_TOKEN=…`. Nunca los imprimas, los pongas en ficheros del proyecto ni en mensajes. Si el usuario los pegó en la conversación, úsalos solo en el entorno del proceso y **recuérdale revocarlos al terminar** (cada vez que publiques). Si no hay tokens, dilo y entrega el proyecto con las instrucciones.

## Problemas conocidos
- Pages `errored` justo tras el primer push: relanzar el build.
- Un README subido por la web puede sustituir al tuyo (perdiendo insignia/DOI): al versionar, parte del README del repo.
- `cffconvert` exige `date-released` entre comillas y `orcid` como URL completa.
- Nombres con "ñ" y tildes en `description` de Zenodo: válidos (UTF-8); evita HTML complejo.
- Si la descripción del catálogo o de Zenodo quedó desfasada tras reescribir la app, avísalo al usuario y ofrece actualizarla.
