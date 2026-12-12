#!/usr/bin/env python3
"""Prueba de punta a punta de la fábrica con servicios simulados (receptor, GitHub, Zenodo) y
un «Claude» simulado que monta la app con new_app.py.   python3 tests/test_fabrica.py"""
import json, os, pathlib, re, subprocess, sys, tempfile, threading, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

RAIZ = pathlib.Path(__file__).resolve().parent.parent
TMP = pathlib.Path(tempfile.mkdtemp()); GITBASE = TMP / 'git'; GITBASE.mkdir()
CLAVE = 'K-prueba'
GUIA = 'Guía docente de Fisioterapia en el Sistema Nervioso. ' * 40
FICHAS = {'0000': {'formato': 'redisenia/1', 'asignatura': {'codigo': '0000', 'nombre': 'Fisioterapia en el Sistema Nervioso', 'titulacion': 'Grado en Fisioterapia'},
                   'responsable': {'nombre': 'Ana Prueba Ficticia', 'correo': 'ana@umh.es', 'orcid': '0000-0002-1825-0097', 'conf': True, 'coautores': [{'nombre': 'Luis Coautor Ficticio', 'orcid': ''}]},
                   'ficha': {'patrones': [{'id': 'lab', 'dec': 'acepto', 'ra': ['RA1']}, {'id': 'repaso', 'dec': 'descarto'}]}, 'conformidad_mit': True, 'especificacion': '# Especificación', 'guia_texto': GUIA},
          '0001': {'formato': 'redisenia/1', 'asignatura': {'codigo': '0001', 'nombre': 'Antigua'}, 'responsable': {'nombre': 'X'}, 'ficha': {}}}
APPS, LLAMADAS, REVS = {}, [], {}


