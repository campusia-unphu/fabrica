#!/usr/bin/env python3
"""Valida identificadores ORCID (formato e dígito de control ISO 7064 mod 11-2).

Uso:   python3 validate_orcid.py 0000-0002-5519-4573 [otros…]
       python3 validate_orcid.py https://orcid.org/0000-0002-5519-4573
Código de salida 0 si todos son válidos.  Un ORCID bien formado puede no existir: confirma con la persona o en orcid.org.
"""
import re, sys

def normaliza(o: str) -> str:
    """Acepta URL o texto y devuelve 0000-0000-0000-000X (mayúscula)."""
    o = o.strip().replace('https://orcid.org/', '').replace('http://orcid.org/', '').strip('/ ')
    d = re.sub(r'[\s-]', '', o).upper()
    return '-'.join(d[i:i+4] for i in range(0, 16, 4)) if len(d) == 16 else o

def valido(o: str) -> bool:
    o = normaliza(o)
    if not re.fullmatch(r'\d{4}-\d{4}-\d{4}-\d{3}[\dX]', o):
        return False
    d = o.replace('-', ''); t = 0
    for c in d[:-1]:
        t = (t + int(c)) * 2
    r = (12 - t % 11) % 11
    return d[-1] == ('X' if r == 10 else str(r))

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(2)
    ok = True
    for a in sys.argv[1:]:
        v = valido(a); ok &= v
        print(f"{normaliza(a)}  {'✓ válido' if v else '✕ NO válido (formato o dígito de control)'}")
    sys.exit(0 if ok else 1)
