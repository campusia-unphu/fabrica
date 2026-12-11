/* ══ Lógica de la app. Este esqueleto funciona tal cual (analiza un texto y verifica las citas) y es el punto de partida:
      1) cambia STEPS / NAV / RENDER / GLOS y las pantallas de body.html por las de tu app;
      2) sustituye PROMPT y procesa() por tu lógica, conservando el patrón «la IA propone, el código comprueba»;
      3) el ejemplo (EJ) debe funcionar SIN clave de IA y existir en CADA idioma (las citas del ejemplo deben aparecer literalmente en su texto);
      4) IDIOMAS: escribe en español y traduce con t('frase') en el JS y data-i18n="clave" en el HTML; los diccionarios en/pt van en src/i18n.js.
         Guarda datos en el estado y traduce al pintar; pide a la IA su idioma con INSTR_IDIOMA() y deja las citas literales en su idioma original. ══ */
const STEPS = ['Inicio', 'Material', 'Resultado'];
const NAV = [['Empezar', 'Prueba con el ejemplo: no necesita clave.'], ['Siguiente: resultado', 'Pega tu texto y pulsa «Analizar».'], ['Volver al inicio', 'Descarga el resultado en Word o CSV.']];
const RENDER = {0: pintaInicio, 1: pintaEntrada, 2: pintaResultado};
const GLOS = [
  ['¿Qué hace?', 'Lee tu texto y propone sus puntos clave. Cada punto lleva una cita literal de tu texto.'],
  ['Citas verificadas', 'El código comprueba que cada cita aparece de verdad en tu texto. Las que no aparecen se marcan con ⚠: revísalas.'],
  ['Privacidad', 'Tu texto se guarda solo en este navegador. Al analizar, sale hacia tu proveedor de IA con los datos personales enmascarados, y antes del primer envío ves lo que sale.'],
  ['Tu clave de IA', 'Funciona con OpenAI, Google Gemini o Anthropic Claude. La clave se guarda solo en este navegador.']
];
let S = {texto: '', res: null, esEjemplo: false};
let ENVIO_OK = false;   // el aviso previo se pide una vez por sesión: solo en memoria, no se guarda
/* El ejemplo existe en cada idioma; la «respuesta de la IA» está precalculada y pasa por las mismas funciones que una real. */
const EJ = {
  es: {texto: 'La supercompensación es la base de la planificación del entrenamiento. Tras la carga, el rendimiento baja de forma temporal. Si el descanso es suficiente, el organismo no solo se recupera, sino que supera el nivel inicial durante un tiempo limitado. Esa ventana es el momento ideal para aplicar la siguiente carga; si llega tarde, la mejora se pierde.',
    res: {resumen: 'El texto explica el modelo de supercompensación y por qué importa el momento de la siguiente carga.', puntos: [
      {texto: 'Tras la carga, el rendimiento baja temporalmente', cita: 'Tras la carga, el rendimiento baja de forma temporal'},
      {texto: 'Con descanso suficiente se supera el nivel inicial', cita: 'el organismo no solo se recupera, sino que supera el nivel inicial'},
      {texto: 'La mejora se pierde si la carga llega tarde', cita: 'si llega tarde, la mejora se pierde'}]}},
  en: {texto: 'Supercompensation is the basis of training planning. After the load, performance drops temporarily. If rest is sufficient, the body not only recovers but exceeds its initial level for a limited time. That window is the ideal moment to apply the next load; if it comes late, the improvement is lost.',
    res: {resumen: 'The text explains the supercompensation model and why the timing of the next load matters.', puntos: [
      {texto: 'After the load, performance drops temporarily', cita: 'After the load, performance drops temporarily'},
      {texto: 'With enough rest the initial level is exceeded', cita: 'the body not only recovers but exceeds its initial level'},
      {texto: 'The improvement is lost if the load comes late', cita: 'if it comes late, the improvement is lost'}]}},
  pt: {texto: 'A supercompensação é a base do planeamento do treino. Após a carga, o rendimento diminui temporariamente. Se o descanso for suficiente, o organismo não só recupera, como ultrapassa o nível inicial durante um tempo limitado. Essa janela é o momento ideal para aplicar a carga seguinte; se chegar tarde, a melhoria perde-se.',
    res: {resumen: 'O texto explica o modelo de supercompensação e porque importa o momento da carga seguinte.', puntos: [
      {texto: 'Após a carga, o rendimento diminui temporariamente', cita: 'Após a carga, o rendimento diminui temporariamente'},
      {texto: 'Com descanso suficiente ultrapassa-se o nível inicial', cita: 'o organismo não só recupera, como ultrapassa o nível inicial'},
      {texto: 'A melhoria perde-se se a carga chegar tarde', cita: 'se chegar tarde, a melhoria perde-se'}]}}
};
const ejemplo = () => EJ[LANG] || EJ.es;
function aplicaEjemplo() { const e = ejemplo(); S.texto = e.texto; S.res = procesa(e.res, e.texto); S.esEjemplo = true; }
/* si estás viendo el ejemplo y cambias de idioma, se carga el ejemplo en el nuevo idioma (el trabajo propio no se toca) */
window.addEventListener('langchange', () => { if (S.esEjemplo) { aplicaEjemplo(); guarda(); } });