class Mock(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def responde(self, obj, code=200):
        b = json.dumps(obj).encode(); self.send_response(code); self.send_header('Content-Type', 'application/json'); self.end_headers(); self.wfile.write(b)

    def cuerpo(self):
        n = int(self.headers.get('Content-Length') or 0); return self.rfile.read(n) if n else b''

    def do_GET(self):
        u = urllib.parse.urlparse(self.path); q = dict(urllib.parse.parse_qsl(u.query))
        if u.path == '/echo':  # destino de la redirección de Apps Script
            return self.responde(json.loads(q['r']))
        if u.path != '/exec': return self.responde({}, 404)
        if q.get('clave') != CLAVE: return self.responde({'ok': False, 'error': 'clave'})
        if q['accion'] == 'pendientes':
            return self.responde({'ok': True, 'pendientes': [{'codigo': c} for c in FICHAS if APPS.get(c, {}).get('estado') in (None, 'Reintentar')]})
        if q['accion'] == 'ficha':
            return self.responde({'ok': True, 'ficha': json.loads(json.dumps(FICHAS[q['codigo']]))})
        if q['accion'] == 'revisiones':
            return self.responde({'ok': True, 'revisiones': [{'codigo': c, 'fila': f} for c, (f, _) in REVS.items()]})
        if q['accion'] == 'revision':
            f, rv = REVS[q['codigo']]; return self.responde({'ok': True, 'fila': f, 'revision': rv})
        if q['accion'] == 'para_doi':
            return self.responde({'ok': True, 'apps': [{'codigo': c, 'repo': a['repo'], 'url': a['url'], 'asignatura': FICHAS[c]['asignatura']['nombre'], 'titulacion': 'Grado en Fisioterapia',
                                                        'responsable': FICHAS[c]['responsable']['nombre'], 'orcid': FICHAS[c]['responsable']['orcid'], 'coautores': FICHAS[c]['responsable'].get('coautores', [])} for c, a in APPS.items() if a['estado'] == 'Revisada']})

    def do_POST(self):
        b = self.cuerpo(); LLAMADAS.append(('POST', self.path))
        if self.path == '/exec':  # Apps Script: 302 hacia una URL de eco que se pide con GET
            d = json.loads(b)
            if d.get('clave') != CLAVE: r = {'ok': False, 'error': 'clave'}
            elif d.get('accion') == 'documento': LLAMADAS.append(('documento', d['codigo'], d['nombre'], d['texto'])); r = {'ok': True}
            elif d.get('accion') == 'revision_aplicada': REVS.pop(d['codigo'], None); r = {'ok': True}
            elif d.get('estado') not in ('En construcción', 'Para revisar', 'Revisada', 'Publicada con DOI', 'Error', 'Reintentar'): r = {'ok': False, 'error': 'datos'}
            else:
                a = APPS.setdefault(d['codigo'], {}); a.update({k: v for k, v in d.items() if k in ('estado', 'repo', 'url', 'doi', 'nota')}); r = {'ok': True}
            self.send_response(302); self.send_header('Location', '/echo?r=' + urllib.parse.quote(json.dumps(r))); self.end_headers(); return
        m = re.fullmatch(r'/gh/orgs/(\w[\w-]*)/repos', self.path)
        if m:
            if self.headers.get('Authorization') != 'Bearer T-org': return self.responde({'message': 'Bad credentials'}, 401)
            org, name = m.group(1), json.loads(b)['name']
            if org == 'fborrasumh': return self.responde({'message': 'Not Found'}, 404)
            dest = GITBASE / org / f'{name}.git'
            if dest.exists(): return self.responde({'message': 'name already exists'}, 422)
            dest.parent.mkdir(parents=True, exist_ok=True); subprocess.run(['git', 'init', '-q', '--bare', '-b', 'main', str(dest)], check=True)
            return self.responde({'full_name': f'{org}/{name}'}, 201)
        if self.path == '/gh/user/repos':  # cuenta personal: el token es de «fborrasumh»
            name = json.loads(b)['name']; dest = GITBASE / 'fborrasumh' / f'{name}.git'
            if dest.exists(): return self.responde({'message': 'name already exists'}, 422)
            dest.parent.mkdir(parents=True, exist_ok=True); subprocess.run(['git', 'init', '-q', '--bare', '-b', 'main', str(dest)], check=True)
            return self.responde({'full_name': f'fborrasumh/{name}'}, 201)
        if re.fullmatch(r'/gh/repos/[\w-]+/[\w-]+/pages', self.path):
            ya = ('pages', self.path) in LLAMADAS; LLAMADAS.append(('pages', self.path))
            return self.responde({'status': 'building'}, 409 if ya else 201)
        if self.path == '/zen/api/deposit/depositions':
            return self.responde({'id': 77, 'links': {'bucket': f'http://127.0.0.1:{PORT}/zen/bucket/77'}}, 201)
        if self.path == '/zen/api/deposit/depositions/77/actions/publish':
            return self.responde({'doi': '10.5281/zenodo.78', 'conceptdoi': '10.5281/zenodo.77'}, 202)
        self.responde({}, 404)

    def do_PUT(self):
        b = self.cuerpo(); LLAMADAS.append(('PUT', self.path, b[:4] if self.path.startswith('/zen/bucket') else json.loads(b)))
        self.responde({'ok': True})


srv = ThreadingHTTPServer(('127.0.0.1', 0), Mock); PORT = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
ENV = {**os.environ, 'REDISENIA_URL': f'http://127.0.0.1:{PORT}/exec', 'REDISENIA_CLAVE': CLAVE, 'ORG_TOKEN': 'T-org', 'ZENODO_TOKEN': 'T-zen',
       'GITHUB_API': f'http://127.0.0.1:{PORT}/gh', 'ZENODO_URL': f'http://127.0.0.1:{PORT}/zen', 'GIT_BASE': str(GITBASE),
       'GIT_AUTHOR_NAME': 't', 'GIT_AUTHOR_EMAIL': 't@t', 'GIT_COMMITTER_NAME': 't', 'GIT_COMMITTER_EMAIL': 't@t'}
fallos = 0


def fab(*args, env=None):
    return subprocess.run([sys.executable, str(RAIZ / 'scripts' / 'fabrica.py'), *args], capture_output=True, text=True, env=env or ENV)


def ok(msg, cond, extra=''):
    global fallos
    print(('✓ ' if cond else '✕ ') + msg + (f'  [{extra}]' if not cond and extra else ''))
    fallos += not cond


r = fab('cola'); ok('la cola lista las fichas sin app', json.loads(r.stdout) == ['0000', '0001'], r.stderr)
r = fab('cola', env={**ENV, 'REDISENIA_CLAVE': 'mala'}); ok('con clave mala la cola falla', r.returncode == 1 and 'clave' in r.stderr)
W = TMP / 'trabajo'
r = fab('prepara', '--codigo', '0001', '--dir', str(TMP / 'w1')); ok('ficha de RediseñIA antigua (sin conformidad MIT) rechazada', r.returncode == 1 and 'MIT' in r.stderr, r.stderr)
r = fab('prepara', '--codigo', '0000', '--dir', str(W)); ok('prepara el material', r.returncode == 0, r.stderr)
prompt = (W / 'PROMPT.md').read_text() if (W / 'PROMPT.md').exists() else ''
ok('el prompt fija los mínimos de los patrones aceptados, no de los descartados', 'al menos 10 en total y al menos 3 por cada uno de RA1' in prompt and 'repaso' not in prompt.split('## Cantidad mínima')[1].split('##')[0], prompt[:0])
ok('el comprobador de mínimos está disponible para Claude', (W / '.fabrica/scripts/fabrica.py').exists() and (W / 'entrada/minimos.json').exists())
ok('el prompt lleva asignatura, responsable con ORCID y coautor, y no a Fernando', 'Fisioterapia en el Sistema Nervioso' in prompt and 'Ana Prueba Ficticia (Universidad Nacional Pedro Henríquez Ureña, ORCID 0000-0002-1825-0097); Luis Coautor Ficticio (Universidad Nacional Pedro Henríquez Ureña, ORCID sin ORCID)' in prompt and '0000-0002-5519-4573' not in prompt)
ok('sin llaves sin rellenar en el prompt', not re.search(r'\{[a-z_]+\}', prompt))
ok('guía, especificación y ficha en entrada/', (W / 'entrada' / 'guia-docente.txt').read_text() == GUIA and (W / 'entrada' / 'especificacion.md').exists())
ok('el correo del responsable no entra en el material', 'ana@umh.es' not in (W / 'entrada' / 'ficha.json').read_text())
ok('la skill queda disponible para Claude Code', (W / '.claude' / 'skills' / 'forja-app-builder' / 'SKILL.md').exists())
ok('la hoja pasa a «En construcción»', APPS.get('0000', {}).get('estado') == 'En construcción')

# --- «Claude» simulado: monta la app con el andamiaje de la skill ---
cfg = json.loads((RAIZ / 'skill/forja-app-builder/assets/scaffold/app.example.json').read_text())
cfg.update(connect_extra=["'self'", 'https://script.google.com'], slug='0000', name='NeuroFisIA', authors=[{'name': 'Ana Prueba Ficticia', 'orcid': '0000-0002-1825-0097', 'affiliation': 'Universidad Miguel Hernández de Elche'},
                                                     {'name': 'Luis Coautor Ficticio', 'orcid': None, 'affiliation': 'Universidad Miguel Hernández de Elche'}])
cfg['idea_credit'] = 'A partir de la ficha de rediseño de Ana Prueba Ficticia (programa MedicinIA).'
(W / 'app.json').write_text(json.dumps(cfg, ensure_ascii=False))
r = subprocess.run([sys.executable, str(W / '.claude/skills/forja-app-builder/scripts/new_app.py'), '--config', str(W / 'app.json'), '--out', str(W / 'app')], capture_output=True, text=True, cwd=W)
ok('el andamiaje acepta el código como slug', r.returncode == 0, r.stderr[-400:])
A = W / 'app'
r = fab('comprueba', '--codigo', '0000', '--dir', str(A), '--org', 'medicinia-umh', '--entrada', str(W / 'entrada'))
ok('sin aviso de revisión, la comprobación lo exige', r.returncode == 1 and 'EN_REVISION' in r.stderr, r.stderr)
h = (A / 'index.html').read_text(); (A / 'index.html').write_text(h.replace('</script>', 'const EN_REVISION = true;\n</script>', 1))
r = fab('comprueba', '--codigo', '0000', '--dir', str(A), '--org', 'medicinia-umh', '--entrada', str(W / 'entrada'))
ok('sin revision.json, la comprobación lo exige', r.returncode == 1 and 'revision.json' in r.stderr, r.stderr)
IDS = ['caso-1', 'caso-2', 'item-1', 'img-1'] + [f'lab-{i}' for i in range(1, 8)]
def contrato(A, cod, n=None):
    ids = IDS[:n] if n else IDS
    h = (A / 'index.html').read_text()
    (A / 'index.html').write_text(h.replace('</script>', "const REVISABLES=" + json.dumps([{'id': i} for i in ids]) + ";const ENVIO_REVISION='https://script.google.com/x';fetch('./revision.json');/*revision/1*/\nconst CASO2='Dosis 50 mg';\n</script>", 1))
    (A / 'revision.json').write_text(json.dumps({'formato': 'revision/1', 'codigo': cod, 'items': {i: {'estado': 'pendiente', 'titulo': i, 'patron': 'lab', 'ra': ['RA1']} for i in ids}, 'historial': []}))
contrato(A, '0000', n=3)
r = fab('comprueba', '--codigo', '0000', '--dir', str(A), '--org', 'medicinia-umh', '--entrada', str(W / 'entrada'))
ok('con 3 casos del laboratorio (mínimo 10) no se publica', r.returncode == 1 and 'hay 3 y hacen falta al menos 10' in r.stderr, r.stderr)
r = fab('minimos', '--dir', str(A), '--entrada', str(W / 'entrada')); ok('Claude puede comprobar los mínimos antes de terminar', r.returncode == 1 and 'contenido insuficiente' in r.stderr, r.stderr)
h0 = (A / 'index.html').read_text(); import re as _re
(A / 'index.html').write_text(_re.sub(r"const REVISABLES=.*?\n</script>", '</script>', h0, count=1, flags=_re.S))
contrato(A, '0000')
(A / 'AUTOPSIA.md').write_text('# Autopsia'); (A / 'INFORME.md').write_text('# Informe')
(A / 'README.md').write_text((A / 'README.md').read_text() + '\nclave sk-' + 'a' * 30 + '\n')
r = fab('comprueba', '--codigo', '0000', '--dir', str(A), '--org', 'medicinia-umh', '--entrada', str(W / 'entrada')); ok('una clave en el README bloquea la publicación', r.returncode == 1 and 'clave' in r.stderr, r.stderr)
(A / 'README.md').write_text((A / 'README.md').read_text().replace('clave sk-' + 'a' * 30, ''))
r = fab('comprueba', '--codigo', '0000', '--dir', str(A), '--org', 'medicinia-umh', '--entrada', str(W / 'entrada')); ok('comprobaciones superadas', r.returncode == 0, r.stderr)
ok('LICENSE MIT con los dos autores y CITATION.cff sin DOI', 'Ana Prueba Ficticia, Luis Coautor Ficticio' in (A / 'LICENSE').read_text() and 'Fernando' not in (A / 'LICENSE').read_text() and 'doi:' not in (A / 'CITATION.cff').read_text() and '0000-0002-1825-0097' in (A / 'CITATION.cff').read_text())
ok('los enlaces apuntan a la organización', 'medicinia-umh.github.io/0000' in (A / 'README.md').read_text() and 'fborrasumh.github.io/0000' not in (A / 'README.md').read_text())

r = fab('publica', '--codigo', '0000', '--dir', str(A), '--org', 'medicinia-umh', '--entrada', str(W / 'entrada')); ok('publica en la organización', r.returncode == 0, r.stderr)
clon = TMP / 'clon'; subprocess.run(['git', 'clone', '-q', str(GITBASE / 'medicinia-umh/0000.git'), str(clon)], check=True)
ok('el repo tiene la app y el informe en docs/, pero no la autopsia de la guía', (clon / 'index.html').exists() and (clon / 'docs/INFORME.md').exists() and not (clon / 'docs/AUTOPSIA.md').exists() and not (clon / 'node_modules').exists())
ok('la autopsia va al receptor privado', ('documento', '0000', 'AUTOPSIA.md', '# Autopsia') in LLAMADAS)
ok('en revisión, la app no se indexa en buscadores', '<meta name="robots" content="noindex">' in (clon / 'index.html').read_text())
ok('Pages activado', any(x[0] == 'pages' for x in LLAMADAS))
ok('la hoja pasa a «Para revisar» con URL', APPS['0000'].get('estado') == 'Para revisar' and APPS['0000'].get('url') == 'https://medicinia-umh.github.io/0000/')
r = fab('cola'); ok('ya no vuelve a la cola', json.loads(r.stdout) == ['0001'])
r = fab('publica', '--codigo', '0000', '--dir', str(A), '--org', 'medicinia-umh', '--sin-estado'); ok('reconstruir sobre un repo existente no falla', r.returncode == 0, r.stderr)
n_commits = subprocess.run(['git', '--git-dir', str(GITBASE / 'medicinia-umh/0000.git'), 'rev-list', '--count', 'main'], capture_output=True, text=True).stdout.strip()
ok('sin cambios no hay commit vacío', n_commits == '1', n_commits)

# --- revisión de cada contenido por el responsable ---
R = TMP / 'rev'
REVS['0000'] = (5, {'formato': 'revision/1', 'codigo': '0000', 'responsable': {'nombre': 'Ana Prueba Ficticia'},
                    'items': [{'id': 'caso-1', 'estado': 'revisado'}, {'id': 'caso-2', 'estado': 'corregir', 'nota': 'La dosis es 5 mg'},
                              {'id': 'img-1', 'estado': 'retirado'}, {'id': 'inventado', 'estado': 'revisado'}]})
r = fab('revisiones'); ok('la cola de revisiones lista la asignatura', json.loads(r.stdout) == ['0000'], r.stderr)
r = fab('revision', '--codigo', '0000', '--dir', str(R), '--org', 'medicinia-umh'); ok('aplica las decisiones', r.returncode == 0 and '3 decisiones' in r.stdout and '1 ids desconocidos' in r.stdout, r.stdout + r.stderr)
rv = json.loads((R / 'app/revision.json').read_text())['items']
ok('revisado, retirado y corregir quedan en revision.json', rv['caso-1']['estado'] == 'revisado' and rv['img-1']['estado'] == 'retirado' and rv['caso-2']['estado'] == 'corregir' and rv['item-1']['estado'] == 'pendiente')
ok('se prepara la corrección para Claude con la nota', 'La dosis es 5 mg' in (R / 'CORRECCIONES.md').read_text() and (R / 'PROMPT_CORRECCION.md').exists() and '{codigo}' not in (R / 'PROMPT_CORRECCION.md').read_text())
h = (R / 'app/index.html').read_text(); (R / 'app/index.html').write_text(h.replace("'caso-2'", "'caso-X'").replace('"caso-2"', '"caso-X"'))
r = fab('cierra-revision', '--codigo', '0000', '--dir', str(R)); ok('si la corrección renombra un id, no se publica', r.returncode == 1 and 'caso-2' in r.stderr, r.stderr)
(R / 'app/index.html').write_text(h.replace('Dosis 50 mg', 'Dosis 5 mg'))
r = fab('cierra-revision', '--codigo', '0000', '--dir', str(R)); ok('publica la revisión con la corrección', r.returncode == 0, r.stderr)
subprocess.run(['git', '-C', str(clon), 'pull', '-q'], check=True)
rv = json.loads((clon / 'revision.json').read_text())['items']
ok('lo corregido vuelve a «pendiente» para que el responsable lo vea', rv['caso-2']['estado'] == 'pendiente' and 'Corregido' in rv['caso-2']['nota'] and 'Dosis 5 mg' in (clon / 'index.html').read_text())
ok('queda constancia de la corrección en docs/', any(p.name.startswith('correcciones-') for p in (clon / 'docs').iterdir()))
ok('la revisión queda aplicada y la app sigue «Para revisar»', '0000' not in REVS and APPS['0000']['estado'] == 'Para revisar' and 'Quedan 9' in APPS['0000']['nota'], APPS['0000'])
APPS['0000']['estado'] = 'Revisada'
r = fab('doi', '--org', 'medicinia-umh'); ok('con contenidos sin revisar no se acuña el DOI aunque la hoja diga «Revisada»', r.returncode == 0 and APPS['0000']['estado'] == 'Para revisar' and not APPS['0000'].get('doi'), r.stderr)
REVS['0000'] = (9, {'formato': 'revision/1', 'codigo': '0000', 'responsable': {'nombre': 'Ana Prueba Ficticia'},
                    'items': [{'id': 'caso-2', 'estado': 'revisado'}, {'id': 'item-1', 'estado': 'revisado'}] + [{'id': f'lab-{i}', 'estado': 'revisado'} for i in range(1, 8)]})
R2 = TMP / 'rev2'; r = fab('revision', '--codigo', '0000', '--dir', str(R2), '--org', 'medicinia-umh')
ok('sin nada que corregir no se llama a Claude', r.returncode == 0 and not (R2 / 'CORRECCIONES.md').exists(), r.stderr)
r = fab('cierra-revision', '--codigo', '0000', '--dir', str(R2)); ok('todo revisado: la app pasa sola a «Revisada»', r.returncode == 0 and APPS['0000']['estado'] == 'Revisada', r.stderr)
APPS['0000']['estado'] = 'Para revisar'
r = fab('doi', '--org', 'medicinia-umh'); ok('sin apps revisadas, el DOI no hace nada', r.returncode == 0 and not any(x[1].startswith('/zen') for x in LLAMADAS if len(x) > 1))
APPS['0000']['estado'] = 'Revisada'
r = fab('doi', '--org', 'medicinia-umh'); ok('acuña el DOI', r.returncode == 0 and APPS['0000'].get('estado') == 'Publicada con DOI' and APPS['0000'].get('doi') == '10.5281/zenodo.77', r.stderr)
meta = next(x[2] for x in LLAMADAS if x[0] == 'PUT' and x[1].endswith('/77'))['metadata']
ok('Zenodo: responsable con ORCID y coautor, sin Fernando', [c['name'] for c in meta['creators']] == ['Ana Prueba Ficticia', 'Luis Coautor Ficticio'] and meta['creators'][0].get('orcid') and 'orcid' not in meta['creators'][1])
ok('Zenodo: MIT, software y enlace al repo', meta['license'] == 'MIT' and meta['upload_type'] == 'software' and 'github.com/medicinia-umh/0000' in meta['related_identifiers'][0]['identifier'])
ok('Zenodo: se sube un zip', any(x[0] == 'PUT' and x[1].startswith('/zen/bucket') and x[2] == b'PK\x03\x04' for x in LLAMADAS))
subprocess.run(['git', '-C', str(clon), 'pull', '-q'], check=True)
ok('el repo pierde el aviso y el noindex, y gana CITATION.cff y DOI', 'const EN_REVISION = false;' in (clon / 'index.html').read_text() and 'noindex' not in (clon / 'index.html').read_text() and '10.5281/zenodo.77' in (clon / 'CITATION.cff').read_text() and '10.5281/zenodo.77' in (clon / 'README.md').read_text())
ok('CITATION.cff con ORCID del responsable', 'orcid: "https://orcid.org/0000-0002-1825-0097"' in (clon / 'CITATION.cff').read_text())
# --- cuenta personal (fborrasumh) en lugar de organización ---
FICHAS['0002'] = json.loads(json.dumps(FICHAS['0000'])); FICHAS['0002']['asignatura']['codigo'] = '0002'
W2 = TMP / 'w2'; r = fab('prepara', '--codigo', '0002', '--dir', str(W2)); ok('cuenta personal: prepara', r.returncode == 0, r.stderr)
cfg['slug'] = '0002'; (W2 / 'app.json').write_text(json.dumps(cfg, ensure_ascii=False))
subprocess.run([sys.executable, str(W2 / '.claude/skills/forja-app-builder/scripts/new_app.py'), '--config', str(W2 / 'app.json'), '--out', str(W2 / 'app')], capture_output=True, cwd=W2)
h = (W2 / 'app/index.html').read_text(); (W2 / 'app/index.html').write_text(h.replace('</script>', 'const EN_REVISION = true;\n</script>', 1)); contrato(W2 / 'app', '0002')
r = fab('comprueba', '--codigo', '0002', '--dir', str(W2 / 'app'), '--org', 'fborrasumh', '--entrada', str(W2 / 'entrada')); ok('cuenta personal: comprobaciones', r.returncode == 0, r.stderr)
r = fab('publica', '--codigo', '0002', '--dir', str(W2 / 'app'), '--org', 'fborrasumh', '--entrada', str(W2 / 'entrada'))
ok('cuenta personal: crea fborrasumh/0002 y lo publica', r.returncode == 0 and (GITBASE / 'fborrasumh/0002.git').exists() and APPS['0002'].get('url') == 'https://fborrasumh.github.io/0002/', r.stderr)
r = fab('estado', '--codigo', '0000', '--estado', 'Inventado'); ok('un estado inventado no pasa', r.returncode == 1)
ok('ningún token en las salidas', not any(t in (r.stdout + r.stderr) for t in ('T-org', 'T-zen')))
srv.shutdown()
print('FALLOS:', fallos); sys.exit(1 if fallos else 0)
