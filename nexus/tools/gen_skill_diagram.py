#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NEXUS — generador del diagrama de flujo (estatico, sin Mermaid/JS/CDN).

FUENTE UNICA: el inventario de skills instaladas (skills/nexus*/SKILL.md).
Lee el frontmatter (name, description) + el bloque nexus_contract (layer,
runtime_mode, role, requires) y emite un HTML autocontenido con el diagrama
"ya construido" en HTML/CSS puro.

La parte data-driven (overview por capas) cambia cuando se crean/quitan/editan
skills; los flujos estructurales (pipeline, ciclos de Capa K, etc.) son plantillas
que codifican la arquitectura de CORE y cambian solo con CORE.

Firma: el HTML embebe `nexus-skill-signature` = hash del set de skills (name|kind|
layer|runtime_mode|role|requires). nexus-health (read_only) recomputa esa firma y
compara contra la embebida para detectar staleness SIN escribir el archivo.

Uso:
  python nexus/tools/gen_skill_diagram.py            # regenera el HTML (= --write)
  python nexus/tools/gen_skill_diagram.py --write     # idem
  python nexus/tools/gen_skill_diagram.py --check      # exit 0=current, 3=stale, 2=missing
  python nexus/tools/gen_skill_diagram.py --signature  # imprime la firma viva y sale
