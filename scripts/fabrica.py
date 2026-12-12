#!/usr/bin/env python3
"""Fábrica de apps de asignatura (programa CampusIA UNPHU).

Lee la cola de fichas revisadas del receptor de RediseñIA (Apps Script), prepara el
material para Claude Code, comprueba la app que sale, la publica en ORG/<código> con
GitHub Pages y, cuando el responsable la marca «Revisada», acuña su DOI en Zenodo.

Subórdenes: cola · prepara · comprueba · publica · estado · doi · revisiones · revision · cierra-revision
Variables de entorno: REDISENIA_URL, REDISENIA_CLAVE, ORG, ORG_TOKEN, ZENODO_TOKEN,
y para pruebas GITHUB_API, GIT_BASE, ZENODO_URL.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, urllib.error, urllib.parse, urllib.request, pathlib

RAIZ = pathlib.Path(__file__).resolve().parent.parent
CFG = json.loads((RAIZ / 'fabrica.json').read_text())
env = lambda k, d=None: os.environ.get(k) or d
GITHUB_API = env('GITHUB_API', 'https://api.github.com')
ZENODO_URL = env('ZENODO_URL', 'https://zenodo.org')
CLAVES = re.compile(r'sk-[A-Za-z0-9_-]{20,}|sk-ant-[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{30,}|ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}')


class Fallo(Exception):
    pass


def http(metodo, url, datos=None, cab=None, crudo=False):
    cuerpo = datos if isinstance(datos, (bytes, type(None))) else json.dumps(datos).encode()
    req = urllib.request.Request(url, data=cuerpo, method=metodo, headers=cab or {})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            b = r.read()
            return b if crudo else (json.loads(b) if b else {})
    except urllib.error.HTTPError as e:
        raise Fallo(f'{metodo} {url.split("?")[0]} → HTTP {e.code}: {e.read()[:300].decode("utf8", "replace")}')


# ---------- receptor de RediseñIA ----------
NOINDEX = '<meta name="robots" content="noindex">'


def receptor_get(**q):
    q['clave'] = env('REDISENIA_CLAVE')
    if not env('REDISENIA_URL') or not env('REDISENIA_CLAVE'):
        raise Fallo('faltan los secretos REDISENIA_URL y/o REDISENIA_CLAVE')
    r = http('GET', env('REDISENIA_URL') + '?' + urllib.parse.urlencode(q))
    if r.get('ok') and 'servicio' in r:
        raise Fallo('el receptor de Apps Script es la versión anterior: pega el Code.gs v1.1, ejecuta configurar() y publica una versión nueva del despliegue')
    if not r.get('ok'):
        raise Fallo(f'receptor: {r.get("error")}')
    return r


def estado(codigo, est, **extra):
    """Apps Script responde a POST con una redirección 302 que urllib sigue con GET: es lo esperado."""
    d = {'accion': 'estado', 'clave': env('REDISENIA_CLAVE'), 'codigo': codigo, 'estado': est, **{k: v for k, v in extra.items() if v}}
    r = http('POST', env('REDISENIA_URL'), json.dumps(d).encode(), {'Content-Type': 'text/plain;charset=utf-8'})
    if not r.get('ok'):
        raise Fallo(f'receptor (estado): {r.get("error")}')


# ---------- cola ----------
def cmd_cola(a):
    lista = receptor_get(accion='pendientes', max=a.max or CFG['max_por_tanda'])['pendientes']
    codigos = [str(p['codigo']) for p in lista if re.fullmatch(r'[A-Za-z0-9_-]{1,39}', str(p['codigo']))]
    salida = json.dumps(codigos)
    print(salida)
    if env('GITHUB_OUTPUT'):
        with open(env('GITHUB_OUTPUT'), 'a') as f:
            f.write(f'codigos={salida}\n')
    resumen = (f'**{len(codigos)} asignatura(s) en cola:** ' + ', '.join(codigos)) if codigos else (
        '**Cola vacía: no se construye nada.** Para que una asignatura entre, en la hoja «RediseñIA · Control» → pestaña Fichas, '
        'su fila vigente (Vigente = «Sí») debe tener «Revisada» en «Estado de revisión», y no debe tener ya una app en la pestaña Apps '
        '(salvo que su estado sea «Reintentar»). También puedes lanzar el flujo con el código de la asignatura.')
    print(resumen, file=sys.stderr)
    if env('GITHUB_STEP_SUMMARY'):
        with open(env('GITHUB_STEP_SUMMARY'), 'a') as f:
            f.write(resumen + '\n')


# ---------- prepara ----------
def rellena(plantilla, **campos):
    """Sustituye solo {campo} conocidos: las plantillas llevan JSON con llaves que no se tocan."""
    for k, v in campos.items():
        plantilla = plantilla.replace('{' + k + '}', str(v))
    return plantilla


def autores(ficha):
    r = ficha.get('responsable') or {}
    lista = []
    if r.get('nombre'):
        lista.append({'name': r['nombre'].strip(), 'orcid': (r.get('orcid') or '').strip() or None, 'affiliation': CFG['afiliacion_por_defecto']})
    for c in r.get('coautores') or []:  # los profesores que el responsable escribe en RediseñIA, en su orden
        if (c.get('nombre') or '').strip():
            lista.append({'name': c['nombre'].strip(), 'orcid': (c.get('orcid') or '').strip() or None, 'affiliation': CFG['afiliacion_por_defecto']})
    fijo = CFG.get('autor_fijo')
    if fijo and not any(x['orcid'] and x['orcid'] == fijo['orcid'] for x in lista):
        lista.append(fijo)
    return lista


def cmd_prepara(a):
    d = pathlib.Path(a.dir); (d / 'entrada').mkdir(parents=True, exist_ok=True)
    ficha = receptor_get(accion='ficha', codigo=a.codigo)['ficha']
    if not ficha.get('conformidad_mit'):
        raise Fallo('la ficha no tiene la conformidad MIT del responsable (RediseñIA anterior a v1.1.0): pide que la reenvíe')
    if len(ficha.get('guia_texto') or '') < 500:
        raise Fallo('la ficha no trae la guía docente completa (RediseñIA anterior a v1.1.0): pide que la reenvíe')
    asig = ficha.get('asignatura') or {}
    if str(asig.get('codigo')) != a.codigo:
        raise Fallo(f'el código de la ficha ({asig.get("codigo")}) no coincide con {a.codigo}')
    correo = (ficha.get('responsable') or {}).pop('correo', None)  # el correo no hace falta para construir
    if correo:  # ni en el texto de la especificación, que lo lleva en «Responsable y coautoría»
        ficha = json.loads(json.dumps(ficha, ensure_ascii=False).replace(', ' + correo, '').replace(correo, ''))
    (d / 'entrada' / 'ficha.json').write_text(json.dumps(ficha, ensure_ascii=False, indent=2))
    (d / 'entrada' / 'guia-docente.txt').write_text(ficha['guia_texto'])
    (d / 'entrada' / 'especificacion.md').write_text(ficha.get('especificacion') or '')
    au = autores(ficha)
    mins = minimos_de(ficha)
    (d / 'entrada' / 'minimos.json').write_text(json.dumps(mins, ensure_ascii=False, indent=1))
    fab = d / '.fabrica'
    (fab / 'scripts').mkdir(parents=True, exist_ok=True)
    shutil.copy2(RAIZ / 'scripts' / 'fabrica.py', fab / 'scripts' / 'fabrica.py'); shutil.copy2(RAIZ / 'fabrica.json', fab / 'fabrica.json')
    tabla = '\n'.join(f'- {m["nombre"]} (`patron: "{k}"`): al menos {m["total"]} en total' + (f' y al menos {m["por_ra"]} por cada uno de {", ".join(m["ra"])}' if m['ra'] else '') for k, m in mins.items()) or '- (la ficha no tiene patrones con mínimo)'
    txt = rellena((RAIZ / 'PROMPT.md').read_text(),
        codigo=a.codigo, asignatura=asig.get('nombre', ''), titulacion=asig.get('titulacion') or 'titulación no consta',
        autores='; '.join(f'{x["name"]} ({x["affiliation"]}, ORCID {x["orcid"] or "sin ORCID"})' for x in au),
        responsable=au[0]['name'], node_modules=a.node_modules, receptor=env('REDISENIA_URL'), minimos=tabla)
    (d / 'PROMPT.md').write_text(txt)
    sk = d / '.claude' / 'skills' / 'forja-app-builder'
    if sk.exists():
        shutil.rmtree(sk)
    shutil.copytree(RAIZ / 'skill' / 'forja-app-builder', sk)
    if not a.sin_estado:
        estado(a.codigo, 'En construcción')
    print(f'preparado {a.codigo} en {d}')


# ---------- comprueba ----------
MIT = '''MIT License

Copyright (c) {anio} {autores}

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
'''


def cmd_comprueba(a):
    d = pathlib.Path(a.dir); org = a.org; c = a.codigo; errores = []
    # LICENSE y CITATION.cff los pone la fábrica, con los autores de la ficha (no los inventa la IA)
    au = autores(json.loads((pathlib.Path(a.entrada) / 'ficha.json').read_text()))
    if (d / 'index.html').is_file():
        m = re.search(r'<title>([^<·|]+)', (d / 'index.html').read_text()); nombre = m.group(1).strip() if m else c
        (d / 'LICENSE').write_text(MIT.format(anio=__import__('datetime').date.today().year, autores=', '.join(x['name'] for x in au)))
        (d / 'CITATION.cff').write_text(cff(nombre, au, None, f'https://github.com/{org}/{c}', '1.0.0'))
    for f in ('index.html', 'README.md', 'LICENSE', 'CITATION.cff'):
        if not (d / f).is_file():
            errores.append(f'falta {f}')
    if errores:
        raise Fallo('; '.join(errores))
    # enlaces: el andamiaje apunta a fborrasumh; la app vive en la organización
    for f in ('README.md', 'CITATION.cff', 'index.html'):
        p = d / f; s = p.read_text()
        s2 = s.replace(f'fborrasumh.github.io/{c}', f'{org}.github.io/{c}').replace(f'github.com/fborrasumh/{c}', f'github.com/{org}/{c}')
        if s2 != s:
            p.write_text(s2)
    html = (d / 'index.html').read_text()
    if 'const EN_REVISION = true;' in html and NOINDEX not in html:  # en revisión: fuera de los buscadores
        html = re.sub(r'(<head[^>]*>)', lambda m: m.group(1) + NOINDEX, html, count=1); (d / 'index.html').write_text(html)
    if CLAVES.search(html) or CLAVES.search((d / 'README.md').read_text()):
        errores.append('hay algo con forma de clave de API en index.html o README.md')
    if 'const EN_REVISION = true;' not in html:
        errores.append('falta «const EN_REVISION = true;» en index.html')
    if len(html.encode()) > 3_000_000:
        errores.append(f'index.html pesa {len(html.encode()) // 1024} KB (máx. 3 MB)')
    for idioma in ('"es"', '"en"', '"pt"'):
        if idioma not in html and idioma.replace('"', "'") not in html:
            errores.append(f'no aparece el idioma {idioma}')
    if re.search(r'WebLLM|ollama|LM Studio', html, re.I):
        errores.append('incluye IA local')
    js = d / 'all.js'
    if js.is_file():
        r = subprocess.run(['node', '--check', str(js)], capture_output=True, text=True)
        if r.returncode:
            errores.append('all.js no compila: ' + r.stderr[:200])
    errores += revision_inicial_errores(d, c, html)
    mp = pathlib.Path(a.entrada) / 'minimos.json'
    if mp.exists():
        errores += minimos_errores(d, json.loads(mp.read_text()))
    if re.search(r'Nombre Apellido|…\s*\(quien aportó', (d / 'README.md').read_text()):
        errores.append('el README conserva texto de plantilla')
    if errores:
        raise Fallo('; '.join(errores))
    print(f'{c}: comprobaciones superadas')


def lee_revision(d):
    try:
        r = json.loads((pathlib.Path(d) / 'revision.json').read_text())
    except (OSError, ValueError):
        return None
    return r if r.get('formato') == 'revision/1' and isinstance(r.get('items'), dict) else None


def revision_inicial_errores(d, c, html):
    r, e = lee_revision(d), []
    if not r:
        return ['falta revision.json (formato revision/1) con los contenidos que debe revisar el responsable']
    if str(r.get('codigo')) != c:
        e.append(f'revision.json es de otra asignatura ({r.get("codigo")})')
    if not r['items']:
        e.append('revision.json no lista ningún contenido revisable')
    if any(not re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,119}', k) for k in r['items']):
        e.append('revision.json tiene ids no válidos (solo minúsculas, números, guiones)')
    if any(v.get('estado') != 'pendiente' for v in r['items'].values()):
        e.append('en una app nueva todos los contenidos empiezan «pendiente»')
    for k in list(r['items'])[:50]:
        if k not in html:
            e.append(f'el id «{k}» de revision.json no aparece en index.html'); break
    for marca, msg in (('revision.json', 'la app no carga revision.json'), ('revision/1', 'la app no envía la revisión (formato revision/1)'),
                       ('REVISABLES', 'falta REVISABLES en la app'), ('script.google.com', 'la app no apunta al receptor de revisiones')):
        if marca not in html:
            e.append(msg)
    m = re.search(r"connect-src([^;\"]*)", html)
    if m and "'self'" not in m.group(1):
        e.append("la CSP no permite connect-src 'self' (no podría leer revision.json)")
    return e


def cuenta_revision(r):
    est = [v.get('estado') for v in r['items'].values()]
    return {k: est.count(k) for k in ('pendiente', 'revisado', 'corregir', 'retirado')}


# ---------- revisión del responsable ----------
def cmd_revisiones(a):
    codigos = [str(x['codigo']) for x in receptor_get(accion='revisiones')['revisiones'] if re.fullmatch(r'[A-Za-z0-9_-]{1,39}', str(x['codigo']))]
    salida = json.dumps(codigos); print(salida)
    if env('GITHUB_OUTPUT'):
        with open(env('GITHUB_OUTPUT'), 'a') as f:
            f.write(f'codigos={salida}\n')


def cmd_revision(a):
    """Aplica la última revisión enviada por el responsable al revision.json del repo (sin publicar todavía)."""
    d = pathlib.Path(a.dir); d.mkdir(parents=True, exist_ok=True); app = d / 'app'
    q = receptor_get(accion='revision', codigo=a.codigo); rev, fila = q['revision'], q['fila']
    if str(rev.get('codigo')) != a.codigo:
        raise Fallo('la revisión es de otra asignatura')
    if app.exists():
        shutil.rmtree(app)
    git('clone', '-q', remoto(a.org, a.codigo), str(app))
    r = lee_revision(app)
    if not r:
        raise Fallo('el repo de la app no tiene revision.json: reconstrúyela con la fábrica actual («Reintentar»)')
    hoy = __import__('datetime').date.today().isoformat(); quien = (rev.get('responsable') or {}).get('nombre', '')
    aplicados, ignorados, corregir = 0, [], []
    for it in rev.get('items') or []:
        k, est = str(it.get('id')), it.get('estado')
        if k not in r['items'] or est not in ('pendiente', 'revisado', 'corregir', 'retirado'):
            ignorados.append(k); continue
        r['items'][k].update(estado=est, fecha=hoy, por=quien, nota=str(it.get('nota') or '')[:1000])
        aplicados += 1
        if est == 'corregir':
            corregir.append((k, r['items'][k].get('titulo', ''), r['items'][k]['nota']))
    r.setdefault('historial', []).append({'fecha': hoy, 'responsable': quien, 'aplicados': aplicados, 'ignorados': ignorados[:50], **cuenta_revision(r)})
    (app / 'revision.json').write_text(json.dumps(r, ensure_ascii=False, indent=1))
    if corregir:
        (d / 'CORRECCIONES.md').write_text('# Correcciones pedidas por el responsable\n\n' + '\n'.join(f'- `{k}` ({t}): {n}' for k, t, n in corregir) + '\n')
        sk = d / '.claude' / 'skills' / 'forja-app-builder'
        if not sk.exists():
            shutil.copytree(RAIZ / 'skill' / 'forja-app-builder', sk)
        (d / 'PROMPT_CORRECCION.md').write_text(rellena((RAIZ / 'PROMPT_CORRECCION.md').read_text(), codigo=a.codigo, node_modules=a.node_modules))
    (d / 'fila.txt').write_text(str(fila))
    print(f'{a.codigo}: {aplicados} decisiones aplicadas, {len(corregir)} a corregir, {len(ignorados)} ids desconocidos')
    if env('GITHUB_OUTPUT'):
        with open(env('GITHUB_OUTPUT'), 'a') as f:
            f.write(f'corregir={"true" if corregir else "false"}\nfila={fila}\n')


def cmd_cierra_revision(a):
    """Comprueba, publica el revision.json (y las correcciones), marca la revisión aplicada y pone el estado de la app."""
    d = pathlib.Path(a.dir); app = d / 'app'; fila = int((d / 'fila.txt').read_text())
    r = lee_revision(app)
    if not r:
        raise Fallo('revision.json dañado tras la corrección')
    html = (app / 'index.html').read_text()
    if CLAVES.search(html):
        raise Fallo('hay algo con forma de clave de API en index.html')
    if not re.search(r'const EN_REVISION = (true|false);', html):
        raise Fallo('falta la línea EN_REVISION en index.html')
    faltan = [k for k in r['items'] if r['items'][k].get('estado') not in ('retirado',) and k not in html]
    if faltan:
        raise Fallo(f'la corrección ha quitado o renombrado ids: {", ".join(faltan[:10])}')
    if (d / 'CORRECCIONES.md').exists():
        # lo corregido vuelve a «pendiente»: el responsable tiene que ver la versión nueva
        for v in r['items'].values():
            if v.get('estado') == 'corregir':
                v['estado'] = 'pendiente'; v['nota'] = 'Corregido por la fábrica, falta revisarlo: ' + v.get('nota', '')
        (app / 'revision.json').write_text(json.dumps(r, ensure_ascii=False, indent=1))
        (app / 'docs').mkdir(exist_ok=True)
        hoy = __import__('datetime').date.today().isoformat()
        shutil.copy2(d / 'CORRECCIONES.md', app / 'docs' / f'correcciones-{hoy}.md')
    n = cuenta_revision(r)
    git('add', '-A', cwd=app)
    if subprocess.run(['git', 'diff', '--cached', '--quiet'], cwd=app).returncode:
        git('-c', 'user.name=Fábrica CampusIA UNPHU', '-c', 'user.email=fabrica@users.noreply.github.com', 'commit', '-qm',
            f'Revisión del responsable: {n["revisado"]} revisados, {n["retirado"]} retirados, {n["pendiente"]} pendientes', cwd=app)
        git('push', '-q', 'origin', 'HEAD:main', cwd=app)
    estado_post({'accion': 'revision_aplicada', 'codigo': a.codigo, 'fila': fila})
    if n['pendiente'] == 0 and n['corregir'] == 0:
        estado(a.codigo, 'Revisada', nota=f'Todo revisado por el responsable ({n["revisado"]} revisados, {n["retirado"]} retirados): esta noche se acuña el DOI')
    else:
        estado(a.codigo, 'Para revisar', nota=f'Quedan {n["pendiente"]} contenidos por revisar ({n["revisado"]} revisados, {n["retirado"]} retirados)')
    print(f'{a.codigo}: revisión publicada · {n}')


def estado_post(d):
    d = {**d, 'clave': env('REDISENIA_CLAVE')}
    r = http('POST', env('REDISENIA_URL'), json.dumps(d).encode(), {'Content-Type': 'text/plain;charset=utf-8'})
    if not r.get('ok'):
        raise Fallo(f'receptor ({d.get("accion")}): {r.get("error")}')


# ---------- mínimos de contenido ----------
def minimos_de(ficha):
    """Por cada patrón aceptado en la ficha: cuántos contenidos hacen falta en total y por cada RA vinculado."""
    out = {}
    for p in (ficha.get('ficha') or {}).get('patrones') or []:
        if not p or p.get('dec') not in ('acepto', 'cambio') or p.get('sinActividad'):
            continue
        m = CFG['minimos'].get(p.get('id'))
        if m:
            out[p['id']] = {'nombre': m['nombre'], 'total': m['total'], 'por_ra': m['por_ra'], 'ra': [str(x) for x in (p.get('ra') or [])]}
    return out


def minimos_errores(d, mins):
    r = lee_revision(d)
    if not r:
        return ['falta revision.json']
    e, items = [], [v for v in r['items'].values() if v.get('estado') != 'retirado']
    for pid, m in mins.items():
        suyos = [v for v in items if v.get('patron') == pid]
        if len(suyos) < m['total']:
            e.append(f'{m["nombre"]} ({pid}): hay {len(suyos)} y hacen falta al menos {m["total"]}')
        for ra in m['ra']:
            n = sum(1 for v in suyos if ra in [str(x) for x in (v.get('ra') or [])])
            if n < m['por_ra']:
                e.append(f'{m["nombre"]} ({pid}) para {ra}: hay {n} y hacen falta al menos {m["por_ra"]}')
    return e


def cmd_minimos(a):
    mins = json.loads((pathlib.Path(a.entrada) / 'minimos.json').read_text())
    e = minimos_errores(a.dir, mins)
    if e:
        raise Fallo('contenido insuficiente: ' + '; '.join(e))
    print('mínimos de contenido cumplidos: ' + ', '.join(f'{k} ≥ {v["total"]}' for k, v in mins.items()))


# ---------- publica ----------
def gh(metodo, ruta, datos=None):
    return http(metodo, GITHUB_API + ruta, datos, {'Authorization': f'Bearer {env("ORG_TOKEN")}', 'Accept': 'application/vnd.github+json', 'Content-Type': 'application/json'})


def git(*args, cwd=None):
    r = subprocess.run(['git', *args], cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        raise Fallo('git ' + args[0] + ': ' + (r.stderr or r.stdout).replace(env('ORG_TOKEN') or '\0', '***')[:300])
    return r.stdout


def remoto(org, repo):
    base = env('GIT_BASE')
    return f'{base}/{org}/{repo}.git' if base else f'https://x-access-token:{env("ORG_TOKEN")}@github.com/{org}/{repo}.git'


def empuja(org, repo, origen, mensaje):
    """Clona el repo si existe (para no perder historial al reconstruir), copia los ficheros y empuja."""
    with tempfile.TemporaryDirectory() as t:
        w = pathlib.Path(t) / 'w'
        if subprocess.run(['git', 'clone', '-q', remoto(org, repo), str(w)], capture_output=True).returncode:
            w.mkdir(); git('init', '-q', '-b', 'main', cwd=w); git('remote', 'add', 'origin', remoto(org, repo), cwd=w)
        for f in pathlib.Path(origen).iterdir():
            if f.name in ('.git', 'node_modules', '__pycache__'):
                continue
            dest = w / f.name
            if dest.is_dir():
                shutil.rmtree(dest)
            (shutil.copytree if f.is_dir() else shutil.copy2)(f, dest)
        git('add', '-A', cwd=w)
        if not subprocess.run(['git', 'diff', '--cached', '--quiet'], cwd=w).returncode:
            return False
        git('-c', 'user.name=Fábrica CampusIA UNPHU', '-c', 'user.email=fabrica@users.noreply.github.com', 'commit', '-q', '-m', mensaje, cwd=w)
        git('push', '-q', 'origin', 'HEAD:main', cwd=w)
        return True


def cmd_publica(a):
    org, c, d = a.org, a.codigo, pathlib.Path(a.dir)
    ficha = json.loads((pathlib.Path(a.entrada) / 'ficha.json').read_text()) if a.entrada else {}
    asig = ficha.get('asignatura') or {}
    url = f'https://{org}.github.io/{c}/'
    abiertas = CFG.get('apps_abiertas', True)
    if not abiertas:
        url = f'https://github.com/{org}/{c}'
    datos = {'private': not abiertas, 'name': c, 'description': f'{c} {asig.get("nombre", "")} · app de asignatura (CampusIA UNPHU, UNPHU)'[:350], 'homepage': url, 'has_wiki': False}
    try:  # organización; si «ORG» es una cuenta personal (p. ej. fborrasumh), /orgs responde 404 y se crea en la cuenta del token
        try:
            gh('POST', f'/orgs/{org}/repos', datos)
        except Fallo as e:
            if 'HTTP 404' not in str(e):
                raise
            gh('POST', '/user/repos', datos)
    except Fallo as e:
        if 'HTTP 422' not in str(e):  # 422: ya existe (reconstrucción)
            raise
    au = d / 'AUTOPSIA.md'
    if au.exists():  # el análisis de la guía docente no se publica: se guarda en el receptor privado de la universidad
        if env('REDISENIA_URL') and env('REDISENIA_CLAVE'):
            estado_post({'accion': 'documento', 'codigo': c, 'nombre': 'AUTOPSIA.md', 'texto': au.read_text()})
        au.unlink()
    for f in ('INFORME.md',):
        if (d / f).exists():
            (d / 'docs').mkdir(exist_ok=True); shutil.move(str(d / f), d / 'docs' / f)
    empuja(org, c, d, f'App de la asignatura {c} generada por la fábrica a partir de la ficha de RediseñIA')
    if abiertas:
        try:
            gh('POST', f'/repos/{org}/{c}/pages', {'source': {'branch': 'main', 'path': '/'}})
        except Fallo as e:
            if 'HTTP 409' not in str(e):  # 409: Pages ya activo
                raise
    if not a.sin_estado:
        estado(c, 'Para revisar', repo=f'{org}/{c}', url=url, nota='Revísala y pon «Revisada» en la hoja Apps para acuñar el DOI' if abiertas
               else 'App cerrada: descarga index.html del repo privado y súbela al campus virtual para revisarla')
    print(f'{c}: publicada en {url}')


# ---------- doi ----------
def cff(nombre, autores_, doi, url_repo, version):
    lineas = ['cff-version: 1.2.0', 'message: "Si usas esta app, cítala así."', f'title: "{nombre}"', 'type: software', 'license: MIT',
              f'version: "{version}"'] + ([f'doi: {doi}'] if doi else []) + [f'repository-code: "{url_repo}"', 'authors:']
    for x in autores_:
        partes = x['name'].split()
        lineas += [f'  - given-names: "{partes[0]}"', f'    family-names: "{" ".join(partes[1:]) or partes[0]}"', f'    affiliation: "{x["affiliation"]}"']
        if x.get('orcid'):
            lineas.append(f'    orcid: "https://orcid.org/{x["orcid"]}"')
    return '\n'.join(lineas) + '\n'


def cmd_doi(a):
    org = a.org; zt = {'Authorization': f'Bearer {env("ZENODO_TOKEN")}'}
    apps = receptor_get(accion='para_doi')['apps']
    for ap in apps:
        c = str(ap['codigo'])
        try:
            with tempfile.TemporaryDirectory() as t:
                w = pathlib.Path(t) / 'w'
                git('clone', '-q', remoto(org, c), str(w))
                rv = lee_revision(w)
                if rv:
                    n = cuenta_revision(rv)
                    if n['pendiente'] or n['corregir']:
                        estado(c, 'Para revisar', nota=f'No se acuña el DOI: quedan {n["pendiente"] + n["corregir"]} contenidos sin revisar en el panel del profesorado')
                        print(f'{c}: quedan contenidos sin revisar, no se acuña el DOI'); continue
                html = (w / 'index.html').read_text()
                m = re.search(r'<title>([^<·|]+)', html); nombre = (m.group(1).strip() if m else c)
                ficha = {'responsable': {'nombre': ap.get('responsable'), 'orcid': ap.get('orcid'), 'coautores': ap.get('coautores') or []}}
                au = autores(ficha)
                (w / 'index.html').write_text(html.replace('const EN_REVISION = true;', 'const EN_REVISION = false;').replace(NOINDEX, ''))
                git('-c', 'user.name=Fábrica CampusIA UNPHU', '-c', 'user.email=fabrica@users.noreply.github.com', 'commit', '-qam', 'Revisada por el responsable: se quita el aviso de revisión', cwd=w)
                git('push', '-q', 'origin', 'HEAD:main', cwd=w)
                zipb = shutil.make_archive(str(pathlib.Path(t) / c), 'zip', w)
                dep = http('POST', f'{ZENODO_URL}/api/deposit/depositions', json.dumps({}).encode(), {**zt, 'Content-Type': 'application/json'})
                with open(zipb, 'rb') as f:
                    http('PUT', f'{dep["links"]["bucket"]}/{c}-v1.0.0.zip', f.read(), {**zt, 'Content-Type': 'application/octet-stream'})
                meta = {'metadata': {
                    'upload_type': 'software', 'title': f'{nombre}: app de la asignatura {c} {ap.get("asignatura", "")}'.strip(),
                    'creators': [{'name': x['name'], 'affiliation': x['affiliation'], **({'orcid': x['orcid']} if x.get('orcid') else {})} for x in au],
                    'description': f'<p>App de un solo HTML (español, inglés y portugués) para la asignatura {c} {ap.get("asignatura", "")} ({ap.get("titulacion", "")}), '
                                   f'generada con forja-app-builder a partir de la ficha de rediseño con IA de su responsable (RediseñIA, programa CampusIA UNPHU) y revisada por él. '
                                   f'Uso: <a href="{ap["url"]}">{ap["url"]}</a></p>',
                    'license': 'MIT', 'version': '1.0.0', 'keywords': CFG['palabras_clave'],
                    'related_identifiers': [{'identifier': f'https://github.com/{org}/{c}', 'relation': 'isSupplementTo', 'scheme': 'url'}]}}
                http('PUT', f'{ZENODO_URL}/api/deposit/depositions/{dep["id"]}', json.dumps(meta).encode(), {**zt, 'Content-Type': 'application/json'})
                pub = http('POST', f'{ZENODO_URL}/api/deposit/depositions/{dep["id"]}/actions/publish', None, zt)
                doi = pub.get('conceptdoi') or pub.get('doi')
                if not doi:
                    raise Fallo('Zenodo no devolvió DOI')
                (w / 'CITATION.cff').write_text(cff(nombre, au, doi, f'https://github.com/{org}/{c}', '1.0.0'))
                rd = (w / 'README.md').read_text()
                if doi not in rd:
                    (w / 'README.md').write_text(f'[![DOI](https://zenodo.org/badge/DOI/{doi}.svg)](https://doi.org/{doi})\n\n' + rd)
                git('add', '-A', cwd=w)
                git('-c', 'user.name=Fábrica CampusIA UNPHU', '-c', 'user.email=fabrica@users.noreply.github.com', 'commit', '-qm', f'DOI {doi}', cwd=w)
                git('push', '-q', 'origin', 'HEAD:main', cwd=w)
            estado(c, 'Publicada con DOI', doi=doi)
            print(f'{c}: DOI {doi}')
        except Fallo as e:
            print(f'{c}: ERROR {e}', file=sys.stderr)
            estado(c, 'Error', nota=f'DOI: {e}'[:400])


def cmd_estado(a):
    estado(a.codigo, a.estado, repo=a.repo, url=a.url, nota=a.nota, doi=a.doi)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = ap.add_subparsers(dest='orden', required=True)
    p = s.add_parser('cola'); p.add_argument('--max', type=int); p.set_defaults(f=cmd_cola)
    p = s.add_parser('prepara'); p.add_argument('--codigo', required=True); p.add_argument('--dir', required=True)
    p.add_argument('--node-modules', default='/tmp/nm/node_modules'); p.add_argument('--sin-estado', action='store_true'); p.set_defaults(f=cmd_prepara)
    p = s.add_parser('comprueba'); p.add_argument('--codigo', required=True); p.add_argument('--dir', required=True); p.add_argument('--org', required=True)
    p.add_argument('--entrada', required=True); p.set_defaults(f=cmd_comprueba)
    p = s.add_parser('publica'); p.add_argument('--codigo', required=True); p.add_argument('--dir', required=True); p.add_argument('--org', required=True)
    p.add_argument('--entrada'); p.add_argument('--sin-estado', action='store_true'); p.set_defaults(f=cmd_publica)
    p = s.add_parser('estado'); p.add_argument('--codigo', required=True); p.add_argument('--estado', required=True)
    for k in ('repo', 'url', 'nota', 'doi'):
        p.add_argument('--' + k)
    p.set_defaults(f=cmd_estado)
    p = s.add_parser('doi'); p.add_argument('--org', required=True); p.set_defaults(f=cmd_doi)
    p = s.add_parser('minimos'); p.add_argument('--dir', required=True); p.add_argument('--entrada', required=True); p.set_defaults(f=cmd_minimos)
    p = s.add_parser('revisiones'); p.set_defaults(f=cmd_revisiones)
    p = s.add_parser('revision'); p.add_argument('--codigo', required=True); p.add_argument('--dir', required=True); p.add_argument('--org', required=True)
    p.add_argument('--node-modules', default='/tmp/nm/node_modules'); p.set_defaults(f=cmd_revision)
    p = s.add_parser('cierra-revision'); p.add_argument('--codigo', required=True); p.add_argument('--dir', required=True); p.set_defaults(f=cmd_cierra_revision)
    a = ap.parse_args()
    try:
        a.f(a)
    except Fallo as e:
        print(f'ERROR: {e}', file=sys.stderr); sys.exit(1)


if __name__ == '__main__':
    main()
