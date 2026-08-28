# -*- coding: utf-8 -*-
"""Auditor de contraste que NO parte de una lista escrita a mano.

Construye el arbol del documento, resuelve la cascada (especificidad + orden), hereda el
color, busca el fondo pintado mas cercano hacia arriba, compone los rgba() sobre lo que
tienen debajo, y mide CADA elemento que lleva texto. Corre el documento dos veces, una
por tema, resolviendo los var() con los tokens de cada bloque.

La diferencia con enumerar pares a mano: aqui el universo lo declara el propio archivo,
asi que un componente nuevo entra al examen sin que nadie se acuerde de agregarlo.
"""
import io, re, sys, unicodedata
from html.parser import HTMLParser

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

RUTA = sys.argv[1] if len(sys.argv) > 1 else None
UMBRAL = float(sys.argv[2]) if len(sys.argv) > 2 else 4.5
S = io.open(RUTA, encoding="utf-8").read()
CSS = S[S.index("<style>") + 7:S.index("</style>")]

# ── tokens por tema ───────────────────────────────────────────────────────────────
def tokens(bloque):
    return dict(re.findall(r'--([a-z0-9-]+)\s*:\s*([^;}]+)', bloque))

raiz = CSS[CSS.index(":root{"):]
raiz = raiz[:raiz.index("}")]
CLARO = tokens(raiz)

def bloque_tras(pat):
    i = CSS.index(pat); j = CSS.index("{", CSS.index("{", i) + 1)
    return CSS[j:CSS.index("}", j)]

OSCURO = dict(CLARO); OSCURO.update(tokens(bloque_tras("@media (prefers-color-scheme:dark)")))
FORZADO = dict(CLARO); FORZADO.update(tokens(CSS[CSS.index(':root[data-theme="dark"]'):][:400]))

# ── color: parseo, composicion y contraste ────────────────────────────────────────
NOMBRES = {"white": (255, 255, 255), "black": (0, 0, 0), "transparent": None}

def resolver(v, tk, prof=0):
    if prof > 6 or v is None: return None
    v = v.strip()
    m = re.fullmatch(r'var\(\s*--([a-z0-9-]+)\s*(?:,([^)]*))?\)', v)
    if m:
        if m.group(1) in tk: return resolver(tk[m.group(1)], tk, prof + 1)
        return resolver(m.group(2), tk, prof + 1) if m.group(2) else None
    if v in NOMBRES: return NOMBRES[v]
    m = re.fullmatch(r'#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})', v)
    if m:
        h = m.group(1)
        if len(h) == 3: h = "".join(c * 2 for c in h)
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    m = re.fullmatch(r'rgba?\(([^)]*)\)', v)
    if m:
        p = [x.strip() for x in m.group(1).replace("/", ",").split(",")]
        try:
            r, g, b = (int(float(x)) for x in p[:3])
            a = float(p[3]) if len(p) > 3 else 1.0
            return (r, g, b, a)
        except ValueError:
            return None
    return None

def sobre(c, fondo):
    """Compone un color con alfa sobre el que tiene debajo."""
    if c is None: return fondo
    if len(c) == 3: return c
    r, g, b, a = c
    if a >= .999: return (r, g, b)
    fr, fg, fb = fondo[:3] if fondo else (255, 255, 255)
    return tuple(round(x * a + y * (1 - a)) for x, y in ((r, fr), (g, fg), (b, fb)))

def lum(c):
    def f(x):
        x /= 255
        return x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4
    return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2])

def ratio(a, b):
    la, lb = lum(a), lum(b); hi, lo = max(la, lb), min(la, lb)
    return (hi + .05) / (lo + .05)

# ── reglas CSS ────────────────────────────────────────────────────────────────────
CSS_PLANO = re.sub(r'/\*.*?\*/', '', CSS, flags=re.S)
CSS_PLANO = re.sub(r'@media[^{]*\{', '', CSS_PLANO)   # las media queries se evaluan aparte

REGLAS = []
for orden, m in enumerate(re.finditer(r'([^{}]+)\{([^{}]*)\}', CSS_PLANO)):
    sels, decls = m.group(1).strip(), m.group(2)
    if sels.startswith("@") or sels.startswith(":root"): continue
    d = {}
    for p in decls.split(";"):
        if ":" in p:
            k, _, v = p.partition(":")
            d[k.strip().lower()] = v.strip()
    # opacity tambien decide si un texto se lee: excluirla dejaba ciego al auditor
    if not ({"color", "background", "background-color", "fill",
             "opacity", "fill-opacity"} & set(d)): continue
    for sel in sels.split(","):
        sel = sel.strip()
        if not sel or "::" in sel: continue
        REGLAS.append((sel, d, orden))

def partes(sel):
    return [p for p in re.split(r'\s+|(?=>)', sel) if p and p != ">"]

def especificidad(sel):
    return (sel.count("#"), sel.count(".") + sel.count("[") + sel.count(":"),
            len(re.findall(r'(?:^|\s|\.|#)([a-z][a-z0-9-]*)', sel)))

def casa_simple(p, nodo):
    """Un compuesto tipo tag.clase[attr]:pseudo contra un nodo."""
    for at in re.findall(r'\[([a-zA-Z-]+)(?:[~^|$*]?=("?)([^\]"]*)\2)?\]', p):
        k, _, v = at
        if k not in nodo["attrs"]: return False
        if v and nodo["attrs"][k] != v: return False
    p = re.sub(r'\[[^\]]*\]', '', p)
    p = re.sub(r':(?:hover|focus|focus-visible|first-child|last-child|first-of-type|not\([^)]*\))', '', p)
    for c in re.findall(r'\.([a-zA-Z0-9_-]+)', p):
        if c not in nodo["clases"]: return False
    for i in re.findall(r'#([a-zA-Z0-9_-]+)', p):
        if nodo["attrs"].get("id") != i: return False
    t = re.match(r'^([a-zA-Z][a-zA-Z0-9]*)', p)
    if t and t.group(1) != nodo["tag"] and t.group(1) != "*": return False
    return True