"""
import os, re, sys, glob, html, hashlib

OUT_REL = os.path.join("nexus", "NEXUS_diagrama_flujo.html")

# --------------------------------------------------------------------- repo root
def toplevel():
    import subprocess
    try:
        r = subprocess.run(["git", "rev-parse", "--show-toplevel"],
                           capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    except Exception:
        pass
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ROOT = toplevel()

# ------------------------------------------------------- estado del manifiesto
# Las cadenas de flows_html() nombraban skills en constantes de codigo. Una skill
# retirada seguia dibujada como paso vivo y ningun gate lo veia: el diagrama es el
# unico artefacto del framework que no se compara contra nada. Se parametriza desde
# skills.yaml. Regex y no yaml a proposito -- este tool corre en pre-commit y no
# puede depender de un paquete que la maquina del otro quiza no tenga.
MANIFIESTO_REL = os.path.join("nexus", "skills.yaml")

def estados_del_manifiesto():
    """{skill_id: (estado, hereda)} desde skills.yaml. Vacio si no se puede leer."""
    ruta = os.path.join(ROOT, MANIFIESTO_REL)
    if not os.path.isfile(ruta):
        return {}
    try:
        with open(ruta, encoding="utf-8") as f:
            txt = f.read()
    except Exception:
        return {}
    out, actual, hereda = {}, None, None
    for linea in txt.splitlines():
        m = re.match(r"\s*-\s+id:\s*(\S+)\s*$", linea)
        if m:
            actual, hereda = m.group(1), None
            continue
        if actual is None:
            continue
        h = re.match(r"\s+hereda:\s*(\S+)\s*$", linea)
        if h:
            hereda = h.group(1)
            if actual in out:      # `estado:` se lee ANTES que `retiro.hereda:`
                out[actual][1] = hereda
            continue
        e = re.match(r"\s+estado:\s*(\w+)", linea)
        if e:
            out[actual] = [e.group(1), hereda]
    return {k: tuple(v) for k, v in out.items()}

ESTADOS = estados_del_manifiesto()
RETIRADAS_DIBUJADAS = []

# --------------------------------------------------------------------- parsing
def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()

def parse_frontmatter(txt):
    """Devuelve (name, description) del frontmatter YAML simple."""
    name, desc = None, None
    m = re.search(r"(?ms)^---\s*\n(.*?)\n---\s*\n", txt)
    block = m.group(1) if m else txt
    mn = re.search(r"(?m)^name:\s*(.+?)\s*$", block)
    if mn:
        name = mn.group(1).strip()
    # description puede ser una linea o un bloque '>' multi-linea
    md = re.search(r"(?ms)^description:\s*(?:>\s*\n((?:\s+.+\n?)+)|(.+))", block)
    if md:
        if md.group(1):
            desc = " ".join(l.strip() for l in md.group(1).splitlines()).strip()
        else:
            desc = md.group(2).strip()
    return name, desc

def parse_contract(txt):
    """Extrae layer/runtime_mode/role/requires del bloque nexus_contract (si existe)."""
    has = bool(re.search(r"(?m)^\s*nexus_core_version:", txt))
    if not has:
        return None
    def field(key):
        m = re.search(r"(?m)^\s*%s:\s*(.+?)\s*$" % re.escape(key), txt)
        return m.group(1).strip() if m else None
    layer = field("layer")
    rmode = field("runtime_mode")
    role = field("role")
    req_raw = field("requires") or "[]"
    reqs = re.findall(r"nexus-[a-z-]+", req_raw)
    return {"layer": layer, "runtime_mode": rmode, "role": role, "requires": sorted(set(reqs))}

def discover():
    """Lista de skills NEXUS instaladas, clasificadas."""
    skills = []
    for p in sorted(glob.glob(os.path.join(ROOT, "skills", "nexus*", "SKILL.md"))):
        dirname = os.path.basename(os.path.dirname(p))
        txt = read(p)
        name, desc = parse_frontmatter(txt)
        name = name or dirname
        c = parse_contract(txt)
        if c:
            kind = "canonical"
            entry = {"name": name, "kind": kind, "desc": desc or "",
                     "layer": c["layer"], "runtime_mode": c["runtime_mode"],
                     "role": c["role"] or "", "requires": c["requires"]}
        elif dirname == "nexus":
            entry = {"name": name, "kind": "alias", "desc": desc or "",
                     "layer": "alias", "runtime_mode": "", "role": "", "requires": []}
        else:
            entry = {"name": name, "kind": "companion", "desc": desc or "",
                     "layer": "companion", "runtime_mode": "", "role": "", "requires": []}
        skills.append(entry)
    return skills

def signature(skills):
    items = []
    for s in skills:
        items.append("|".join([
            s["name"], s["kind"], s["layer"] or "", s["runtime_mode"] or "",
            s["role"] or "", ",".join(s["requires"])]))
    # El estado del manifiesto es INSUMO del diagrama desde 2026-08-26, asi que entra
    # en la firma. Sin esto, retirar una skill no movia la firma y `--check` respondia
    # CURRENT sobre un diagrama que ya mentia -- el detector de staleness ciego al
    # unico input que puede cambiar sin tocar un SKILL.md.
    for sid in sorted(ESTADOS):
        estado, hereda = ESTADOS[sid]
        items.append("@estado|%s|%s|%s" % (sid, estado, hereda or ""))
    blob = "\n".join(sorted(items))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]

# --------------------------------------------------------------------- layout
# Orden y etiquetas de las capas (CORE 1, 16). Las skills se ubican por su `layer`.
LAYERS = [
    ("1",         "CAPA 1 — Inventario",            "mecanica · determinista · exhaustiva", "l1"),
    ("2",         "CAPA 2 — Comprension",           "cognitiva · incremental",                   "l2"),
    ("2-rev",     "CAPA 2-rev — Revision",          "reviewer · read-only",                      "l2r"),
    ("3",         "CAPA 3 — Gobernanza",            "orquestacion + read-only",                       "l3"),
    ("K",         "CAPA K — Conocimiento aplicado", "interactiva · architect-in-the-loop",       "lk"),
    ("meta",      "meta",                                 "salud del framework mismo",                      "lm"),
    ("companion", "companion",                            "NEXUS-aware · fuera del pipeline",           "lc"),
]

def esc(s):
    return html.escape(s or "", quote=True)

def chip(s):
    sub = s["runtime_mode"] or s["kind"]
    role = (" · " + esc(s["role"])) if s["role"] else ""
    desc = esc(s["desc"]) or "(sin descripcion)"
    # tooltip estilado (CSS puro): al pasar el cursor muestra QUE HACE la skill
    return ('<div class="chip">'
            '<span class="cname">%s</span>'
            '<span class="cmeta">%s%s</span>'
            '<span class="tip">%s</span></div>'
            % (esc(s["name"]), esc(sub), role, desc))

def overview_html(skills):
    by_layer = {}
    for s in skills:
        by_layer.setdefault(s["layer"], []).append(s)
    parts = []
    n_bands = len(LAYERS)
    for idx, (key, label, sub, cls) in enumerate(LAYERS):
        group = sorted(by_layer.get(key, []), key=lambda x: x["name"])
        if not group and key in ("alias",):
            continue
        chips = "".join(chip(s) for s in group) or '<div class="chip empty">(sin skills)</div>'
        parts.append(
            '<div class="band %s">'
            '<div class="bandhead"><span class="bandtitle">%s</span>'
            '<span class="bandsub">%s</span><span class="bandcount">%d</span></div>'
            '<div class="chips">%s</div></div>'
            % (cls, esc(label), esc(sub), len(group), chips))
        # flecha de flujo descendente entre la cadena de construccion (1->2->2rev->3)
        if key in ("1", "2", "2-rev"):
            parts.append('<div class="flowdown">&#9660;</div>')
        elif key == "3":
            parts.append('<div class="flowdown habilita">&#9660; habilita la Capa K</div>')
    return "\n".join(parts)

# --------------------------------------------------------------------- flows (estructura CORE)
def _id_de_skill(texto):
    """El id de skill que un nodo de cadena nombra, si nombra alguno."""
    m = re.search(r"\b(nexus-[a-z0-9-]+|las-4|atlas)\b", texto)
    return m.group(1) if m else None

def chain(*nodes):
    cells = []
    for i, n in enumerate(nodes):
        if n.startswith("::"):       # gate / decision
            cells.append('<span class="node gate">%s</span>' % esc(n[2:]))
        elif n.startswith(">>"):     # estado terminal
            cells.append('<span class="node term">%s</span>' % esc(n[2:]))
        else:
            sid = _id_de_skill(n)
            estado, hereda = ESTADOS.get(sid, ("activa", None)) if sid else ("activa", None)
            if estado == "retirada":
                # No se borra el nodo: borrarlo acorta la cadena en silencio y pierde
                # el paso. Se marca, se nombra al heredero, y se avisa por stderr.
                RETIRADAS_DIBUJADAS.append((sid, hereda))
                cells.append('<span class="node retirada" title="%s"><s>%s</s>%s</span>'
                             % (esc("retirada -- " + ("hereda: " + hereda if hereda else "sin heredero")),
                                esc(n),
                                esc(" -> " + hereda) if hereda else " (retirada)"))
            else:
                cells.append('<span class="node">%s</span>' % esc(n))
        if i < len(nodes) - 1:
            cells.append('<span class="arr">&rarr;</span>')
    return '<div class="chain">%s</div>' % "".join(cells)

def flows_html():
    s = []
    s.append('<h3>Pipeline de construccion <span class="muted">(orquestado por PREPARE · orden enforced)</span></h3>')
    s.append(chain("nexus-inventory", "nexus-discover", "nexus-map",
                   "nexus-extract", "nexus-audit", "nexus-registry"))
    s.append('<p class="note">Gate clave: EXTRACT no corre si el esqueleto de MAP &lt; 0.85 '
             '(NEXUS-INV-002). REGISTRY queda DORMANT hasta <code>--activate</code>. '
             'Conocimiento cognitivo &rarr; <code>.nexus_preview/</code> (Shadow Mode) &rarr; '
             'Reviewer pass de AUDIT &rarr; promocion del architect &rarr; <code>.nexus/</code>.</p>')

    s.append('<h3>Ciclo vivo <span class="muted">(SENTINEL + reconciliacion)</span></h3>')
    s.append(chain("cambio en el codigo", "nexus-sentinel", "invalidated: stale",
                   "resyncing (re-corre solo lo stale)", "revalidated: AUDIT", ">>modeled_confident"))

    s.append('<h3>Capa K — MODO RESOLUCION <span class="muted">(el ciclo del <code>defecto</code> · ADR-013)</span></h3>')
    s.append(chain("reporte del architect", "nexus-fix (hipotesis E/I/H)", "nexus-debug (runtime)",
                   "nexus-fix --confirm", "nexus-correct", "nexus-testing", ">>validado"))

    s.append('<h3>Capa K — MODO CONSTRUCCION <span class="muted">(el ciclo del <code>cambio</code> · ADR-014)</span></h3>')
    s.append(chain("'quiero agregar X'", "nexus-design (planea + verifica)",
                   "::architect aprueba", "nexus-build (working-tree)", "nexus-testing", ">>validado"))

    s.append('<h3>Soporte de remediacion</h3>')
    s.append(chain("nexus-code-review (12 dim.)", "nexus-rpe (Fix Dependency Graph)", "nexus-fix"))

    s.append('<h3>Capa de conversacion <span class="muted">(routing por intencion · CORE 24)</span></h3>')
    s.append('<p class="note">Con <code>.nexus/</code> presente: <b>NEXUS siempre primero</b>. '
             'La intencion se rutea a la skill <i>antes</i> de tocar el codigo '
             '(bug&rarr;fix, drift&rarr;sentinel, "es correcto?"&rarr;validate, '
             'estado&rarr;entrypoint, feature&rarr;design/build, calidad&rarr;code-review).</p>')

    s.append('<h3>Columna epistemologica <span class="muted">(transversal · HVP / Permanent Skepticism / Garantia Honesta)</span></h3>')
    s.append(chain("afirmacion", "::Observacion o Inferencia",
                   "evidencia file:line (CORE 8)", "::confidence (CORE 4)",
                   ">>registry  o  _pending_verification"))
    s.append('<p class="note">Garantia Honesta (CORE 2.6): mecanica != cognitiva != externa. '
             'Prohibido vestir lo cognitivo con vocabulario mecanico.</p>')
    return "\n".join(s)

# --------------------------------------------------------------------- HTML
CSS = """
:root{--bg:#0d1117;--panel:#161b22;--panel2:#1c2330;--border:#30363d;--txt:#e6edf3;
--muted:#9da7b3;--accent:#58a6ff;--l1:#3fb950;--l2:#58a6ff;--l2r:#d29922;--l3:#bc8cff;
--lk:#f778ba;--lm:#56d4dd;--lc:#8b949e;--gate:#d29922;--term:#3fb950;}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--txt);
font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;line-height:1.5}
.wrap{max-width:1180px;margin:0 auto;padding:0 24px}
header{padding:32px 24px 22px;border-bottom:1px solid var(--border);
background:linear-gradient(180deg,#11161f,var(--bg))}
header h1{margin:0 0 6px;font-size:25px}
header .ver{color:var(--accent);font-weight:600}
header p{margin:6px 0 0;color:var(--muted);max-width:880px}
h2{font-size:19px;margin:34px 0 4px;padding-top:18px;border-top:1px solid var(--border)}
h2:first-of-type{border-top:none}
h3{font-size:15px;margin:22px 0 8px;color:#cdd6e0}
h3 .muted,.muted{color:var(--muted);font-weight:400;font-size:.85em}
.band{background:var(--panel);border:1px solid var(--border);border-left:4px solid var(--lc);
border-radius:10px;padding:12px 14px;margin:0}
.band.l1{border-left-color:var(--l1)} .band.l2{border-left-color:var(--l2)}
.band.l2r{border-left-color:var(--l2r)} .band.l3{border-left-color:var(--l3)}
.band.lk{border-left-color:var(--lk)} .band.lm{border-left-color:var(--lm)}
.band.lc{border-left-color:var(--lc)}
.bandhead{display:flex;align-items:baseline;gap:10px;margin-bottom:10px}
.bandtitle{font-weight:700;font-size:14px;letter-spacing:.2px}
.bandsub{color:var(--muted);font-size:12px;flex:1}
.bandcount{color:var(--txt);background:var(--panel2);border:1px solid var(--border);
border-radius:999px;padding:1px 9px;font-size:12px;font-weight:600}
.chips{display:flex;flex-wrap:wrap;gap:8px}
.chip{position:relative;background:var(--panel2);border:1px solid var(--border);border-radius:8px;
padding:7px 11px;min-width:140px;cursor:help;transition:.12s}
.chip:hover{border-color:var(--accent);transform:translateY(-1px);z-index:60}
.chip.empty{color:var(--muted);font-style:italic;cursor:default}
.chip .tip{display:none;position:absolute;left:0;top:calc(100% + 7px);z-index:70;
width:340px;max-width:78vw;background:#0b1220;color:#cdd6e0;border:1px solid var(--accent);
border-radius:8px;padding:10px 12px;font-size:12px;font-weight:400;line-height:1.5;
white-space:normal;box-shadow:0 10px 30px rgba(0,0,0,.55)}
.chip .tip::before{content:"";position:absolute;left:16px;top:-6px;width:11px;height:11px;
background:#0b1220;border-left:1px solid var(--accent);border-top:1px solid var(--accent);
transform:rotate(45deg)}
.chip:hover .tip{display:block}
.chip.empty .tip{display:none!important}
.cname{display:block;font-weight:600;font-size:13px;color:var(--txt)}
.cmeta{display:block;font-size:11px;color:var(--muted);margin-top:2px}
.flowdown{text-align:center;color:var(--muted);font-size:13px;margin:7px 0;letter-spacing:1px}
.flowdown.habilita{color:var(--lk)}
.chain{display:flex;flex-wrap:wrap;align-items:center;gap:7px;
background:var(--panel);border:1px solid var(--border);border-radius:10px;padding:12px 14px}
.node{background:var(--panel2);border:1px solid var(--border);border-radius:7px;
padding:6px 11px;font-size:13px;white-space:nowrap}
.node.gate{border-color:var(--gate);color:#f0d48a;border-style:dashed}
.node.term{border-color:var(--term);color:#9ff0b6}
.node.retirada{opacity:.55;border-style:dashed}
.node.retirada s{text-decoration:line-through}
.arr{color:var(--accent);font-weight:700;font-size:15px}
.note{color:var(--muted);font-size:13px;max-width:920px;margin:8px 0 0}
code{background:#22272e;color:#f778ba;padding:1px 6px;border-radius:5px;font-size:.88em;
font-family:"SFMono-Regular",Consolas,monospace}
table{border-collapse:collapse;width:100%;margin-top:8px;font-size:13.5px}
th,td{border:1px solid var(--border);padding:7px 11px;text-align:left}
th{background:var(--panel2)}
footer{margin-top:30px;padding:20px 24px 40px;color:var(--muted);font-size:12.5px;
border-top:1px solid var(--border);text-align:center}
.sig{font-family:Consolas,monospace;color:#8b949e}
"""

def build_html(skills, sig):
    counts = {}
    for s in skills:
        counts[s["kind"]] = counts.get(s["kind"], 0) + 1
    canonical = counts.get("canonical", 0)
    companion = counts.get("companion", 0)
    alias = counts.get("alias", 0)
    summary = ("%d canonical · %d companion · %d alias · %d skills NEXUS instaladas"
               % (canonical, companion, alias, len(skills)))
    doc = []
    doc.append("<!DOCTYPE html>")
    doc.append('<html lang="es"><head>')
    doc.append('<meta charset="utf-8">')
    doc.append('<meta name="viewport" content="width=device-width, initial-scale=1.0">')
    doc.append('<meta name="generator" content="nexus/tools/gen_skill_diagram.py">')
    doc.append('<meta name="nexus-skill-signature" content="%s">' % sig)
    doc.append("<title>NEXUS — Diagrama de Flujo</title>")
    doc.append("<style>%s</style>" % CSS)
    doc.append("</head><body>")
    doc.append('<!-- nexus-skill-signature: %s -->' % sig)
    doc.append("<header><div class='wrap'>")
    doc.append('<h1>NEXUS — Diagrama de Flujo</h1>')
    doc.append('<p>Refleja <b>en vivo</b> el estado de NEXUS: generado desde el inventario de skills '
               '(<code>skills/nexus*/SKILL.md</code>), sin Mermaid/JS/CDN. Se '
               '<b>autoregenera</b> cuando NEXUS cambia (hook pre-commit); '
               '<code>nexus-health</code> audita su frescura.</p>')
    doc.append('<p class="muted">%s</p>' % summary)
    doc.append("</div></header>")
    doc.append("<main class='wrap'>")
    doc.append('<h2>Mapa de capas <span class="muted">(la sociedad de skills — data-driven)</span></h2>')
    doc.append(overview_html(skills))
    doc.append('<h2>Flujos estructurales <span class="muted">(arquitectura de CORE)</span></h2>')
    doc.append(flows_html())
    doc.append('<h2>Leyenda</h2>')
    doc.append('<table><tr><th>Elemento</th><th>Significado</th></tr>'
               '<tr><td>banda de color</td><td>capa NEXUS (1 / 2 / 2-rev / 3 / K / meta / companion)</td></tr>'
               '<tr><td>chip</td><td>skill instalada (hover = descripcion) · sub-label = runtime_mode</td></tr>'
               '<tr><td>nodo en cadena</td><td>paso de un flujo estructural</td></tr>'
               '<tr><td>nodo punteado</td><td>gate / decision del architect</td></tr>'
               '<tr><td>nodo verde</td><td>estado terminal</td></tr></table>')
    doc.append('<p class="note" style="margin-top:14px"><b>Invariante central (CORE 3):</b> '
               'las skills <b>proponen</b>, el architect <b>dispone</b>. Ninguna skill commitea ni '
               'pushea; solo CORRECT-apply y BUILD escriben codigo productivo (working-tree, bajo gate).</p>')
    doc.append("</main>")
    doc.append('<footer>Diagrama determinista generado desde el inventario de skills · '
               'firma <span class="sig">%s</span> · '
               'se autoregenera al cambiar NEXUS (pre-commit) · '
               'manual: <code>python nexus/tools/gen_skill_diagram.py --write</code></footer>'
               % sig)
    doc.append("</body></html>")
    return "\n".join(doc)

# --------------------------------------------------------------------- modes
def embedded_signature(path):
    if not os.path.isfile(path):
        return None
    txt = read(path)
    m = re.search(r'nexus-skill-signature["\s:=]+content="([0-9a-f]+)"', txt) \
        or re.search(r'nexus-skill-signature:\s*([0-9a-f]+)', txt)
    return m.group(1) if m else None

def main():
    arg = sys.argv[1] if len(sys.argv) > 1 else "--write"
    skills = discover()
    sig = signature(skills)
    out = os.path.join(ROOT, OUT_REL)

    if arg == "--signature":
        print(sig)
        return 0

    if arg == "--check":
        emb = embedded_signature(out)
        if emb is None:
            print("STALE diagram MISSING -- esperado=%s  (no existe %s)" % (sig, OUT_REL))
            return 2
        if emb == sig:
            print("CURRENT %s -- el diagrama refleja el inventario (%d skills)" % (sig, len(skills)))
            return 0
        print("STALE embedded=%s  esperado=%s -- el inventario de skills cambio; "
              "regenerar: python nexus/tools/gen_skill_diagram.py --write" % (emb, sig))
        return 3

    # default / --write
    doc = build_html(skills, sig)
    tmp = out + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(doc)
    os.replace(tmp, out)
    print("[gen_skill_diagram] escrito %s -- %d skills -- firma %s"
          % (OUT_REL, len(skills), sig))
    if RETIRADAS_DIBUJADAS:
        for sid, hereda in sorted(set(RETIRADAS_DIBUJADAS)):
            sys.stderr.write("[gen_skill_diagram] AVISO: una cadena nombra `%s`, retirada en skills.yaml%s. Queda marcada, no borrada.\n"
                             % (sid, " (hereda: %s)" % hereda if hereda else ""))
    return 0

if __name__ == "__main__":
    sys.exit(main())
