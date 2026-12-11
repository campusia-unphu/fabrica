#!/usr/bin/env python3
"""Publica una app Forja: repo en GitHub + Pages + DOI de Zenodo (varios autores con ORCID) + ficha del catálogo.

  python3 publish_app.py --project ./miapp [--env-file tokens.sh] [--dry-run]

Requiere  GITHUB_TOKEN  y  ZENODO_TOKEN  (variables de entorno o --env-file con líneas «export NOMBRE=valor»).
Nunca imprime los tokens. Aborta si encuentra una clave de API o un token dentro de index.html o README.md.
Lee <project>/app.json (slug, name, authors, catalog{…}) y usa <project>/index.html y <project>/README.md.
Para repos que ya existen (nuevas versiones) usa zenodo_new_version.py.
"""
import argparse, base64, json, os, pathlib, re, subprocess, sys, tempfile, time
import requests
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from forja_authors import zenodo_creator, cff_authors, mit_license, valida_autores, busca_secretos
PLUGIN = '/mnt/skills/plugins/zenodo-app-publisher/scripts/publish_app.py'
GH = 'https://api.github.com'

def die(m): print('✕', m); sys.exit(1)

def lee_env(path):
    """Lee asignaciones NOMBRE=valor de un fichero (admite «export A=1 B=2» en una línea). No imprime nada."""
    if not path: return
    for l in pathlib.Path(path).read_text().splitlines():
        l = l.strip()
        if not l.startswith('export '): continue
        for m in re.finditer(r'([A-Z_][A-Z0-9_]*)=("[^"]*"|\'[^\']*\'|\S+)', l[7:]):
            os.environ.setdefault(m.group(1), m.group(2).strip('"\''))

