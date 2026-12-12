/* Receptor de CampusIA · RediseñIA → hoja de control → fábrica de apps.
 *
 * Puesta en marcha (una vez):
 *  1. Crea una hoja de cálculo de Google en la cuenta de la universidad («CampusIA · Control»).
 *  2. Extensiones → Apps Script. Borra lo que haya y pega este fichero.
 *  3. Ejecuta configurar() y acepta los permisos. Crea las pestañas Fichas, Apps y Revisiones,
 *     una carpeta de Drive para los JSON y la clave de la fábrica (sale en el registro de ejecución).
 *  4. Implementar → Nueva implementación → Aplicación web. Ejecutar como: yo. Acceso: cualquier usuario.
 *     La URL que termina en /exec es el «receptor»: va en universidades/<siglas>.json y en el secreto
 *     REDISENIA_URL de la fábrica; la clave va en el secreto REDISENIA_CLAVE.
 *
 * Quién escribe qué:
 *  - RediseñIA (responsable de la asignatura): fichas. Solo correos del dominio de la universidad.
 *  - Coordinación: en la pestaña Fichas pone «Revisada» en la columna Coordinación para que se construya.
 *  - Apps de asignatura (responsable): revisiones. Solo el mismo correo que firmó la ficha.
 *  - Fábrica (con la clave): lee la cola y las fichas, escribe el estado de cada app y guarda aquí,
 *    sin publicarlo, el análisis de cada guía docente (AUTOPSIA.md).
 */
const DOMINIO = '@unphu.edu.do';
const MAX_ENVIOS_HORA = 10;   // por asignatura y tipo de envío
const MAX_BYTES = 5e6;
const ESTADOS = ['En construcción', 'Para revisar', 'Revisada', 'Publicada con DOI', 'Error', 'Reintentar'];
const COORDINACION = ['Pendiente', 'Revisada', 'Rechazada'];
const CABECERAS = {
  Fichas: ['Registro', 'Fecha', 'Código', 'Asignatura', 'Titulación', 'Responsable', 'Correo', 'ORCID', 'Coautores', 'Coordinación', 'Fichero'],
  Apps: ['Código', 'Estado', 'Repo', 'URL', 'DOI', 'Nota', 'Actualizado'],
  Revisiones: ['Registro', 'Fecha', 'Código', 'Correo', 'Contenidos', 'Aplicada', 'Fichero']
};
const CODIGO = /^[A-Za-z0-9_-]{1,39}$/;

/* ---------- puesta en marcha ---------- */
function configurar() {
  const libro = SpreadsheetApp.getActive();
  Object.keys(CABECERAS).forEach(n => {
    const h = libro.getSheetByName(n) || libro.insertSheet(n);
    if (h.getLastRow() === 0) h.appendRow(CABECERAS[n]);
  });
  const lista = v => SpreadsheetApp.newDataValidation().requireValueInList(v, true).build();
  libro.getSheetByName('Fichas').getRange('J2:J').setDataValidation(lista(COORDINACION));
  libro.getSheetByName('Apps').getRange('B2:B').setDataValidation(lista(ESTADOS));
  const pr = PropertiesService.getScriptProperties();
  if (!pr.getProperty('CARPETA')) pr.setProperty('CARPETA', DriveApp.createFolder('CampusIA · fichas y revisiones').getId());
  if (!pr.getProperty('FABRICA_KEY')) pr.setProperty('FABRICA_KEY', Utilities.getUuid());
  Logger.log('Clave de la fábrica (secreto REDISENIA_CLAVE): ' + pr.getProperty('FABRICA_KEY'));
}

/* ---------- utilidades ---------- */
const json = o => ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
const hoja = n => SpreadsheetApp.getActive().getSheetByName(n);
const clave = () => PropertiesService.getScriptProperties().getProperty('FABRICA_KEY');
const ahora = () => new Date().toISOString();

