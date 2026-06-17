#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NEXUS — generador del grafo de proyecto (estatico, sin JS/CDN).

VISTA DERIVADA del conocimiento que NEXUS ya extrajo (project_graph.contract.md).
Proyecta nodos + edges desde los artefactos .nexus/ de un PROYECTO objetivo y emite un
HTML autocontenido: caminos como cadenas visuales + panel de vinculos bidireccionales
(backlinks, modelo Obsidian) por nodo.

Fuente v0: operational_map.yaml (commands/paths/plugins/handlers). flows/registry/coverage
se integran en incrementos siguientes. Granularidad file-level (file:line por nodo).

Firma: el HTML embebe `nexus-project-graph-signature` = hash de (node_ids | edges) proyectados,
para detectar staleness igual que gen_skill_diagram.py (sentinel/entrypoint regeneran).

Uso:
  python nexus/tools/gen_project_graph.py --project <ruta>                    # --write (default)
  python nexus/tools/gen_project_graph.py --project <ruta> --scope command:"CMD:http:GET /api/users"
  python nexus/tools/gen_project_graph.py --project <ruta> --check            # 0=current 3=stale 2=missing
  python nexus/tools/gen_project_graph.py --project <ruta> --signature
Default --scope: all (v0; con aviso anti-hairball si supera el umbral).
"""
import os, sys, html, hashlib, json

try:
    import yaml
except ImportError:
    sys.stderr.write("[gen_project_graph] requiere PyYAML: pip install pyyaml\n")
    sys.exit(2)

HAIRBALL_WARN = 40   # nodos: por encima, el scope 'all' avisa (anti-hairball, contract 5)

# ------------------------------------------------------------------ args
def parse_args(argv):
    a = {"project": ".", "mode": "--write", "scope": "all"}
    i = 0
    while i < len(argv):
        t = argv[i]
        if t in ("--write", "--check", "--signature"):
            a["mode"] = t
        elif t == "--project" and i + 1 < len(argv):
            a["project"] = argv[i + 1]; i += 1
        elif t == "--scope" and i + 1 < len(argv):
            a["scope"] = argv[i + 1]; i += 1
        i += 1
    return a

# ------------------------------------------------------------------ load
def nexus_dir(project):
    for cand in (".nexus", ".nexus_preview"):
        d = os.path.join(project, cand)
        if os.path.isdir(d):
            return d
    return None

def load_yaml(path):
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)

# ------------------------------------------------------------------ projection
CONF_STYLE = {"EXPLICITA": "solid", "INFERIDA": "dashed", "HIPOTESIS": "ghost",
              "CONDICIONAL": "ghost"}   # intent-BR pending = no es contrato todavia

def _node(nodes, nid, kind, label=None, file=None, line=None, conf=None, orphan=False):
    """Inserta/actualiza un nodo (merge: conserva file:line y la confianza mas debil)."""
    n = nodes.get(nid)
    if n is None:
        n = {"id": nid, "kind": kind, "label": label or nid.split(":", 1)[-1],
             "file": file, "line": line, "confidence": conf, "orphan": orphan}
        nodes[nid] = n
    else:
        if file and not n["file"]:
            n["file"] = file; n["line"] = line
        if conf and n["confidence"] in (None, "EXPLICITA") and conf != "EXPLICITA":
            n["confidence"] = conf   # degrada hacia la menos confiable
        if orphan:
            n["orphan"] = True
    return n

def _br_list(registry):
    """business_rules.yaml puede ser una lista o {business_rules: [...]}."""
    brs = registry
    if isinstance(brs, dict):
        brs = brs.get("business_rules") or brs.get("rules") or []
    return brs or []

def add_registry(nodes, edges, edge, registry):
    """Proyecta BRs como nodos + edges governs (BR->codigo, file-level) y deps §15.4."""
    by_file = {}
    for n in nodes.values():
        if n.get("file"):
            by_file.setdefault(n["file"], []).append(n)
    for br in _br_list(registry):
        bid = br.get("br_id")
        if not bid:
            continue
        nid = "BR:" + bid
        _node(nodes, nid, "business_rule", bid, conf=br.get("confidence"))
        # governs: evidencia file:line que cae en el rango de un nodo (file-level + overlap)
        for ev in br.get("evidence") or []:
            f, ls, le = ev.get("file"), ev.get("line_start"), ev.get("line_end")
            for cn in by_file.get(f, []):
                cl = cn.get("line")
                if cl is None or ls is None or le is None or ls <= cl <= le:
                    edge(nid, cn["id"], "governs")
        # deps §15.4 (BR->BR)
        for dep in br.get("depends_on") or []:
            edge(nid, "BR:" + dep, "depends_on")
        for pre in br.get("precondition_of") or []:
            edge(nid, "BR:" + pre, "precondition_of")

def project(opmap, registry=None):
    """Devuelve (nodes:dict, edges:list[{src,dst,kind}]) desde operational_map + registry."""
    nodes, edges, seen = {}, [], set()
    def edge(src, dst, kind):
        k = (src, dst, kind)
        if src and dst and src != dst and k not in seen:
            seen.add(k); edges.append({"src": src, "dst": dst, "kind": kind})

    opmap = opmap or {}
    # commands
    for c in opmap.get("commands", []) or []:
        ep = c.get("entry_point") or {}
        _node(nodes, c.get("command_id"), "command", c.get("identifier"),
              ep.get("file"), ep.get("line_start"), c.get("confidence"))
    # paths -> sequence nodes + calls edges; command -> primer paso
    for p in opmap.get("paths", []) or []:
        seq = p.get("sequence") or []
        prev = p.get("command_id")
        for step in seq:
            nid = step.get("node")
            _node(nodes, nid, step.get("kind") or "node", None,
                  step.get("file"), step.get("line"), p.get("confidence"))
            edge(prev, nid, "calls")
            prev = nid
    # plugins
    for pl in opmap.get("plugins", []) or []:
        _node(nodes, pl.get("plugin_id"), "plugin", pl.get("name"), conf=pl.get("confidence"))
    # handlers -> reachable_from edges
    for h in opmap.get("handlers", []) or []:
        hid = h.get("handler_id")
        _node(nodes, hid, "handler", orphan=bool(h.get("orphan")))
        for cmd in h.get("reachable_from_commands", []) or []:
            edge(cmd, hid, "reachable_from")
    if registry is not None:
        add_registry(nodes, edges, edge, registry)
    nodes.pop(None, None)
    return nodes, [e for e in edges if e["src"] in nodes and e["dst"] in nodes]

def scope_filter(nodes, edges, scope, opmap):
    """Acota el grafo. 'all' = todo; 'command:<id>' = los PATHS de ese comando.

    Scope por PATH (no BFS sobre el grafo de nodos): un nodo compartido entre paths
    (p.ej. un middleware de auth) fugaría la navegacion a otros flujos si se hiciera BFS.
    El path_id agrupa la secuencia correcta; ese es el limite del flujo.
    """
    if scope == "all" or ":" not in scope:
        return nodes, edges, ("all", None)
    kind, _, val = scope.partition(":")
    if kind != "command":
        return nodes, edges, ("all", None)
    keep = {val}
    for p in (opmap or {}).get("paths", []) or []:
        if p.get("command_id") != val:
            continue
        for s in p.get("sequence") or []:
            if s.get("node"):
                keep.add(s["node"])
    for h in (opmap or {}).get("handlers", []) or []:
        if val in (h.get("reachable_from_commands") or []):
            keep.add(h.get("handler_id"))
    # incluir BRs que GOBIERNAN un nodo del scope (y, transitivo 1 nivel, sus deps)
    for e in edges:
        if e["kind"] == "governs" and e["dst"] in keep:
            keep.add(e["src"])
    for e in edges:
        if e["kind"] in ("depends_on", "precondition_of") and e["src"] in keep:
            keep.add(e["dst"])
    fn = {k: v for k, v in nodes.items() if k in keep}
    fe = [e for e in edges if e["src"] in keep and e["dst"] in keep]
    return fn, fe, ("command", val)

def adjacency(nodes, edges):
    out, inn = {k: [] for k in nodes}, {k: [] for k in nodes}
    for e in edges:
        out[e["src"]].append((e["dst"], e["kind"]))
        inn[e["dst"]].append((e["src"], e["kind"]))
    return out, inn

def signature(nodes, edges):
    items = ["N:" + "|".join([n["id"], n["kind"], n.get("file") or "", str(n.get("line") or "")])
             for n in nodes.values()]
    items += ["E:" + "|".join([e["src"], e["dst"], e["kind"]]) for e in edges]
    return hashlib.sha256("\n".join(sorted(items)).encode("utf-8")).hexdigest()[:16]

# ------------------------------------------------------------------ HTML
def esc(s):
    return html.escape("" if s is None else str(s), quote=True)

KIND_CLS = {"command": "kc", "endpoint": "ke", "validator": "kv", "plugin": "kp",
            "handler": "kh", "terminal_outcome": "kt", "business_rule": "kb", "node": "kn"}

CSS = """
:root{--bg:#0d1117;--panel:#161b22;--panel2:#1c2330;--border:#30363d;--txt:#e6edf3;
--muted:#9da7b3;--accent:#58a6ff;--kc:#f778ba;--ke:#58a6ff;--kv:#d29922;--kp:#bc8cff;
--kh:#3fb950;--kt:#56d4dd;--kb:#e3b341;--kn:#8b949e;}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--txt);font-family:-apple-system,BlinkMacSystemFont,
"Segoe UI",Roboto,Helvetica,Arial,sans-serif;line-height:1.5}
.wrap{max-width:1180px;margin:0 auto;padding:0 24px}
header{padding:30px 24px 20px;border-bottom:1px solid var(--border);background:linear-gradient(180deg,#11161f,var(--bg))}
header h1{margin:0 0 6px;font-size:24px} header .ver{color:var(--accent);font-weight:600}
header p{margin:6px 0 0;color:var(--muted);max-width:880px}
h2{font-size:19px;margin:30px 0 6px;padding-top:16px;border-top:1px solid var(--border)}
h2:first-of-type{border-top:none}
.warn{background:#3a2a12;border:1px solid var(--kv);color:#f0d48a;border-radius:8px;padding:9px 13px;margin:12px 0;font-size:13px}
.chain{display:flex;flex-wrap:wrap;align-items:center;gap:7px;background:var(--panel);
border:1px solid var(--border);border-radius:10px;padding:11px 13px;margin:8px 0}
.node{background:var(--panel2);border:1px solid var(--border);border-radius:7px;padding:6px 10px;
font-size:12.5px;white-space:nowrap;border-left:3px solid var(--kn)}
.node.kc{border-left-color:var(--kc)} .node.ke{border-left-color:var(--ke)}
.node.kv{border-left-color:var(--kv)} .node.kp{border-left-color:var(--kp)}
.node.kh{border-left-color:var(--kh)} .node.kt{border-left-color:var(--kt)}
.node.kb{border-left-color:var(--kb)}
.node.dashed{border-style:dashed;opacity:.92} .node.ghost{border-style:dotted;opacity:.7}
.node .src{display:block;color:var(--muted);font-size:10.5px;font-family:Consolas,monospace;margin-top:1px}
.arr{color:var(--accent);font-weight:700} .orphan{color:var(--kv);font-size:11px;margin-left:4px}
.card{background:var(--panel);border:1px solid var(--border);border-radius:10px;padding:12px 14px;margin:9px 0}
.card .cid{font-weight:600;font-size:13.5px} .card .ck{color:var(--muted);font-size:11px;margin-left:6px}
.links{display:flex;gap:24px;flex-wrap:wrap;margin-top:7px}
.col{flex:1;min-width:240px} .col h4{margin:0 0 4px;font-size:11px;color:var(--muted);font-weight:600;text-transform:uppercase;letter-spacing:.4px}
.lk{display:inline-block;background:var(--panel2);border:1px solid var(--border);border-radius:6px;
padding:3px 8px;margin:2px 3px 2px 0;font-size:12px}
.lk .rel{color:var(--accent);font-size:10px} .none{color:var(--muted);font-size:12px;font-style:italic}
code{background:#22272e;color:#f778ba;padding:1px 6px;border-radius:5px;font-size:.88em;font-family:Consolas,monospace}
table{border-collapse:collapse;width:100%;margin-top:8px;font-size:13px}
th,td{border:1px solid var(--border);padding:6px 10px;text-align:left} th{background:var(--panel2)}
footer{margin-top:28px;padding:18px 24px 38px;color:var(--muted);font-size:12px;border-top:1px solid var(--border);text-align:center}
.sig{font-family:Consolas,monospace;color:#8b949e}
"""

def node_span(n):
    cls = KIND_CLS.get(n["kind"], "kn")
    style = CONF_STYLE.get(n.get("confidence") or "", "solid")
    extra = (" " + style) if style != "solid" else ""
    src = ""
    if n.get("file"):
        src = '<span class="src">%s%s</span>' % (esc(n["file"]),
              ":%s" % esc(n["line"]) if n.get("line") else "")
    orph = '<span class="orphan">orphan</span>' if n.get("orphan") else ""
    return '<span class="node %s%s">%s%s%s</span>' % (cls, extra, esc(n["label"]), orph, src)

def paths_html(opmap, keep_ids):
    out = []
    for p in opmap.get("paths", []) or []:
        seq = [s for s in (p.get("sequence") or []) if s.get("node") in keep_ids]
        if not seq:
            continue
        cells = []
        cmd = p.get("command_id")
        if cmd in keep_ids:
            cells.append('<span class="node kc">%s</span>' % esc(cmd.split(":", 1)[-1]))
            cells.append('<span class="arr">&rarr;</span>')
        for i, s in enumerate(seq):
            cls = KIND_CLS.get(s.get("kind"), "kn")
            cells.append('<span class="node %s">%s</span>' % (cls, esc(str(s.get("node")).split(":", 1)[-1])))
            if i < len(seq) - 1:
                cells.append('<span class="arr">&rarr;</span>')
        out.append('<div class="chain">%s</div>' % "".join(cells))
    return "\n".join(out) or '<p class="none">(sin caminos en este scope)</p>'

REL_LABEL = {"calls": "llama", "reachable_from": "alcanza", "governs": "gobierna",
             "depends_on": "depende de", "precondition_of": "precondicion de"}
REL_BACK = {"calls": "llamado por", "reachable_from": "alcanzado desde", "governs": "gobernado por",
            "depends_on": "requerido por", "precondition_of": "tiene precondicion"}

def cards_html(nodes, out, inn):
    parts = []
    for nid in sorted(nodes):
        n = nodes[nid]
        def chips(adj, backlabel):
            if not adj:
                return '<span class="none">—</span>'
            seen, html_chips = set(), []
            for tgt, kind in adj:
                key = (tgt, kind)
                if key in seen:
                    continue
                seen.add(key)
                lab = (REL_BACK if backlabel else REL_LABEL).get(kind, kind)
                html_chips.append('<span class="lk"><span class="rel">%s</span> %s</span>'
                                  % (esc(lab), esc(tgt.split(":", 1)[-1])))
            return "".join(html_chips)
        src = ('<div class="src" style="font-family:Consolas,monospace;color:var(--muted);font-size:11px">%s%s</div>'
               % (esc(n["file"]), ":%s" % esc(n["line"]) if n.get("line") else "")) if n.get("file") else ""
        parts.append(
            '<div class="card">'
            '<div><span class="cid">%s</span><span class="ck">%s · %s</span></div>%s'
            '<div class="links"><div class="col"><h4>&rarr; salientes</h4>%s</div>'
            '<div class="col"><h4>&larr; entrantes (backlinks)</h4>%s</div></div></div>'
            % (esc(n["label"]), esc(n["kind"]), esc(n.get("confidence") or "?"), src,
               chips(out.get(nid, []), False), chips(inn.get(nid, []), True)))
    return "\n".join(parts)

def build_html(project_name, scope_info, nodes, edges, out, inn, sig, opmap):
    scope_kind, scope_val = scope_info
    kinds = {}
    for n in nodes.values():
        kinds[n["kind"]] = kinds.get(n["kind"], 0) + 1
    counts = " · ".join("%d %s" % (v, k) for k, v in sorted(kinds.items()))
    scope_lbl = "todo el sistema" if scope_kind == "all" else "comando %s" % scope_val
    doc = ["<!DOCTYPE html>", '<html lang="es"><head>', '<meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width, initial-scale=1.0">',
           '<meta name="generator" content="nexus/tools/gen_project_graph.py">',
           '<meta name="nexus-project-graph-signature" content="%s">' % sig,
           "<title>NEXUS — Grafo de Proyecto: %s</title>" % esc(project_name),
           "<style>%s</style>" % CSS, "</head><body>",
           '<!-- nexus-project-graph-signature: %s -->' % sig,
           "<header><div class='wrap'>",
           '<h1>NEXUS — Grafo de Proyecto <span class="ver">%s</span></h1>' % esc(project_name),
           '<p>Vista <b>derivada</b> del operational_map (no conocimiento nuevo). Scope: <b>%s</b>. '
           'Cada nodo cita su <code>file:line</code>; el panel de vinculos muestra navegacion '
           'bidireccional (backlinks).</p>' % esc(scope_lbl),
           '<p class="muted">%d nodos · %d edges · %s</p>' % (len(nodes), len(edges), counts),
           "</div></header>", "<main class='wrap'>"]
    if scope_kind == "all" and len(nodes) > HAIRBALL_WARN:
        doc.append('<div class="warn">Scope <code>all</code> con %d nodos — por encima del umbral '
                   'anti-hairball (%d). Para comprension, acota con <code>--scope command:&lt;id&gt;</code>. '
                   '(v0 no colapsa a modulo todavia — contract 5.)</div>' % (len(nodes), HAIRBALL_WARN))
    doc.append('<h2>Caminos <span class="muted">(flujo end-to-end · operational_map paths)</span></h2>')
    doc.append(paths_html(opmap, set(nodes)))
    doc.append('<h2>Nodos y vinculos <span class="muted">(salientes &rarr; · &larr; backlinks)</span></h2>')
    doc.append(cards_html(nodes, out, inn))
    doc.append('<h2>Leyenda</h2>')
    doc.append('<table><tr><th>Elemento</th><th>Significado</th></tr>'
               '<tr><td>borde izq. de color</td><td>kind del nodo (command/endpoint/validator/plugin/handler/outcome/business_rule)</td></tr>'
               '<tr><td>borde punteado/sólido</td><td>confianza del origen: solido=EXPLICITA · guion=INFERIDA · punto=HIPOTESIS/CONDICIONAL</td></tr>'
               '<tr><td>edge governs</td><td>BR del registry que gobierna un nodo de codigo (evidencia file:line, §8)</td></tr>'
               '<tr><td>backlinks</td><td>quien apunta a este nodo (navegacion inversa, modelo Obsidian)</td></tr>'
               '<tr><td>orphan</td><td>handler no alcanzable — isla marcada por operational_map (no es bug)</td></tr></table>')
    doc.append("</main>")
    doc.append('<footer>Grafo derivado de <code>.nexus/operational_map.yaml</code> · '
               'firma <span class="sig">%s</span> · regenerable: '
               '<code>python nexus/tools/gen_project_graph.py --project &lt;ruta&gt; --write</code></footer>' % sig)
    doc.append("</body></html>")
    return "\n".join(doc)

# ------------------------------------------------------------------ modes
def embedded_signature(path):
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as f:
        txt = f.read()
    import re
    m = re.search(r'nexus-project-graph-signature["\s:=]+content="([0-9a-f]+)"', txt) \
        or re.search(r'nexus-project-graph-signature:\s*([0-9a-f]+)', txt)
    return m.group(1) if m else None

def main():
    a = parse_args(sys.argv[1:])
    nx = nexus_dir(a["project"])
    if not nx:
        sys.stderr.write("[gen_project_graph] no encontre .nexus/ en %s "
                         "(corré /nexus-prepare primero)\n" % a["project"])
        return 2
    opmap = load_yaml(os.path.join(nx, "operational_map.yaml"))
    if opmap is None:
        sys.stderr.write("[gen_project_graph] falta operational_map.yaml en %s "
                         "(corré /nexus-map)\n" % nx)
        return 2
    registry = load_yaml(os.path.join(nx, "registry", "business_rules.yaml"))
    if registry is None:
        registry = load_yaml(os.path.join(nx, "business_rules.yaml"))   # fallback layout plano
    nodes, edges = project(opmap, registry)
    nodes, edges, scope_info = scope_filter(nodes, edges, a["scope"], opmap)
    out, inn = adjacency(nodes, edges)
    sig = signature(nodes, edges)
    outfile = os.path.join(nx, "project_graph.html")
    jsonfile = os.path.join(nx, "project_graph.json")

    if a["mode"] == "--signature":
        print(sig); return 0
    if a["mode"] == "--check":
        emb = embedded_signature(outfile)
        if emb is None:
            print("STALE MISSING -- esperado=%s (no existe project_graph.html)" % sig); return 2
        if emb == sig:
            print("CURRENT %s -- el grafo refleja el operational_map (%d nodos)" % (sig, len(nodes))); return 0
        print("STALE embedded=%s esperado=%s -- regenerar con --write" % (emb, sig)); return 3

    doc = build_html(os.path.basename(os.path.abspath(a["project"])) or "proyecto",
                     scope_info, nodes, edges, out, inn, sig, opmap)
    for path, data in ((outfile, doc),
                       (jsonfile, json.dumps({"signature": sig, "scope": a["scope"],
                                              "nodes": list(nodes.values()), "edges": edges},
                                             ensure_ascii=False, indent=1))):
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            f.write(data)
        os.replace(tmp, path)
    print("[gen_project_graph] escrito project_graph.html/.json -- %d nodos · %d edges · firma %s"
          % (len(nodes), len(edges), sig))
    return 0

if __name__ == "__main__":
    sys.exit(main())