/* ── pantalla 0 ── */
function pintaInicio() { $('inicioProj').innerHTML = S.res ? `${esc(t('Tienes un análisis guardado en este navegador.'))} <button class="btn btn-ghost btn-sm" id="btnCont" type="button">${esc(t('Verlo'))}</button>` : ''; }
$('btnStart').onclick = () => go(1);
$('btnEjemplo').onclick = () => { aplicaEjemplo(); guarda(); go(2); toast(t('Ejemplo de demostración, sin usar la IA')); };
document.addEventListener('click', e => { if (e.target.id === 'btnCont') go(2); });

/* ── pantalla 1: entrada ── */
function pintaEntrada() { $('entrada').value = S.texto; $('estado').textContent = ''; }
$('entrada').addEventListener('input', e => { S.texto = e.target.value; S.esEjemplo = false; guarda(); });

/* aviso previo al envío: se enseña lo que sale (ya enmascarado) y se pide confirmación una vez por sesión */
let envioRes = null;
function pideEnvio(textoEnviado, masks) {
  if (ENVIO_OK) return Promise.resolve(true);
  $('envioInfo').innerHTML = `<p class="sub" style="margin-top:0">${esc(t('Se enviarán unos {0} caracteres a {1}. Se han enmascarado {2} dato(s) personales.', nf(textoEnviado.length), PROV[getProv()].n, masks))}</p><p class="help">${esc(t('Muestra del envío:'))}</p>`;
  $('envioTxt').textContent = textoEnviado.slice(0, 3000) + (textoEnviado.length > 3000 ? '\n…' : '');
  $('envioOk').checked = false; $('envioSi').disabled = true; $('mEnvio').classList.add('on');
  return new Promise(r => { envioRes = r; });
}
function cierraEnvio(v) { $('mEnvio').classList.remove('on'); if (envioRes) { const r = envioRes; envioRes = null; if (v) ENVIO_OK = true; r(v); } }
_cierres.mEnvio = () => cierraEnvio(false);
$('envioOk').onchange = () => { $('envioSi').disabled = !$('envioOk').checked; };
$('envioSi').onclick = () => cierraEnvio(true); $('envioNo').onclick = () => cierraEnvio(false);

