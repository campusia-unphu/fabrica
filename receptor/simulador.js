// Ejecuta Code.gs fuera de Google, con la hoja, Drive, caché y propiedades simuladas en memoria.
// Uso: node simulador.js <Code.gs> <puerto>      GET/POST /exec  ·  GET /hoja?n=Fichas  ·  POST /coordina {codigo}
const fs = require('fs'), http = require('http'), vm = require('vm'), crypto = require('crypto');
const [, , codigo, puerto] = process.argv;

const hojas = {}, ficheros = {}, props = {}, cache = {};
const hojaSim = n => ({
  filas: hojas[n],
  getLastRow() { return this.filas.length; },
  appendRow(v) { this.filas.push(v.slice()); },
  getRange(a, b, nf = 1, nc = 1) {
    if (typeof a === 'string') return {setDataValidation() {}};
    const f = this.filas;
    return {
      getValues: () => Array.from({length: nf}, (_, i) => Array.from({length: nc}, (_, j) => (f[a - 1 + i] || [])[b - 1 + j] ?? '')),
      setValues: vs => vs.forEach((v, i) => v.forEach((x, j) => { f[a - 1 + i] = f[a - 1 + i] || []; f[a - 1 + i][b - 1 + j] = x; })),
      setValue: x => { f[a - 1][b - 1] = x; }
    };
  }
});
const ctx = {
  SpreadsheetApp: {
    getActive: () => ({getSheetByName: n => hojas[n] ? hojaSim(n) : null, insertSheet: n => { hojas[n] = []; return hojaSim(n); }}),
    newDataValidation: () => ({requireValueInList() { return this; }, build() { return {}; }})
  },
  DriveApp: {
    createFolder: () => ({getId: () => 'carpeta'}),
    getFolderById: () => ({createFile: (nombre, texto) => { const id = 'f' + Object.keys(ficheros).length; ficheros[id] = texto; return {getId: () => id}; }}),
    getFileById: id => ({getBlob: () => ({getDataAsString: () => ficheros[id]})})
  },
  PropertiesService: {getScriptProperties: () => ({getProperty: k => props[k] ?? null, setProperty: (k, v) => { props[k] = v; }})},
  CacheService: {getScriptCache: () => ({get: k => cache[k] ?? null, put: (k, v) => { cache[k] = v; }})},
  LockService: {getScriptLock: () => ({waitLock() {}, releaseLock() {}})},
  ContentService: {MimeType: {JSON: 'json'}, createTextOutput: s => ({s, setMimeType() { return this; }})},
  Utilities: {getUuid: () => crypto.randomUUID()},
  Logger: {log: m => console.error(m)}, console, JSON, Math, Number, String, Date, Object, Array
};
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(codigo, 'utf8'), ctx);
vm.runInContext('configurar()', ctx);
console.log(JSON.stringify({clave: props.FABRICA_KEY}));

http.createServer((req, res) => {
  const u = new URL(req.url, 'http://x'); let cuerpo = '';
  req.on('data', c => cuerpo += c);
  req.on('end', () => {
    let out;
    if (u.pathname === '/exec') {
      const r = req.method === 'GET' ? ctx.doGet({parameter: Object.fromEntries(u.searchParams)}) : ctx.doPost({postData: {contents: cuerpo}});
      out = r.s;
    } else if (u.pathname === '/hoja') out = JSON.stringify(hojas[u.searchParams.get('n')]);
    else if (u.pathname === '/coordina') {  // la coordinación marca «Revisada» la última ficha de la asignatura
      const c = JSON.parse(cuerpo).codigo, f = hojas.Fichas; for (let i = f.length - 1; i > 0; i--) if (String(f[i][2]) === c) { f[i][9] = 'Revisada'; break; }
      out = '{"ok":true}';
    } else { res.writeHead(404); return res.end(); }
    res.writeHead(200, {'Content-Type': 'application/json'}); res.end(out);
  });
}).listen(Number(puerto), '127.0.0.1');
