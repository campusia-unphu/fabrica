#!/usr/bin/env python3
"""Crea el proyecto de una app Forja a partir de un app.json y la monta.

  python3 new_app.py --config app.json --out ./miapp

Genera:  miapp/{app.json, build.py, README.md, forja/, src/, tests/, index.html}
Autores: valida cada ORCID (formato + dígito de control) y genera las tarjetas de la portada, la etiqueta meta,
         el pie y la sección de autoría del README.  Un autor sin ORCID se admite (orcid: null) con un aviso.
"""
import argparse, json, re, shutil, subprocess, sys, html, pathlib
HERE = pathlib.Path(__file__).resolve().parent
SKILL = HERE.parent
sys.path.insert(0, str(HERE))
from validate_orcid import valido, normaliza
from forja_authors import split_name

IDIOMAS = {'es': 'español (por defecto)', 'ca': 'catalán', 'eu': 'euskera', 'gl': 'gallego', 'en': 'inglés', 'pt': 'portugués'}
COLORES = ['#E4572E', '#0E8C7A', '#1F6FB2', '#C98200', '#6B4FD8']

def err(m): print('✕', m); sys.exit(1)

def inicial(nombre):
    p = [w for w in re.split(r'\s+', nombre.strip()) if w[0:1].isalpha()]
    return (p[0][0] + (p[1][0] if len(p) > 1 else p[0][1:2])).upper() if p else '?'

def carga(cfg_path):
    cfg = json.loads(pathlib.Path(cfg_path).read_text(encoding='utf-8'))
    for k in ('slug', 'name', 'authors'):
        if not cfg.get(k): err(f'Falta «{k}» en app.json')
    if not re.fullmatch(r'[a-z0-9][a-z0-9_-]{1,38}', cfg['slug']): err('«slug»: solo minúsculas, números, guiones y guiones bajos (será el nombre del repo y de la URL)')
    if not cfg['authors']: err('Hace falta al menos un autor')
    cfg.setdefault('langs', ['es', 'en', 'pt'])
    if cfg['langs'][0] != 'es' or not set(cfg['langs']) <= set(IDIOMAS): err('«langs»: el español va primero (idioma de origen y por defecto) y los admitidos son es, ca, eu, gl, en y pt. Por defecto: ["es","en","pt"]; con lenguas cooficiales: ["es","ca","eu","gl","en","pt"]')
    for l in cfg['langs'][1:]:
        tr = (cfg.get('i18n') or {}).get(l) or {}
        falta = [k for k in ('eyebrow', 'h1', 'lede') if not str(tr.get(k, '')).strip()]
        if falta: err(f'Faltan traducciones de la portada al idioma «{l}» en app.json → i18n.{l}: {", ".join(falta)}. Tradúcelas (eyebrow, h1 con *énfasis*, lede y, si quieres, title); la app no sale con huecos.')
    avisos = []
    for a in cfg['authors']:
        if not a.get('name'): err('Todo autor necesita «name»')
        o = a.get('orcid')
        if o:
            if not valido(o): err(f"ORCID no válido para {a['name']}: {o} (formato o dígito de control). Pídele a la persona que lo confirme.")
            a['orcid'] = normaliza(o)
        else:
            avisos.append(f"{a['name']} no tiene ORCID: se publicará sin él y se podrá añadir después.")
        if not a.get('affiliation'): avisos.append(f"{a['name']} no tiene afiliación: no la inventes, pregúntala.")
    return cfg, avisos

def autores_html(cfg):
    A = cfg['authors']; cap = 'Realizada por' if len(A) == 1 else 'Realizada entre'
    tarjetas = []
    for i, a in enumerate(A):
        orcid = f'<a class="fa-orcid" href="https://orcid.org/{a["orcid"]}" target="_blank" rel="noopener">ORCID {a["orcid"]}</a>' if a.get('orcid') else ''
        afil = f'<small>{html.escape(a.get("affiliation", ""))}</small>' if a.get('affiliation') else ''
        tarjetas.append(f'<div class="fa-autor"><span class="fa-av" style="--c:{COLORES[i % 5]}">{html.escape(a.get("initials") or inicial(a["name"]))}</span><div><b>{html.escape(a["name"])}</b>{afil}{orcid}</div></div>')
    idea = f'<p class="fa-idea">{html.escape(cfg["idea_credit"])}</p>' if cfg.get('idea_credit') else ''
    return f'    <div class="fa-autores"><span class="fa-autores-cap" data-i18n="{cap}">{cap}</span>\n      ' + '<span class="fa-x">×</span>\n      '.join(tarjetas) + f'\n      {idea}</div>'