/* ── el patrón central: la IA propone, el código comprueba ── */
const PROMPT = txt => `Lee el texto y extrae de 3 a 6 puntos clave. Devuelve SOLO este JSON:
{"resumen":"dos frases","puntos":[{"texto":"punto clave en pocas palabras","cita":"fragmento LITERAL del texto (de 8 a 25 palabras), copiado sin cambiar nada"}]}
Usa solo lo que dice el texto; no añadas hechos, cifras ni nombres que no estén en él.
${INSTR_IDIOMA()}

TEXTO:
${txt}`;
/* guarda datos (no frases traducidas): los avisos se redactan al pintar, en el idioma del momento */
function procesa(raw, material) {
  const puntos = (raw.puntos || []).map(p => ({texto: String(p.texto || '').trim(), cita: String(p.cita || '').trim(), ok: esFiel(material, p.cita || '')})).filter(p => p.texto);
  return {resumen: String(raw.resumen || ''), puntos, nuevos: numerosNuevos(JSON.stringify(raw), material)};
}
let busy = false;
$('btnAnaliza').onclick = async () => {
  if (busy) return;
  if (wc(S.texto) < 40) return toast(t('Escribe al menos unas 40 palabras'));
  if (!pideClave()) return;
  const {t: tx, n} = scrub(S.texto);   // «t» de scrub es el texto enmascarado; no es la función de traducción
  if (!(await pideEnvio(tx, n))) return;
  busy = true; $('btnAnaliza').disabled = true; $('estado').innerHTML = '<span class="spin"></span> ' + esc(t('Analizando…'));
  try {
    const raw = await llmJSON([{role: 'system', content: 'Eres un asistente riguroso. Respondes SOLO con JSON válido.'}, {role: 'user', content: PROMPT(tx)}], {max: 2500});
    S.res = procesa(raw, S.texto); S.esEjemplo = false; await guardaYa(); go(2);
  } catch (e) { $('estado').textContent = e.message; toast(e.message, 8000); }
  finally { busy = false; $('btnAnaliza').disabled = false; }
};

/* ── pantalla 2: resultado ── */
function pintaResultado() {
  const r = S.res; if (!r) { $('resultado').innerHTML = `<p class="empty">${esc(t('Aún no hay resultado. Analiza un texto en el paso anterior.'))}</p>`; return; }
  const v = r.puntos.filter(p => p.ok).length;
  $('resultado').innerHTML = `<h3>${esc(t('Resumen'))}</h3><p>${esc(r.resumen)}</p><h3>${esc(t('Puntos clave'))} <span class="fa-chip ${v === r.puntos.length ? 'ok' : 'aviso'}">${esc(t('{0} de {1} con cita verificada', v, r.puntos.length))}</span></h3>
    <ul class="fa-ul">${r.puntos.map(p => `<li>${p.ok ? '✓' : '⚠'} <b>${esc(p.texto)}</b><br><small class="muted">${p.ok ? '«' + esc(p.cita) + '»' : esc(t('La IA no aportó una cita que aparezca en tu texto.'))}</small></li>`).join('')}</ul>
    ${(r.nuevos || []).length ? `<div class="aviso">${esc(t('Cifras que no están en tu texto: {0}.', r.nuevos.join(', ')))}</div>` : ''}`;
}
const resultadoMd = () => `## ${t('Resumen')}\n${S.res.resumen}\n\n## ${t('Puntos clave')}\n${S.res.puntos.map(p => `- ${p.ok ? '' : t('[sin cita verificada] ')}${p.texto}${p.ok ? ` — «${p.cita}»` : ''}`).join('\n')}`;
$('btnWord').onclick = async () => { if (!S.res) return toast(t('Aún no hay resultado')); try { dl('resultado.docx', await wordDeMarkdown(resultadoMd(), {titulo: APP_NAME, subtitulo: new Date().toLocaleDateString(locale()), pie: t('Generado con {0}. La IA propone; la verificación de las citas la hace el código.', APP_NAME)})); } catch (e) { toast(e.message, 7000); } };
$('btnCsv').onclick = () => { if (!S.res) return toast(t('Aún no hay resultado')); dl('resultado.csv', csvDe([t('punto'), t('cita'), t('cita_verificada')], S.res.puntos.map(p => [p.texto, p.cita, p.ok ? t('sí') : t('no')])), 'text/csv;charset=utf-8'); };

/* ── arranque ── */
(async () => { const p = await cargaEstado(); if (p) S = {...S, ...p}; iniciaUI(); if (S.esEjemplo) { aplicaEjemplo(); } go(0); })();