def casa(sel, cadena):
    """cadena = [raiz, ..., nodo]. Descendientes, sin distinguir hijo directo."""
    ps = partes(sel)
    if not casa_simple(ps[-1], cadena[-1]): return False
    i = len(cadena) - 2
    for p in reversed(ps[:-1]):
        while i >= 0 and not casa_simple(p, cadena[i]): i -= 1
        if i < 0: return False
        i -= 1
    return True

# ── arbol del documento ───────────────────────────────────────────────────────────
class Arbol(HTMLParser):
    VOID = {'br','hr','img','input','meta','link','path','rect','line','circle','ellipse',
            'polyline','polygon','use','stop','area','source','col'}
    OMITIR = {'style','script','title','defs','marker'}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.raiz = {"tag": "body", "clases": set(), "attrs": {}, "hijos": [], "padre": None, "texto": ""}
        self.pila = [self.raiz]
        self.mudo = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in self.OMITIR: self.mudo += 1
        n = {"tag": tag, "clases": set((a.get("class") or "").split()), "attrs": a,
             "hijos": [], "padre": self.pila[-1], "texto": "", "mudo": self.mudo > 0}
        self.pila[-1]["hijos"].append(n)
        if tag not in self.VOID: self.pila.append(n)

    def handle_endtag(self, tag):
        if tag in self.VOID: return
        for i in range(len(self.pila) - 1, 0, -1):
            if self.pila[i]["tag"] == tag:
                del self.pila[i:]
                break
        if tag in self.OMITIR and self.mudo: self.mudo -= 1

    def handle_data(self, d):
        if d.strip() and not self.mudo:
            self.pila[-1]["texto"] += d.strip() + " "

A = Arbol(); A.feed(S[S.index("</style>") + 8:])

# ── resolucion de la cascada, por tema ────────────────────────────────────────────
def estilo(cadena, tk):
    n = cadena[-1]
    ganadores = sorted((r for r in REGLAS if casa(r[0], cadena)),
                       key=lambda r: (especificidad(r[0]), r[2]))
    d = {}
    for sel, decl, _ in ganadores: d.update(decl)
    inline = n["attrs"].get("style", "")
    for p in inline.split(";"):
        if ":" in p:
            k, _, v = p.partition(":"); d[k.strip().lower()] = v.strip()
    # el CSS gana sobre los atributos de presentacion: el atributo solo rellena huecos
    for at in ("fill", "opacity", "fill-opacity"):
        if at in n["attrs"]: d.setdefault(at, n["attrs"][at])
    col = d.get("color")
    if col is None and "fill" in d and d["fill"] not in ("none", "currentColor"):
        col = d["fill"]
    fondo = d.get("background-color") or d.get("background")
    if fondo: fondo = fondo.split()[0] if " " in fondo and not fondo.startswith(("rgb", "var")) else fondo
    # opacity y fill-opacity atenuan el texto tanto como un rgba(): se acumulan al bajar
    op = 1.0
    for at in ("opacity", "fill-opacity"):
        try: op *= float(d[at])
        except (KeyError, ValueError, TypeError): pass
    return resolver(col, tk), resolver(fondo, tk), op

def recorrer(tema, tk):
    fallos = []
    base = resolver(tk.get("ground"), tk)
    def baja(n, cadena, color, fondo, opac):
        if n is not A.raiz:
            c2, f2, op2 = estilo(cadena, tk)
        else:
            c2, f2, op2 = resolver(tk["ink"], tk), base, 1.0
        color = c2 or color
        opac = opac * op2
        if f2 is not None: fondo = sobre(f2, fondo)
        if n["texto"] and not n.get("mudo") and color:
            pintado = sobre(color[:3] + (opac,) if opac < 1 else color, fondo)
            r = ratio(pintado, fondo)
            if r < UMBRAL:
                ruta = " > ".join((x["tag"] + ("." + ".".join(sorted(x["clases"])) if x["clases"] else ""))
                                  for x in cadena[-3:])
                fallos.append((round(r, 2), ruta, n["texto"][:58].strip(),
                               "#%02X%02X%02X" % pintado[:3] + (f" @{opac:.2f}" if opac < 1 else ""),
                               "#%02X%02X%02X" % fondo[:3]))
        for h in n["hijos"]:
            baja(h, cadena + [h], color, fondo, opac)
    baja(A.raiz, [A.raiz], resolver(tk["ink"], tk), base, 1.0)
    return fallos

print(f"reglas CSS con color o fondo: {len(REGLAS)}")
print(f"tokens -> claro {len(CLARO)} | oscuro {len(OSCURO)} | forzado identico: {OSCURO == FORZADO}\n")

for tema, tk in (("CLARO", CLARO), ("OSCURO", OSCURO)):
    f = recorrer(tema, tk)
    vistos, unicos = set(), []
    for r, ruta, txt, c, b in sorted(f):
        k = (ruta, c, b)
        if k in vistos: continue
        vistos.add(k); unicos.append((r, ruta, txt, c, b))
    print(f"===== {tema}: {len(f)} elementos con texto por debajo de {UMBRAL}:1 "
          f"({len(unicos)} combinaciones distintas) =====")
    for r, ruta, txt, c, b in unicos[:45]:
        print(f"  {r:5.2f}:1  {c} sobre {b}   {ruta}")
        print(f"           «{txt}»")
    if not unicos: print("  ninguno")
    print()
