#!/usr/bin/env python3
"""Quita la IA local (WebLLM, Ollama, LM Studio…) de una app Forja que se generó con la versión intermedia del skill que la incluía.

  python3 remove_local_ai.py --project ./miapp [--dry-run]

Deja la app con los tres proveedores en la nube (OpenAI, Gemini, Claude). Copia de seguridad en <proyecto>/.forja-antes-de-quitar-local/.
Restaura forja/js/20-providers.js, 60-nav.js, build.py y tests/forja_test.py desde el skill, borra forja/js/67-local.js y tests/local_test.py,
revierte el parche de pideEnvio en src/*.js, quita «local_ai»/«local_model» de app.json, reconstruye y comprueba la sintaxis."""
import argparse, json, pathlib, re, shutil, subprocess, sys
SKILL = pathlib.Path(__file__).resolve().parent.parent

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--project', required=True); ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args(); P = pathlib.Path(a.project)
    if not (P/'app.json').exists() or not (P/'forja'/'js').is_dir(): sys.exit('✕ No parece un proyecto Forja (faltan app.json y forja/js)')
    restaurar = [('forja/js/20-providers.js', SKILL/'assets/js/20-providers.js'), ('forja/js/60-nav.js', SKILL/'assets/js/60-nav.js'), ('build.py', SKILL/'assets/scaffold/build.py'), ('tests/forja_test.py', SKILL/'scripts/forja_test.py')]
    borrar = ['forja/js/67-local.js', 'tests/local_test.py']
    hay = (P/'forja/js/67-local.js').exists() or 'esLocal' in (P/'forja/js/20-providers.js').read_text(encoding='utf-8')
    if not hay: sys.exit('· Esta app no tiene IA local: no hay nada que quitar')
    for rel, _ in restaurar: print('  ~', rel)
    for rel in borrar:
        if (P/rel).exists(): print('  -', rel)
    if a.dry_run: print('\n(ensayo: no se ha cambiado nada)'); return
    bak = P/'.forja-antes-de-quitar-local'
    for rel, src in restaurar:
        d = P/rel
        if d.exists(): (bak/rel).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(d, bak/rel)
        d.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(src, d)
    for rel in borrar:
        d = P/rel
        if d.exists(): (bak/rel).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(d, bak/rel); d.unlink()
    for f in sorted((P/'src').glob('*.js')):
        tx = f.read_text(encoding='utf-8'); n = re.sub(r'if \(ENVIO_OK \|\| esLocal\(\)\) return Promise\.resolve\(true\);[^\n]*', 'if (ENVIO_OK) return Promise.resolve(true);', tx)
        if n != tx: (bak/'src').mkdir(parents=True, exist_ok=True); shutil.copy2(f, bak/'src'/f.name); f.write_text(n, encoding='utf-8'); print(f'  ~ src/{f.name}: pideEnvio como antes')
    cfg = json.loads((P/'app.json').read_text(encoding='utf-8'))
    if cfg.pop('local_ai', None) is not None or cfg.pop('local_model', None) is not None:
        cfg.pop('local_model', None); (P/'app.json').write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding='utf-8')
    r = subprocess.run([sys.executable, 'build.py'], cwd=P, capture_output=True, text=True); print(r.stdout.strip() or r.stderr.strip()[-400:])
    if r.returncode: sys.exit('✕ La reconstrucción falló; copia de seguridad en ' + str(bak))
    n = subprocess.run(['node', '--check', 'all.js'], cwd=P, capture_output=True, text=True)
    if n.returncode: sys.exit('✕ Error de sintaxis:\n' + n.stderr[:500])
    resto = [f.name for f in (P/'src').glob('*.js') if re.search(r'\b(esLocal|modKey|llmLocal|pintaLocal)\b', f.read_text(encoding='utf-8'))]
    for v in resto: print(f'! src/{v} todavía menciona funciones de la IA local: revísalo a mano')
    print('✓ IA local quitada. Prueba:  cd', P, '&& python3 tests/smoke_test.py')

if __name__ == '__main__': main()
