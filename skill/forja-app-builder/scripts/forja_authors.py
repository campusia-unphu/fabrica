"""Autores con ORCID: separación nombre/apellidos, formato Zenodo, bloque CITATION.cff y texto de LICENSE.
Compartido por new_app.py, publish_app.py y zenodo_new_version.py."""
import re, datetime, textwrap
from validate_orcid import valido, normaliza

def split_name(a):
    """→ (given, family). Usa a['given']/a['family'] si existen; si no, regla española: con 3+ palabras los dos últimos son apellidos.
    Revisa siempre el resultado con la persona (nombres compuestos, apellidos con «de»…) y fija given/family en app.json si dudas."""
    if a.get('given') and a.get('family'): return a['given'].strip(), a['family'].strip()
    w = a['name'].split()
    if len(w) <= 1: return '', a['name']
    k = 2 if len(w) >= 3 else 1
    return ' '.join(w[:-k]), ' '.join(w[-k:])

def zenodo_creator(a):
    g, f = split_name(a); c = {'name': f'{f}, {g}' if g else f}
    if a.get('affiliation'): c['affiliation'] = a['affiliation']
    if a.get('orcid'): c['orcid'] = normaliza(a['orcid'])
    return c

def cff_authors(authors):
    out = ['authors:']
    for a in authors:
        g, f = split_name(a); out.append(f'  - family-names: "{f}"'); out.append(f'    given-names: "{g}"')
        if a.get('affiliation'): out.append(f'    affiliation: "{a["affiliation"]}"')
        if a.get('orcid'): out.append(f'    orcid: "https://orcid.org/{normaliza(a["orcid"])}"')
    return '\n'.join(out)

def cff_text(cfg, version, concept_doi=None, fecha=None, repo_owner='fborrasumh'):
    fecha = fecha or datetime.date.today().isoformat()
    lines = ['cff-version: 1.2.0', 'message: "Si usas este software, cítalo con estos metadatos."', f'title: "{cfg["name"]}"', 'type: software', cff_authors(cfg['authors'])]
    if concept_doi: lines.append(f'doi: "{concept_doi}"')
    lines += [f'version: "{version}"', f'date-released: "{fecha}"', f'url: "https://{repo_owner}.github.io/{cfg["slug"]}/"', f'repository-code: "https://github.com/{repo_owner}/{cfg["slug"]}"', 'license: MIT']
    return '\n'.join(lines) + '\n'

def mit_license(authors, year=None):
    year = year or datetime.date.today().year
    nombres = [a['name'] for a in authors]
    holder = nombres[0] if len(nombres) == 1 else ', '.join(nombres[:-1]) + ' y ' + nombres[-1]
    return textwrap.dedent(f'''\
        MIT License

        Copyright (c) {year} {holder}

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
        ''')

def valida_autores(authors, estricto=True):
    """Devuelve (errores, avisos)."""
    err, av = [], []
    if not authors: err.append('Hace falta al menos un autor')
    for a in authors:
        if not a.get('name'): err.append('Un autor no tiene nombre'); continue
        if a.get('orcid'):
            if not valido(a['orcid']): err.append(f"ORCID no válido para {a['name']}: {a['orcid']}")
        else: av.append(f"{a['name']} no tiene ORCID (se publicará sin él; se puede añadir luego)")
        if not a.get('affiliation'): av.append(f"{a['name']} no tiene afiliación (no la inventes: pregúntala)")
        g, f = split_name(a); av.append(f"Nombre de {a['name']} → nombre «{g}» · apellidos «{f}» (confirma; fija given/family si no es así)")
    return err, av

SECRETOS = [(r'sk-(?:proj-)?[A-Za-z0-9_-]{20,}', 'clave de OpenAI'), (r'AIza[A-Za-z0-9_-]{30,}', 'clave de Google'), (r'sk-ant-[A-Za-z0-9_-]{20,}', 'clave de Anthropic'),
            (r'gh[pousr]_[A-Za-z0-9]{30,}', 'token de GitHub'), (r'github_pat_[A-Za-z0-9_]{30,}', 'token de GitHub'), (r'\b[A-Za-z0-9]{60}\b(?=.*zenodo)', 'posible token de Zenodo')]
def busca_secretos(texto):
    return [d for rx, d in SECRETOS if re.search(rx, texto)]