def listar(nombres):
    return nombres[0] if len(nombres) == 1 else ', '.join(nombres[:-1]) + ' y ' + nombres[-1]

def rellena(texto, cfg):
    name = cfg['name']; brand = f'{html.escape(name[:-2])}<em>IA</em>' if name.endswith('IA') else html.escape(name)
    h1 = html.escape(cfg.get('h1', name)); h1 = re.sub(r'\*(.+?)\*', r'<em>\1</em>', h1)
    afils = []
    for a in cfg['authors']:
        if a.get('affiliation') and a['affiliation'] not in afils: afils.append(a['affiliation'])
    rep = {'{{NAME}}': html.escape(name), '{{BRAND_HTML}}': brand, '{{LOGO_ICON}}': cfg.get('logo_icon', 'bulb'),
           '{{EYEBROW}}': html.escape(cfg.get('eyebrow', cfg.get('tagline', ''))), '{{H1_HTML}}': h1, '{{LEDE}}': html.escape(cfg.get('lede', '')),
           '{{AUTHORS_HTML}}': autores_html(cfg),
           '{{FOOTER_AUTHORS}}': ' · '.join(a['name'] for a in cfg['authors']) + (' · ' + '; '.join(afils) if afils else '')}
    for k, v in rep.items(): texto = texto.replace(k, v)
    if len(cfg.get('langs', ['es'])) < 2: texto = re.sub(r'<!--LANG-->.*?<!--/LANG-->', '', texto, flags=re.S)
    else: texto = texto.replace('<!--LANG-->', '').replace('<!--/LANG-->', '')
    if not cfg.get('ia', True): texto = re.sub(r'<!--IA-->.*?<!--/IA-->', '', texto, flags=re.S)
    else: texto = texto.replace('<!--IA-->', '').replace('<!--/IA-->', '')
    return texto

def i18n_js(cfg, plantilla):
    """src/i18n.js con la portada traducida (app.json → i18n.<lang>.{eyebrow,h1,lede,title}). El h1 admite *énfasis*."""
    def v(l, k):
        x = str(((cfg.get('i18n') or {}).get(l) or {}).get(k, '')); x = html.escape(x, quote=False)
        if k == 'h1': x = re.sub(r'\*(.+?)\*', r'<em>\1</em>', x)
        return json.dumps(x, ensure_ascii=False)
    for l in ('en', 'pt'):
        U = l.upper(); tr = (cfg.get('i18n') or {}).get(l) or {}
        tit = tr.get('title') or (cfg['name'] + (' · ' + tr['tagline'] if tr.get('tagline') else ''))
        for k in ('eyebrow', 'h1', 'lede'): plantilla = plantilla.replace('{{%s_%s}}' % (k.upper(), U), v(l, k))
        plantilla = plantilla.replace('{{TITLE_%s}}' % U, json.dumps(tit, ensure_ascii=False))
    # lenguas cooficiales (opcionales): solo la portada; el resto de textos de la app los traduces tú (i18nFaltan() te dice cuáles faltan)
    extra = ''
    for l in [x for x in cfg.get('langs', []) if x in ('ca', 'eu', 'gl')]:
        tr = (cfg.get('i18n') or {}).get(l) or {}
        tit = tr.get('title') or cfg['name']
        extra += f",\n  {l}: {{\n    'title': {json.dumps(tit, ensure_ascii=False)}, 'hero.eyebrow': {v(l, 'eyebrow')}, 'hero.h1': {v(l, 'h1')}, 'hero.lede': {v(l, 'lede')}\n  }}"
    if extra: plantilla = plantilla[:plantilla.rstrip().rfind('}')].rstrip() + extra + '\n};\n'
    return plantilla

