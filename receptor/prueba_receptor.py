#!/usr/bin/env python3
"""Prueba de punta a punta: RediseñIA (ficha real con coautores) → receptor (Code.gs simulado) → fábrica.
Uso: python3 prueba_receptor.py salida/unphu        (necesita node y playwright)"""
import json, os, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

S = Path(sys.argv[1]).resolve(); FAB = S / 'fabrica'; PUERTO = 8765; URL = f'http://127.0.0.1:{PUERTO}'
fallos = 0
def ok(nombre, cond, extra=''):
    global fallos
    print(('✓ ' if cond else '✕ ') + nombre + ('' if cond else f'  {extra}')); fallos += 0 if cond else 1
def pide(ruta, datos=None):
    r = urllib.request.urlopen(urllib.request.Request(URL + ruta, data=None if datos is None else json.dumps(datos).encode() if not isinstance(datos, str) else datos.encode()), timeout=30)
    return json.loads(r.read())

sim = subprocess.Popen(['node', str(Path(__file__).parent / 'simulador.js'), str(FAB / 'receptor' / 'Code.gs'), str(PUERTO)], stdout=subprocess.PIPE, text=True)
CLAVE = json.loads(sim.stdout.readline())['clave']; time.sleep(.3)
ENV = {**os.environ, 'REDISENIA_URL': URL + '/exec', 'REDISENIA_CLAVE': CLAVE}
fab = lambda *a: subprocess.run([sys.executable, str(FAB / 'scripts' / 'fabrica.py'), *a], capture_output=True, text=True, env=ENV)
try:
    # 1. una ficha real de RediseñIA UNPHU (el ejemplo, con dos coautores)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(); pg.goto('file://' + str(S / 'redisenia' / 'index.html')); pg.wait_for_timeout(600)
        pg.get_by_text('Ver un ejemplo').first.click(); pg.wait_for_timeout(1000)
        pg.evaluate("BLOQUES.forEach(k => S.ficha[k].forEach(it => { if (!it.dec) it.dec = 'acepto'; })); "
                    "S.autor = {nombre: 'Ana Prueba Ficticia', correo: 'Ana@unphu.edu.do', orcid: '0000-0002-1825-0097', conf: true, coautores: 'Luis Coautor Ficticio\\nMarta Otra Profesora; 0000-0002-1825-0097'}")
        ok('sin «lo que no debe hacer nunca» no se puede enviar', 'no debe hacer nunca' in str(pg.evaluate('listo()')))
        pg.evaluate("S.autor.nunca = 'No dar nunca la solución hasta que el estudiante proponga la suya.'")
        ok('RediseñIA da la ficha por lista', pg.evaluate('listo()') is True)
        ficha = pg.evaluate('fichaJson()'); b.close()
    d = json.loads(ficha); cod = str(d['asignatura']['codigo'])

    # 2. RediseñIA → receptor
    mala = dict(d, responsable=dict(d['responsable'], correo='ana@gmail.com'))
    ok('rechaza un correo de fuera de la universidad', pide('/exec', mala) == {'ok': False, 'error': 'correo'})
    ok('rechaza lo que no es JSON', pide('/exec', 'hola') == {'ok': False, 'error': 'json'})
    r = pide('/exec', ficha); ok('recibe la ficha y da n.º de registro', r.get('ok') and r.get('registro') == 1, r)
    fila = pide('/hoja?n=Fichas')[1]
    ok('la hoja Fichas guarda responsable, correo en minúsculas, coautores y «Pendiente»',
       fila[5] == 'Ana Prueba Ficticia' and fila[6] == 'ana@unphu.edu.do' and 'Luis Coautor Ficticio' in fila[8] and fila[9] == 'Pendiente', fila)

    # 3. la fábrica solo construye lo que la coordinación ha marcado «Revisada»
    ok('sin la clave no hay datos', pide('/exec?accion=pendientes') == {'ok': False, 'error': 'clave'})
    ok('cola vacía mientras la coordinación no la revisa', json.loads(fab('cola').stdout or 'null') == [])
    pide('/coordina', {'codigo': cod})
    ok('la cola trae la asignatura revisada', json.loads(fab('cola').stdout or 'null') == [cod])
    with tempfile.TemporaryDirectory() as t:
        r = fab('prepara', '--codigo', cod, '--dir', t); ok('prepara el material desde el receptor', r.returncode == 0, r.stderr[-400:])
        pr = (Path(t) / 'PROMPT.md').read_text() if r.returncode == 0 else ''
        ok('autores: responsable y los dos coautores, en orden, y nadie más',
           'Ana Prueba Ficticia (Universidad Nacional Pedro Henríquez Ureña, ORCID 0000-0002-1825-0097); Luis Coautor Ficticio (Universidad Nacional Pedro Henríquez Ureña, ORCID sin ORCID); Marta Otra Profesora (Universidad Nacional Pedro Henríquez Ureña, ORCID 0000-0002-1825-0097)' in pr
           and 'Fernando' not in pr and '5519-4573' not in pr)
        ok('la restricción llega a la especificación y a la ficha', r.returncode == 0 and 'No dar nunca la solución hasta que el estudiante proponga la suya.' in (Path(t) / 'entrada' / 'especificacion.md').read_text() and json.loads((Path(t) / 'entrada' / 'ficha.json').read_text()).get('restriccion', '').startswith('No dar nunca'))
        ok('el prompt de la fábrica la exige', 'no debe hacer nunca' in pr)
        ok('el correo no entra en el material', 'unphu.edu.do' not in (Path(t) / 'entrada' / 'ficha.json').read_text() if r.returncode == 0 else False)
    ok('la hoja Apps pasa a «En construcción»', pide('/hoja?n=Apps')[1][:2] == [cod, 'En construcción'])
    ok('ya no vuelve a la cola', json.loads(fab('cola').stdout or 'null') == [])

    # 4. revisión del responsable desde la app
    rev = {'formato': 'revision/1', 'codigo': cod, 'responsable': {'nombre': 'Otro', 'correo': 'otro@unphu.edu.do'}, 'items': [{'id': 'a1', 'estado': 'revisado'}]}
    ok('solo el responsable que firmó la ficha puede enviar la revisión', pide('/exec', rev) == {'ok': False, 'error': 'responsable'})
    ok('revisión de una asignatura sin ficha', pide('/exec', dict(rev, codigo='9999')) == {'ok': False, 'error': 'sin_ficha'})
    rev['responsable'] = {'nombre': 'Ana', 'correo': 'ana@unphu.edu.do'}
    ok('recibe la revisión del responsable', pide('/exec', rev).get('ok'))
    ok('la fábrica ve la revisión pendiente', json.loads(fab('revisiones').stdout or 'null') == [cod])
    q = pide(f'/exec?clave={CLAVE}&accion=revision&codigo={cod}'); ok('y la lee entera', q.get('ok') and q['revision']['items'][0]['id'] == 'a1')
    r = urllib.request.urlopen(urllib.request.Request(URL + '/exec', data=json.dumps({'accion': 'revision_aplicada', 'clave': CLAVE, 'codigo': cod, 'fila': q['fila']}).encode()))
    ok('aplicada, deja de estar pendiente', json.loads(fab('revisiones').stdout or 'null') == [])

    # 5. el análisis de la guía queda privado en el receptor
    doc = {'accion': 'documento', 'codigo': cod, 'nombre': 'AUTOPSIA.md', 'texto': '# Autopsia'}
    ok('sin la clave no se guarda la autopsia', pide('/exec', doc).get('ok') is False and pide('/exec', dict(doc, clave='mala')) == {'ok': False, 'error': 'clave'})
    ok('con la clave, la autopsia se guarda en Drive', pide('/exec', dict(doc, clave=CLAVE)) == {'ok': True})
    ok('solo admite la autopsia', pide('/exec', dict(doc, clave=CLAVE, nombre='otra.md')) == {'ok': False, 'error': 'datos'})

    # 6. DOI: el receptor da los coautores a la fábrica
    r = fab('estado', '--codigo', cod, '--estado', 'Revisada', '--url', f'https://campusia-unphu.github.io/{cod}/'); ok('la fábrica anota «Revisada» y la URL', r.returncode == 0, r.stderr[-300:])
    ok('un estado inventado no pasa', fab('estado', '--codigo', cod, '--estado', 'Lista').returncode != 0)
    a = pide(f'/exec?clave={CLAVE}&accion=para_doi')['apps']
    ok('para el DOI llegan responsable, ORCID y coautores', len(a) == 1 and a[0]['responsable'] == 'Ana Prueba Ficticia' and [c['nombre'] for c in a[0]['coautores']] == ['Luis Coautor Ficticio', 'Marta Otra Profesora'], a)
finally:
    sim.terminate()
print(f'FALLOS: {fallos}'); sys.exit(1 if fallos else 0)