def parchea_plugin(src, authors):
    """Copia del script del plugin con la lista completa de autores (el original solo admite uno)."""
    creators = [zenodo_creator(a) for a in authors]
    m = re.search(r'CREATOR\s*=\s*\{.*?\}\n', src, re.S)
    if not m or '"creators": [CREATOR],' not in src: die('El script del plugin ha cambiado y no se puede parchear (no encuentro CREATOR/creators). Actualiza forja_authors/publish_app.py.')
    src = src[:m.end()] + 'CREATORS = ' + json.dumps(creators, ensure_ascii=False) + '\n' + src[m.end():]
    src = src.replace('"creators": [CREATOR],', '"creators": CREATORS,')
    m = re.search(r'authors:\n(?:  - family-names:.*\n(?:    .*\n)*)', src)
    if not m: die('No encuentro el bloque «authors:» de CITATION.cff en el script del plugin.')
    return src[:m.start()] + cff_authors(authors) + '\n' + src[m.end():]

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--project', required=True); ap.add_argument('--env-file'); ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--owner', default='fborrasumh'); ap.add_argument('--plugin', default=PLUGIN)
    a = ap.parse_args(); lee_env(a.env_file)
    P = pathlib.Path(a.project); cfg = json.loads((P/'app.json').read_text(encoding='utf-8')); cat = cfg.get('catalog') or {}
    for k in ('cat', 'icon', 'sub_es', 'desc_es', 'sub_en', 'desc_en', 'tit_es', 'comp_es', 'tit_en', 'comp_en'):
        if not cat.get(k) or cat[k] in ('…', '...'): die(f'Falta catalog.{k} en app.json (la ficha del catálogo debe estar completa y real)')
    err, av = valida_autores(cfg['authors'])
    if err: die('; '.join(err))
    idx, rd = P/'index.html', P/'README.md'
    for f in (idx, rd):
        if not f.exists(): die(f'Falta {f}')
        s = busca_secretos(f.read_text(encoding='utf-8'))
        if s: die(f'{f.name} contiene {", ".join(s)}: elimínala antes de publicar (y revócala si se ha compartido).')
    if 'sin completar' in rd.read_text(encoding='utf-8') or '(describe aquí' in rd.read_text(encoding='utf-8'): die('El README aún tiene texto de plantilla: complétalo con funciones y límites reales.')
    for m in av: print('!', m)
    gh, zt = os.environ.get('GITHUB_TOKEN'), os.environ.get('ZENODO_TOKEN')
    if not gh or not zt: die('Faltan GITHUB_TOKEN y/o ZENODO_TOKEN (entorno o --env-file)')
    H = {'Authorization': 'Bearer ' + gh, 'Accept': 'application/vnd.github+json'}; slug = cfg['slug']; U = f'{GH}/repos/{a.owner}/{slug}'
    if requests.get(U, headers=H).status_code != 404: die(f'El repo {a.owner}/{slug} ya existe: para actualizarlo usa zenodo_new_version.py')
    ind = json.loads(json.dumps(cat)); plugin_src = pathlib.Path(a.plugin).read_text(encoding='utf-8')
    tmp = pathlib.Path(tempfile.mkdtemp())/'publish_multi.py'; tmp.write_text(parchea_plugin(plugin_src, cfg['authors']), encoding='utf-8')
    args = [sys.executable, str(tmp), '--repo', slug, '--cat', cat['cat'], '--title', cfg['name'], '--icon', cat['icon'], '--sub-es', cat['sub_es'], '--desc-es', cat['desc_es'], '--sub-en', cat['sub_en'], '--desc-en', cat['desc_en'],
            '--tit-es', cat['tit_es'], '--comp-es', cat['comp_es'], '--tit-en', cat['tit_en'], '--comp-en', cat['comp_en']]
    env = dict(os.environ, GITHUB_TOKEN=gh, ZENODO_TOKEN=zt)
    if a.dry_run:
        r = subprocess.run(args + ['--dry-run'], capture_output=True, text=True, env=env); print(r.stdout.strip()[-600:], r.stderr.strip()[-300:])
        print(f'✓ Dry-run correcto: {a.owner}/{slug} está libre, los autores son válidos y el script de DOI se parchea. No se ha tocado nada.'); return
    def put(path, content, msg):
        b = content if isinstance(content, bytes) else content.encode()
        r0 = requests.get(f'{U}/contents/{path}', headers=H); body = {'message': msg, 'content': base64.b64encode(b).decode(), 'branch': 'main'}
        if r0.status_code == 200: body['sha'] = r0.json()['sha']
        x = requests.put(f'{U}/contents/{path}', headers=H, json=body)
        if x.status_code not in (200, 201): die(f'No se pudo subir {path}: {x.status_code}')
    x = requests.post(f'{GH}/user/repos', headers=H, json={'name': slug, 'description': cat['sub_es'], 'homepage': f'https://{a.owner}.github.io/{slug}/', 'private': False, 'auto_init': True})
    if x.status_code != 201: die(f'No se pudo crear el repo: {x.status_code} {x.text[:160]}')
    time.sleep(2); print('✓ repo creado')
    put('index.html', idx.read_bytes(), f'{cfg["name"]} 1.0.0'); put('README.md', rd.read_text(encoding='utf-8'), 'README'); put('LICENSE', mit_license(cfg['authors']), 'Licencia MIT')
    print('✓ Pages:', requests.post(f'{U}/pages', headers=H, json={'source': {'branch': 'main', 'path': '/'}}).status_code)
    r = subprocess.run(args, capture_output=True, text=True, env=env); out = r.stdout + r.stderr; print(out.strip()[-700:])
    m = re.search(r'DOI de concepto:\s*(10\.\d+/zenodo\.\d+)\s+\(https://zenodo\.org/records/(\d+)\)', out)
    if r.returncode or not m: die('El script de DOI no terminó bien; revisa la salida de arriba (puede haber quedado un borrador en Zenodo).')
    doi, rec = m.group(1), m.group(2)
    # README con DOI e insignia
    f = requests.get(f'{U}/contents/README.md', headers=H).json(); t = base64.b64decode(f['content']).decode()
    t = t.replace('(DOI en trámite)', f'DOI: [{doi}](https://doi.org/{doi})')
    if 'zenodo.org/badge' not in t: t = re.sub(r'(\*\*Usar la app:\*\*[^\n]*\n)', r'\1\n[![DOI](https://zenodo.org/badge/DOI/%s.svg)](https://doi.org/%s)\n' % (doi, doi), t, count=1)
    requests.put(f'{U}/contents/README.md', headers=H, json={'message': 'README: DOI de Zenodo', 'content': base64.b64encode(t.encode()).decode(), 'sha': f['sha'], 'branch': 'main'})
    # verificación
    rep = {'doi_concepto': doi, 'registro': f'https://zenodo.org/records/{rec}', 'app': f'https://{a.owner}.github.io/{slug}/', 'repo': f'https://github.com/{a.owner}/{slug}'}
    z = requests.get(f'https://zenodo.org/api/records/{rec}').json(); mm = z['metadata']
    rep['zenodo_autores'] = [(c['name'], c.get('orcid'), c.get('affiliation')) for c in mm['creators']]; rep['licencia'] = mm['license']['id']; rep['ficheros'] = [x['key'] for x in z['files']]
    cffraw = base64.b64decode(requests.get(f'{U}/contents/CITATION.cff', headers=H).json()['content']).decode()
    d = pathlib.Path(tempfile.mkdtemp())/'CITATION.cff'; d.write_text(cffraw); v = subprocess.run(['cffconvert', '--validate', '-i', str(d)], capture_output=True, text=True)
    rep['cffconvert'] = (v.stdout + v.stderr).strip()[:80] if v.returncode == 0 or 'valid' in (v.stdout + v.stderr) else 'cffconvert no disponible o falló: ' + (v.stderr or v.stdout)[:80]
    dd = requests.get('https://zenodo.org/api/deposit/depositions', headers={'Authorization': 'Bearer ' + zt}, params={'size': 50}).json()
    rep['borradores_huerfanos'] = [x['id'] for x in dd if not x.get('submitted')]
    ia = base64.b64decode(requests.get(f'{GH}/repos/{a.owner}/ia/contents/index.html', headers=H).json()['content']).decode()
    rep['catalogo'] = bool(re.search(r'url:"https://%s\.github\.io/%s/"[^}]*doi:"%s"' % (a.owner, slug, re.escape(doi)), ia))
    for r_ in (slug, 'ia'):
        st = '?'
        for _ in range(14):
            st = requests.get(f'{GH}/repos/{a.owner}/{r_}/pages/builds/latest', headers=H).json().get('status')
            if st in ('built', 'errored'): break
            time.sleep(8)
        if st == 'errored': requests.post(f'{GH}/repos/{a.owner}/{r_}/pages/builds', headers=H); time.sleep(25); st = (requests.get(f'{GH}/repos/{a.owner}/{r_}/pages/builds/latest', headers=H).json().get('status') or '?') + ' (tras relanzar)'
        rep[f'pages_{r_}'] = st
    print(json.dumps(rep, ensure_ascii=False, indent=1)); print('\n⚠ Recuerda revocar los tokens de GitHub y Zenodo si se han compartido en una conversación.')

if __name__ == '__main__':
    main()
