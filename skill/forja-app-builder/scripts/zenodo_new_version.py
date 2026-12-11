#!/usr/bin/env python3
"""Publica una NUEVA VERSIÓN de una app ya publicada: sube los ficheros cambiados al repo, regenera CITATION.cff y crea la
versión en Zenodo con el ZIP actualizado (el DOI de concepto no cambia).  Úsalo al añadir un autor, su ORCID o cambiar la app.

  python3 zenodo_new_version.py --project ./miapp --version 1.0.1 --nota "Se incorpora el ORCID de …" \\
        [--index ./miapp/index.html] [--readme ./miapp/README.md] [--env-file tokens.sh] [--dry-run]

--project   carpeta con app.json (slug y autores ACTUALIZADOS: con el nuevo autor / ORCID)
--version   nueva versión (1.0.1, 1.1.0…)
--index/--readme  ficheros nuevos que subir al repo (opcionales)
Si solo cambia un metadato (p. ej. la afiliación), valora editar el registro en vez de crear versión: ver references/publishing.md."""
import argparse, base64, json, os, pathlib, re, subprocess, sys, tempfile, time, io, zipfile
import requests
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
from forja_authors import zenodo_creator, cff_text, valida_autores, busca_secretos
from publish_app import lee_env, die
GH = 'https://api.github.com'; Z = 'https://zenodo.org/api'

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--project', required=True); ap.add_argument('--version', required=True); ap.add_argument('--nota', required=True)
    ap.add_argument('--index'); ap.add_argument('--readme'); ap.add_argument('--env-file'); ap.add_argument('--owner', default='fborrasumh'); ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args(); lee_env(a.env_file)
    cfg = json.loads((pathlib.Path(a.project)/'app.json').read_text(encoding='utf-8')); slug = cfg['slug']
    err, av = valida_autores(cfg['authors'])
    if err: die('; '.join(err))
    for m in av: print('!', m)
    gh, zt = os.environ.get('GITHUB_TOKEN'), os.environ.get('ZENODO_TOKEN')
    if not gh or not zt: die('Faltan GITHUB_TOKEN y/o ZENODO_TOKEN')
    for f in (a.index, a.readme):
        if f and busca_secretos(pathlib.Path(f).read_text(encoding='utf-8')): die(f'{f} contiene una clave o token')
    H = {'Authorization': 'Bearer ' + gh, 'Accept': 'application/vnd.github+json'}; ZH = {'Authorization': 'Bearer ' + zt}; U = f'{GH}/repos/{a.owner}/{slug}'
    if requests.get(U, headers=H).status_code != 200: die(f'No existe {a.owner}/{slug}: para una app nueva usa publish_app.py')
    # registro actual: el último de la cadena de versiones
    cat = requests.get(f'{U}/contents/CITATION.cff', headers=H).json(); cff_old = base64.b64decode(cat['content']).decode()
    m = re.search(r'doi:\s*"(10\.5281/zenodo\.(\d+))"', cff_old)
    if not m: die('CITATION.cff no tiene el DOI de concepto')
    conc_doi, conc_id = m.group(1), m.group(2)
    latest = requests.get(f'{Z}/records/{conc_id}/versions/latest', allow_redirects=True).json(); rec_id = latest['id']
    dep = requests.get(f'{Z}/deposit/depositions/{rec_id}', headers=ZH).json(); md = dep['metadata']
    cr = [zenodo_creator(x) for x in cfg['authors']]
    print(f"Versión actual {md['version']} → nueva {a.version}\nAutores actuales: {[(c['name'], c.get('orcid')) for c in md['creators']]}\nAutores nuevos:   {[(c['name'], c.get('orcid')) for c in cr]}")
    if a.dry_run: print('✓ Dry-run: no se ha cambiado nada.'); return
    def put(path, content, msg):
        b = content if isinstance(content, bytes) else content.encode(); r0 = requests.get(f'{U}/contents/{path}', headers=H)
        x = requests.put(f'{U}/contents/{path}', headers=H, json={'message': msg, 'content': base64.b64encode(b).decode(), 'sha': r0.json()['sha'], 'branch': 'main'})
        if x.status_code != 200: die(f'No se pudo subir {path}: {x.status_code}')
    cff = cff_text(cfg, a.version, conc_doi, repo_owner=a.owner)
    d = pathlib.Path(tempfile.mkdtemp())/'CITATION.cff'; d.write_text(cff); v = subprocess.run(['cffconvert', '--validate', '-i', str(d)], capture_output=True, text=True)
    if v.returncode and 'valid' not in v.stdout + v.stderr and 'No such file' not in v.stderr and 'not found' not in v.stderr.lower(): die('CITATION.cff no es válido: ' + (v.stdout + v.stderr)[:200])
    if a.index: put('index.html', pathlib.Path(a.index).read_bytes(), f'Versión {a.version}')
    if a.readme: put('README.md', pathlib.Path(a.readme).read_text(encoding='utf-8'), f'README: versión {a.version}')
    put('CITATION.cff', cff, f'CITATION.cff: versión {a.version}')
    nv = requests.post(f'{Z}/deposit/depositions/{rec_id}/actions/newversion', headers=ZH).json(); draft = nv['links']['latest_draft']; did = int(draft.rstrip('/').split('/')[-1])
    try:
        dd = requests.get(draft, headers=ZH).json()
        for f in dd.get('files', []): requests.delete(f"{Z}/deposit/depositions/{did}/files/{f['id']}", headers=ZH)
        time.sleep(3); zb = requests.get(f'https://codeload.github.com/{a.owner}/{slug}/zip/refs/heads/main', timeout=120).content
        if zb[:2] != b'PK': raise RuntimeError('No se pudo descargar el ZIP del repo')
        requests.put(dd['links']['bucket'] + f'/{slug}-main.zip', data=zb, headers={**ZH, 'Content-Type': 'application/octet-stream'}, timeout=300).raise_for_status()
        new = {k: md[k] for k in ('title', 'access_right', 'license', 'upload_type', 'language', 'related_identifiers', 'keywords') if k in md}
        new.update({'creators': cr, 'version': a.version, 'publication_date': time.strftime('%Y-%m-%d'), 'description': md['description'] + f'<p><strong>Novedades de la versión {a.version}</strong></p><ul><li>{a.nota}</li></ul>', 'notes': f'Versión {a.version}: {a.nota} El DOI de concepto apunta siempre a la última versión.'})
        r = requests.put(f'{Z}/deposit/depositions/{did}', headers=ZH, json={'metadata': new}); r.raise_for_status()
        pub = requests.post(f'{Z}/deposit/depositions/{did}/actions/publish', headers=ZH); pub.raise_for_status(); pub = pub.json()
    except Exception as e:
        requests.delete(f'{Z}/deposit/depositions/{did}', headers=ZH); die(f'Falló la publicación en Zenodo (borrador eliminado): {e}')
    rec = requests.get(f"{Z}/records/{pub['id']}").json()['metadata']
    print(f"✓ Publicada la {rec['version']}: DOI de versión {pub['doi']} · concepto {pub.get('conceptdoi')}")
    for c in rec['creators']: print('  autor:', c['name'], '|', c.get('orcid'), '|', c.get('affiliation'))
    zf = zipfile.ZipFile(io.BytesIO(zb)); print('  ZIP archivado:', sorted(zf.namelist()))
    dd2 = requests.get(f'{Z}/deposit/depositions', headers=ZH, params={'size': 50}).json(); print('  borradores huérfanos:', [x['id'] for x in dd2 if not x.get('submitted')])
    print('\n⚠ Recuerda revocar los tokens de GitHub y Zenodo si se han compartido en una conversación.')

if __name__ == '__main__':
    main()