def readme(cfg):
    A = cfg['authors']
    cita_aut = ' y '.join(f"{split_name(a)[1]}, {split_name(a)[0][:1]}." for a in A)
    orcids = ' · '.join(f"{a['name']} [{a['orcid']}](https://orcid.org/{a['orcid']})" for a in A if a.get('orcid'))
    return f'''# {cfg['name']}

{cfg.get('tagline', '')}. Aplicación web de un solo fichero.

**Usar la app:** https://fborrasumh.github.io/{cfg['slug']}/

**Idiomas:** {', '.join(IDIOMAS[l] for l in cfg.get('langs', ['es']))}; selector en la barra superior (o `?lang=en` / `?lang=pt` en la URL).

## Qué hace

- (describe aquí cada función real de la app, en frases verificables)

## Cómo se usa la IA

Con la propia clave de OpenAI, Google Gemini o Anthropic Claude. La clave se guarda solo en el navegador. No hace falta servidor.

## Privacidad

(qué se guarda en el navegador y qué sale hacia el proveedor de IA, y con qué protecciones)

## Límites

(qué no hace, dónde puede equivocarse y qué debe revisar siempre la persona)

## Autoría

{listar([a['name'] + (' (' + a['affiliation'] + ')' if a.get('affiliation') else '') for a in A])}.
{(chr(10) + cfg['idea_credit']) if cfg.get('idea_credit') else ''}

{('ORCID: ' + orcids) if orcids else ''}

## Cómo citar

{cita_aut} (2026). *{cfg['name']}* (v1.0.0) [Software]. (DOI en trámite)

## Licencia

MIT. Véase [LICENSE](LICENSE).
'''

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--config', required=True); ap.add_argument('--out', required=True); ap.add_argument('--force', action='store_true')
    a = ap.parse_args()
    cfg, avisos = carga(a.config)
    out = pathlib.Path(a.out)
    if out.exists() and any(out.iterdir()) and not a.force: err(f'{out} ya existe y no está vacío (usa --force para sobrescribir)')
    (out/'src').mkdir(parents=True, exist_ok=True); (out/'tests').mkdir(exist_ok=True)
    shutil.copytree(SKILL/'assets'/'js', out/'forja'/'js', dirs_exist_ok=True)
    for f in ('forja-base.css', 'head-links.html', 'icons.svg'): shutil.copy(SKILL/'assets'/f, out/'forja'/f)
    sc = SKILL/'assets'/'scaffold'
    (out/'src'/'body.html').write_text(rellena((sc/'body.html').read_text(encoding='utf-8'), cfg), encoding='utf-8')
    for f in ('app.css', 'app.js'): shutil.copy(sc/f, out/'src'/f)
    shutil.copy(sc/'build.py', out/'build.py')
    (out/'src'/'i18n.js').write_text(i18n_js(cfg, (sc/'i18n.js').read_text(encoding='utf-8')), encoding='utf-8')
    shutil.copy(HERE/'forja_test.py', out/'tests'/'forja_test.py')
    shutil.copy(sc/'smoke_test.py', out/'tests'/'smoke_test.py')
    (out/'app.json').write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding='utf-8')
    (out/'README.md').write_text(readme(cfg), encoding='utf-8')
    r = subprocess.run([sys.executable, str(out/'build.py')], capture_output=True, text=True)
    print(r.stdout.strip() or r.stderr.strip()[-300:])
    if r.returncode:
        if cfg.get('app_js'): print('· El montaje aún no es posible porque faltan tus ficheros de «app_js» en src/. Créalos y ejecuta «python3 build.py».')
        else: sys.exit(1)
    for m in avisos: print('!', m)
    print(f'✓ Proyecto en {out}  →  edita src/ (body.html, app.css, app.js) y ejecuta «python3 build.py»')

if __name__ == '__main__':
    main()