function filas(n) {  // [{fila, Cabecera: valor, …}] de la pestaña n
  const h = hoja(n), ult = h.getLastRow();
  if (ult < 2) return [];
  const cab = CABECERAS[n];
  return h.getRange(2, 1, ult - 1, cab.length).getValues().map((v, i) => {
    const o = {fila: i + 2}; cab.forEach((c, j) => o[c] = v[j]); return o;
  });
}
function guardaFichero(nombre, texto, tipo) {
  const carpeta = DriveApp.getFolderById(PropertiesService.getScriptProperties().getProperty('CARPETA'));
  return carpeta.createFile(nombre, texto, tipo || 'application/json').getId();
}
const leeFichero = id => JSON.parse(DriveApp.getFileById(id).getBlob().getDataAsString());
function limite(tipo, codigo) {
  const cache = CacheService.getScriptCache(), k = tipo + ':' + codigo, n = Number(cache.get(k) || 0);
  if (n >= MAX_ENVIOS_HORA) return true;
  cache.put(k, String(n + 1), 3600); return false;
}
const correoOk = c => typeof c === 'string' && c.trim().toLowerCase().endsWith(DOMINIO);
function ultimaFicha(codigo, soloRevisada) {
  const f = filas('Fichas').filter(x => String(x['Código']) === String(codigo) && (!soloRevisada || x['Coordinación'] === 'Revisada'));
  return f.length ? f[f.length - 1] : null;
}
function estadoApp(codigo) {
  const a = filas('Apps').find(x => String(x['Código']) === String(codigo));
  return a ? a['Estado'] : null;
}
function conBloqueo(fn) {
  const l = LockService.getScriptLock(); l.waitLock(30000);
  try { return fn(); } finally { l.releaseLock(); }
}

/* ---------- GET: solo la fábrica, con la clave ---------- */
function doGet(e) {
  const p = (e && e.parameter) || {};
  if (!p.clave || p.clave !== clave()) return json({ok: false, error: 'clave'});
  try {
    switch (p.accion) {
      case 'pendientes': {
        const max = Math.max(1, Number(p.max) || 2), vistos = {}, cola = [];
        filas('Fichas').forEach(x => vistos[String(x['Código'])] = x);  // la última de cada asignatura
        Object.keys(vistos).forEach(c => {
          const est = estadoApp(c);
          if (vistos[c]['Coordinación'] === 'Revisada' && (!est || est === 'Reintentar') && cola.length < max) cola.push({codigo: c});
        });
        return json({ok: true, pendientes: cola});
      }
      case 'ficha': {
        const f = ultimaFicha(p.codigo, true);
        return f ? json({ok: true, ficha: leeFichero(f['Fichero'])}) : json({ok: false, error: 'sin_ficha'});
      }
      case 'revisiones': {
        const ult = {};
        filas('Revisiones').filter(x => x['Aplicada'] !== 'Sí').forEach(x => ult[String(x['Código'])] = x.fila);
        return json({ok: true, revisiones: Object.keys(ult).map(c => ({codigo: c, fila: ult[c]}))});
      }
      case 'revision': {
        const r = filas('Revisiones').filter(x => String(x['Código']) === String(p.codigo) && x['Aplicada'] !== 'Sí');
        if (!r.length) return json({ok: false, error: 'sin_revision'});
        const u = r[r.length - 1];
        return json({ok: true, fila: u.fila, revision: leeFichero(u['Fichero'])});
      }
      case 'para_doi': {
        const apps = filas('Apps').filter(a => a['Estado'] === 'Revisada').map(a => {
          const f = ultimaFicha(a['Código'], true); if (!f) return null;
          const d = leeFichero(f['Fichero']), r = d.responsable || {}, as = d.asignatura || {};
          return {codigo: String(a['Código']), repo: a['Repo'], url: a['URL'], asignatura: as.nombre || '', titulacion: as.titulacion || '',
                  responsable: r.nombre || '', orcid: r.orcid || '', coautores: r.coautores || []};
        }).filter(Boolean);
        return json({ok: true, apps: apps});
      }
      default: return json({ok: false, error: 'accion'});
    }
  } catch (err) { return json({ok: false, error: 'servidor', detalle: String(err)}); }
}

/* ---------- POST: fichas (RediseñIA), revisiones (apps) y estados (fábrica) ---------- */
function doPost(e) {
  const txt = (e && e.postData && e.postData.contents) || '';
  if (txt.length > MAX_BYTES) return json({ok: false, error: 'tamano'});
  let d; try { d = JSON.parse(txt); } catch (err) { return json({ok: false, error: 'json'}); }
  try {
    if (d.clave !== undefined) return d.clave === clave() ? json(conBloqueo(() => fabrica(d))) : json({ok: false, error: 'clave'});
    if (d.formato === 'redisenia/1') return json(conBloqueo(() => recibeFicha(d, txt)));
    if (d.formato === 'revision/1') return json(conBloqueo(() => recibeRevision(d, txt)));
    return json({ok: false, error: 'formato'});
  } catch (err) { return json({ok: false, error: 'servidor', detalle: String(err)}); }
}

function recibeFicha(d, txt) {
  const a = d.asignatura || {}, r = d.responsable || {};
  if (!a.codigo || !a.nombre || !r.nombre) return {ok: false, error: 'faltan_datos'};
  if (!CODIGO.test(String(a.codigo))) return {ok: false, error: 'formato'};
  if (!correoOk(r.correo)) return {ok: false, error: 'correo'};
  if (limite('ficha', a.codigo)) return {ok: false, error: 'limite'};
  const h = hoja('Fichas'), registro = Math.max(1, h.getLastRow());
  const id = guardaFichero(`ficha_${a.codigo}_${registro}.json`, txt);
  const coautores = (r.coautores || []).map(c => c.nombre + (c.orcid ? ' (' + c.orcid + ')' : '')).join('; ');
  h.appendRow([registro, ahora(), String(a.codigo), a.nombre, a.titulacion || '', r.nombre, r.correo.trim().toLowerCase(), r.orcid || '', coautores, 'Pendiente', id]);
  return {ok: true, registro: registro};
}

function recibeRevision(d, txt) {
  const r = d.responsable || {};
  if (!d.codigo || !CODIGO.test(String(d.codigo)) || !Array.isArray(d.items)) return {ok: false, error: 'datos'};
  if (!correoOk(r.correo)) return {ok: false, error: 'correo'};
  const f = ultimaFicha(d.codigo, true);
  if (!f) return {ok: false, error: 'sin_ficha'};
  if (String(f['Correo']).toLowerCase() !== r.correo.trim().toLowerCase()) return {ok: false, error: 'responsable'};
  if (limite('revision', d.codigo)) return {ok: false, error: 'limite'};
  const h = hoja('Revisiones'), registro = Math.max(1, h.getLastRow());
  const id = guardaFichero(`revision_${d.codigo}_${registro}.json`, txt);
  h.appendRow([registro, ahora(), String(d.codigo), r.correo.trim().toLowerCase(), d.items.length, 'No', id]);
  return {ok: true, registro: registro};
}

function fabrica(d) {
  if (!CODIGO.test(String(d.codigo || ''))) return {ok: false, error: 'datos'};
  if (d.accion === 'revision_aplicada') {  // la revisión de esa fila y las anteriores de la misma asignatura quedan aplicadas
    const h = hoja('Revisiones');
    filas('Revisiones').forEach(x => { if (String(x['Código']) === String(d.codigo) && x.fila <= Number(d.fila)) h.getRange(x.fila, 6).setValue('Sí'); });
    return {ok: true};
  }
  if (d.accion === 'documento') {  // el análisis de la guía (AUTOPSIA.md) no se publica: queda privado en la carpeta de Drive
    if (d.nombre !== 'AUTOPSIA.md' || typeof d.texto !== 'string' || d.texto.length > MAX_BYTES) return {ok: false, error: 'datos'};
    guardaFichero(`autopsia_${d.codigo}_${ahora().slice(0, 10)}.md`, d.texto, 'text/markdown');
    return {ok: true};
  }
  if (d.accion === 'estado') {
    if (ESTADOS.indexOf(d.estado) < 0) return {ok: false, error: 'datos'};
    const h = hoja('Apps'), a = filas('Apps').find(x => String(x['Código']) === String(d.codigo));
    const v = a ? [String(d.codigo), a['Estado'], a['Repo'], a['URL'], a['DOI'], a['Nota']] : [String(d.codigo), '', '', '', '', ''];
    v[1] = d.estado; ['repo', 'url', 'doi', 'nota'].forEach((k, i) => { if (d[k]) v[i + 2] = d[k]; });
    v.push(ahora());
    if (a) h.getRange(a.fila, 1, 1, v.length).setValues([v]); else h.appendRow(v);
    return {ok: true};
  }
  return {ok: false, error: 'accion'};
}
