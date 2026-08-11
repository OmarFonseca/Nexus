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
import os, sys, html, hashlib, json, re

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
    """Carga robusta: sanea caracteres de control (cruft de encoding real) y degrada a None
    ante YAML malformado (en vez de crashear). El caller declara la degradación (§2.6)."""
    if not os.path.isfile(path):
        return None
    try:
        raw = open(path, encoding="utf-8", errors="replace").read()
        raw = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', '', raw)
        return yaml.safe_load(raw)
    except (OSError, yaml.YAMLError):
        return None

# ------------------------------------------------------------------ projection
# MAPEO DETERMINISTA (project_graph.contract.md §2): los nodos se derivan SOLO de las
# fuentes confiables por-nodo que el operational_map garantiza, normalizando el id por kind.
# El map real modela a nivel RESUMEN (commands/plugins/handlers como {count,note}); las
# secciones-resumen NO dan identidad por-nodo -> se representan como nodo agregado declarado,
# nunca se dropean en silencio (§2.6). file:line puede faltar a este nivel -> governs file-level
# degrada honesto (se declara), no se inventa ni rompe.
CONF_STYLE = {"EXPLICITA": "solid", "INFERIDA": "dashed", "HIPOTESIS": "ghost",
              "CONDICIONAL": "ghost"}   # intent-BR pending = no es contrato todavia

PREFIX_BY_KIND = {"endpoint": "EP", "handler": "HND", "validator": "VAL", "plugin": "PLG",
                  "terminal_outcome": "OUT", "side_effect": "OUT", "command": "CMD"}
PREFIX_KIND = {"EP": "endpoint", "HND": "handler", "VAL": "validator", "PLG": "plugin",
               "OUT": "terminal_outcome", "CMD": "command", "BR": "business_rule",
               "AC": "business_rule", "TC": "business_rule", "INV": "business_rule",
               "FLOW": "flow", "SUMMARY": "summary"}
import re as _re
_PREFIXED = _re.compile(r"^([A-Z]{2,7}):")

def normalize_id(node, kind=None):
    """Unifica ids: (a) el mismo nodo aparece con prefijo en criticality_ranking y bare en
    paths; (b) DEDUP de aclaradores entre paréntesis — "CommandRouter (CommandMapperV2)" ==
    "CommandRouter" (el sufijo es descripción, no identidad)."""
    if not node:
        return None
    node = str(node).strip()
    base = re.sub(r'\s*\([^()]*\)\s*$', '', node).strip()
    if base:
        node = base
    if _PREFIXED.match(node):
        return node
    pre = PREFIX_BY_KIND.get(kind or "")
    return (pre + ":" + node) if pre else node

def kind_from_id(nid, fallback="node"):
    m = _PREFIXED.match(nid or "")
    return PREFIX_KIND.get(m.group(1), fallback) if m else fallback

def iter_records(section):
    """Yield (key, record) sea section una lista o un dict-de-records; saltea escalares/resumenes."""
    if isinstance(section, list):
        for r in section:
            if isinstance(r, dict):
                yield None, r
    elif isinstance(section, dict):
        for k, v in section.items():
            if isinstance(v, dict):
                yield k, v

def _node(nodes, nid, kind=None, label=None, file=None, line=None, conf=None, orphan=False, crit=None):
    """Inserta/actualiza un nodo (merge: conserva file:line, confianza mas debil, criticidad)."""
    if not nid:
        return None
    kind = kind or kind_from_id(nid)
    n = nodes.get(nid)
    if n is None:
        n = {"id": nid, "kind": kind, "label": label or nid.split(":", 1)[-1],
             "file": file, "line": line, "confidence": conf, "orphan": orphan, "criticality": crit}
        nodes[nid] = n
    else:
        if file and not n["file"]:
            n["file"] = file; n["line"] = line
        if conf and n["confidence"] in (None, "EXPLICITA") and conf != "EXPLICITA":
            n["confidence"] = conf
        if crit and not n.get("criticality"):
            n["criticality"] = crit
        if orphan:
            n["orphan"] = True
    return n

def _br_list(registry):
    brs = registry
    if isinstance(brs, dict):
        brs = brs.get("business_rules") or brs.get("rules") or []
    return brs or []

def add_registry(nodes, edges, edge, registry):
    """BRs como nodos + governs (BR->codigo, file-level con overlap) y deps §15.4."""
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
        for ev in br.get("evidence") or []:
            f, ls, le = ev.get("file"), ev.get("line_start"), ev.get("line_end")
            for cn in by_file.get(f, []):
                cl = cn.get("line")
                if cl is None or ls is None or le is None or ls <= cl <= le:
                    edge(nid, cn["id"], "governs")
        for dep in br.get("depends_on") or []:
            edge(nid, "BR:" + dep, "depends_on")
        for pre in br.get("precondition_of") or []:
            edge(nid, "BR:" + pre, "precondition_of")

def add_flows(nodes, edges, edge, flows_data, opmap):
    """Puente flow-level: FLOW:<slug> -> command/path (topología) + -> BR candidatas
    (business_logic). Conecta las islas que el operational_map resumido deja sueltas.
    Schema: flows.<slug>.{map_linkage{command_id,path_ids,criticality_from_map}, business_logic[]}."""
    flows = flows_data.get("flows") if isinstance(flows_data, dict) else None
    if not isinstance(flows, dict):
        return
    paths_by_id = {}
    for _, p in iter_records((opmap or {}).get("paths")):
        if p.get("path_id"):
            paths_by_id[p["path_id"]] = p
    for slug, f in flows.items():
        if not isinstance(f, dict):
            continue
        fid = "FLOW:" + str(slug)
        ml = f.get("map_linkage") or {}
        _node(nodes, fid, "flow", str(slug), crit=ml.get("criticality_from_map"))
        if ml.get("command_id"):
            edge(fid, normalize_id(ml["command_id"], "command"), "realizes")
        for pid in ml.get("path_ids") or []:
            p = paths_by_id.get(pid)
            seq = p.get("sequence") if p else None
            if seq:
                edge(fid, normalize_id(seq[0].get("node"), seq[0].get("kind")), "traces")
        for bl in f.get("business_logic") or []:
            rc = bl.get("rule_candidate_id") if isinstance(bl, dict) else None
            if rc and str(rc).upper().startswith(("BR", "AC", "TC", "INV")):
                ev = (bl.get("evidence") or [{}])[0] if isinstance(bl.get("evidence"), list) else {}
                _node(nodes, "BR:" + str(rc), "business_rule", str(rc),
                      file=ev.get("file"), line=ev.get("line_start"), conf=bl.get("confidence"))
                edge(fid, "BR:" + str(rc), "contains_rule")
        for br in f.get("inherited_brs") or []:
            if isinstance(br, str) and br.upper().startswith(("BR", "AC", "TC", "INV")):
                edge(fid, "BR:" + br, "contains_rule")

def project(opmap, registry=None, flows_data=None):
    """Devuelve (nodes, edges, notes). notes = degradaciones honestas declaradas (§2.6)."""
    nodes, edges, seen, notes, dispatchers = {}, [], set(), [], []
    def edge(src, dst, kind):
        k = (src, dst, kind)
        if src and dst and src != dst and k not in seen:
            seen.add(k); edges.append({"src": src, "dst": dst, "kind": kind})
    opmap = opmap or {}

    # 1. criticality_ranking — fuente autoritativa de nodos (con criticidad)
    for c in opmap.get("criticality_ranking") or []:
        if isinstance(c, dict):
            _node(nodes, normalize_id(c.get("unit_id")), crit=c.get("criticality"))

    # 2. paths.*.sequence — nodos de flujo + calls; commands con entry_point detallado (forma ideal)
    count_only = []
    for key, p in iter_records(opmap.get("paths")):
        seq = p.get("sequence")
        if not seq:
            if p.get("count"):
                count_only.append((key or p.get("path_id") or "paths", p.get("count")))
            continue
        prev = normalize_id(p.get("command_id"), "command") if p.get("command_id") else None
        if prev:
            _node(nodes, prev, "command", conf=p.get("confidence"))
        for step in seq:
            nid = normalize_id(step.get("node"), step.get("kind"))
            _node(nodes, nid, step.get("kind"), file=step.get("file"),
                  line=step.get("line"), conf=p.get("confidence"))
            edge(prev, nid, "calls")
            if step.get("dispatch") == "dynamic":
                dispatchers.append(nid)
            prev = nid
    for key, count in count_only:
        _node(nodes, "SUMMARY:" + str(key), "summary", "%s (%s paths)" % (key, count))

    # 2b. commands en forma ideal (lista de records con command_id+entry_point)
    for _, c in iter_records(opmap.get("commands")):
        if c.get("command_id"):
            ep = c.get("entry_point") or {}
            _node(nodes, normalize_id(c.get("command_id"), "command"), "command",
                  c.get("identifier"), ep.get("file"), ep.get("line_start"), c.get("confidence"))

    # 3. outcomes
    for o in opmap.get("outcomes") or []:
        if isinstance(o, dict):
            _node(nodes, normalize_id(o.get("outcome_id"), o.get("kind") or "terminal_outcome"),
                  "terminal_outcome")

    # 4. handlers: grupos con members -> nodo-grupo + `contains`; dispatcher -> grupo (`dispatch`).
    #    Convierte la relación que el map documenta en prosa (dispatched_by, members) en aristas,
    #    para que los miembros no queden como islas sueltas.
    dispatched_groups = []
    for key, h in iter_records(opmap.get("handlers")):
        members = h.get("members") or []
        if members:
            gid = normalize_id("group:" + str(key), "handler")
            _node(nodes, gid, "handler", str(key))
            for m in members:
                mid = normalize_id(m, "handler")
                _node(nodes, mid, "handler")
                edge(gid, mid, "contains")
            if h.get("dispatched_by"):
                dispatched_groups.append(gid)
        if h.get("handler_id"):
            hid = normalize_id(h.get("handler_id"), "handler")
            _node(nodes, hid, "handler", orphan=bool(h.get("orphan")))
            for cmd in h.get("reachable_from_commands") or []:
                edge(normalize_id(cmd, "command"), hid, "reachable_from")
    for disp in dispatchers:
        for gid in dispatched_groups:
            edge(disp, gid, "dispatch")

    # 5. plugins en forma ideal (record con plugin_id)
    for _, pl in iter_records(opmap.get("plugins")):
        if pl.get("plugin_id"):
            _node(nodes, normalize_id(pl.get("plugin_id"), "plugin"), "plugin",
                  pl.get("name"), conf=pl.get("confidence"))

    # 6. disconnected -> nodo agregado declarado (no dropear)
    for key, dd in iter_records(opmap.get("disconnected")):
        if dd.get("count"):
            _node(nodes, "SUMMARY:disconnected:" + str(key), "summary",
                  "%s (%s, desconectado)" % (key, dd.get("count")), orphan=True)

    # 7. registry (governs file-level) + flows (puente flow<->command/BR).
    if registry is not None:
        add_registry(nodes, edges, edge, registry)
    if flows_data:
        add_flows(nodes, edges, edge, flows_data, opmap)

    nodes.pop(None, None)
    fedges = [e for e in edges if e["src"] in nodes and e["dst"] in nodes]
    # Quitar BR aislados (sin ninguna arista) para no inundar con islas; los conectados (governs
    # o contains_rule de un flow) se conservan.
    deg = {k: 0 for k in nodes}
    for e in fedges:
        deg[e["src"]] += 1; deg[e["dst"]] += 1
    for k in [k for k in list(nodes) if k.startswith("BR:") and deg.get(k, 0) == 0]:
        del nodes[k]
    fedges = [e for e in fedges if e["src"] in nodes and e["dst"] in nodes]

    nbr = len(_br_list(registry)) if registry is not None else 0
    govs = sum(1 for e in fedges if e["kind"] == "governs")
    flow_br = sum(1 for e in fedges if e["kind"] == "contains_rule")
    if nbr and govs == 0 and flow_br == 0:
        notes.append(
            "Registry presente (%d BRs) pero 0 conexiones regla<->codigo: el operational_map modela "
            "a nivel RESUMEN (nodos sin file:line -> governs no aplica) y no hay flows validos que las "
            "vinculen. Re-corre /nexus-extract (con el fix de extract §7.3b) para el vinculo flow-level. "
            "BRs aislados omitidos del grafo." % nbr)
    return nodes, fedges, notes

# ------------------------------------------------------------------ coverage manifest
# DERIVADO de _state.yaml#pipeline (qué skill corrió, status, last_run) — NO seteado a mano.
# "El grafo nunca miente sobre su completitud": una capa no corrida sale `off` con su prereq;
# una capa corrida pero degradada (datos resumidos) sale `off` con la RAZON (§2.6).
COVERAGE_LAYERS = [
    ("esqueleto operacional",    "map",      "operational_map.yaml"),
    ("reglas (BR)",              "registry", "registry/business_rules.yaml"),
    ("trazabilidad BR<->codigo", "extract",  "governs (evidencia §8 file:line)"),
    ("flujos",                   "extract",  "flows.yaml"),
    ("salud / drift",            "sentinel", "drift.yaml"),
]

def derive_coverage(state, nx, govs_count, nbr, flow_br=0):
    pipeline = (state or {}).get("pipeline") or {}
    flows_present = os.path.isfile(os.path.join(nx, "flows.yaml"))
    cov = []
    for layer, skill, artifact in COVERAGE_LAYERS:
        pe = pipeline.get(skill) if isinstance(pipeline.get(skill), dict) else {}
        status = pe.get("status")
        at = pe.get("last_run") or pe.get("last_run_at") or "—"
        ran = (status == "done")
        reason = None
        if not ran:
            reason = "corré /nexus-%s (status: %s)" % (skill, status or "no corrió")
        elif layer.startswith("trazabilidad") and nbr and govs_count == 0 and flow_br == 0:
            ran = False
            reason = ("registry presente (%d BRs) pero el operational_map modela a nivel RESUMEN "
                      "(nodos sin file:line) -> governs no conecta. Vínculo regla<->código pendiente "
                      "a nivel flujo (flow_source del BR <-> flows)." % nbr)
        elif layer.startswith("trazabilidad") and govs_count == 0 and flow_br > 0:
            reason = ("a nivel flujo: %d vínculos flow<->BR (contains_rule). governs file-level no "
                      "aplica (map resumido), pero los flows conectan las reglas." % flow_br)
        elif layer == "flujos" and not flows_present:
            ran = False
            reason = "extract done pero falta flows.yaml en .nexus/"
        cov.append({"layer": layer, "skill": "nexus-" + skill, "artifact": artifact,
                    "ran": bool(ran), "status": status or "—", "at": at, "reason": reason})
    return cov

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
            "handler": "kh", "terminal_outcome": "kt", "business_rule": "kb",
            "summary": "ks", "node": "kn"}

CSS = """
:root{--bg:#0d1117;--panel:#161b22;--panel2:#1c2330;--border:#30363d;--txt:#e6edf3;
--muted:#9da7b3;--accent:#58a6ff;--kc:#f778ba;--ke:#58a6ff;--kv:#d29922;--kp:#bc8cff;
--kh:#3fb950;--kt:#56d4dd;--kb:#e3b341;--ks:#8b949e;--kn:#8b949e;}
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
.cov{display:flex;flex-direction:column;gap:6px;margin-top:6px}
.covitem{background:var(--panel);border:1px solid var(--border);border-radius:8px;padding:8px 12px;font-size:13px}
.covitem .covic{display:inline-block;width:18px;height:18px;line-height:18px;text-align:center;border-radius:50%;font-size:11px;margin-right:8px}
.covon .covic{background:var(--kh);color:#04342c} .covoff .covic{background:transparent;border:1px dashed var(--muted);color:var(--muted)}
.covoff{opacity:.92} .covlayer{font-weight:600} .covskill{color:var(--muted);font-size:11.5px;font-family:Consolas,monospace;margin-left:8px}
.covreason{color:#f0d48a;font-size:12px;margin-top:4px;margin-left:26px}
.chain{display:flex;flex-wrap:wrap;align-items:center;gap:7px;background:var(--panel);
border:1px solid var(--border);border-radius:10px;padding:11px 13px;margin:8px 0}
.node{background:var(--panel2);border:1px solid var(--border);border-radius:7px;padding:6px 10px;
font-size:12.5px;white-space:nowrap;border-left:3px solid var(--kn)}
.node.kc{border-left-color:var(--kc)} .node.ke{border-left-color:var(--ke)}
.node.kv{border-left-color:var(--kv)} .node.kp{border-left-color:var(--kp)}
.node.kh{border-left-color:var(--kh)} .node.kt{border-left-color:var(--kt)}
.node.kb{border-left-color:var(--kb)} .node.ks{border-left-color:var(--ks);border-style:dashed}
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
    for _, p in iter_records((opmap or {}).get("paths")):
        seq = []
        for s in p.get("sequence") or []:
            nid = normalize_id(s.get("node"), s.get("kind"))
            if nid in keep_ids:
                seq.append((nid, s.get("kind")))
        if not seq:
            continue
        cells = []
        cmd = normalize_id(p.get("command_id"), "command") if p.get("command_id") else None
        if cmd in keep_ids:
            cells.append('<span class="node kc">%s</span>' % esc(cmd.split(":", 1)[-1]))
            cells.append('<span class="arr">&rarr;</span>')
        for i, (nid, kind) in enumerate(seq):
            cls = KIND_CLS.get(kind, KIND_CLS.get(kind_from_id(nid), "kn"))
            cells.append('<span class="node %s">%s</span>' % (cls, esc(nid.split(":", 1)[-1])))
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
        crit = (' · <span style="color:var(--kc)">crit:%s</span>' % esc(n["criticality"])) if n.get("criticality") else ""
        parts.append(
            '<div class="card">'
            '<div><span class="cid">%s</span><span class="ck">%s · %s%s</span></div>%s'
            '<div class="links"><div class="col"><h4>&rarr; salientes</h4>%s</div>'
            '<div class="col"><h4>&larr; entrantes (backlinks)</h4>%s</div></div></div>'
            % (esc(n["label"]), esc(n["kind"]), esc(n.get("confidence") or "?"), crit, src,
               chips(out.get(nid, []), False), chips(inn.get(nid, []), True)))
    return "\n".join(parts)

def coverage_html(coverage):
    if not coverage:
        return ""
    rows = []
    for c in coverage:
        ic = "✓" if c["ran"] else "·"
        cls = "covon" if c["ran"] else "covoff"
        reason = ('<div class="covreason">%s</div>' % esc(c["reason"])) if c.get("reason") else ""
        rows.append(
            '<div class="covitem %s"><span class="covic">%s</span>'
            '<span class="covlayer">%s</span><span class="covskill">%s · %s</span>%s</div>'
            % (cls, ic, esc(c["layer"]), esc(c["skill"]), esc(c["at"]), reason))
    return ('<h2>Cobertura del conocimiento <span class="muted">(derivado de _state.yaml#pipeline — '
            'qué skill produjo cada capa)</span></h2>'
            '<div class="cov">%s</div>' % "\n".join(rows))

KIND_COLOR = {"command": "#f778ba", "endpoint": "#58a6ff", "validator": "#d29922",
              "plugin": "#bc8cff", "handler": "#3fb950", "terminal_outcome": "#56d4dd",
              "business_rule": "#e3b341", "flow": "#79c0ff", "summary": "#8b949e", "node": "#8b949e"}

def layout(nodes, edges, width=1040):
    """Layout determinista, consciente de componentes: la cadena CONECTADA (flujo) en bandas por
    profundidad; los nodos AISLADOS (sin aristas) en un grid aparte con espaciado a prueba de
    labels (no se enciman). Mismo dato -> mismas posiciones (reproducible)."""
    flow = ("calls", "reachable_from", "dispatch", "contains", "realizes", "traces")
    adj = {k: 0 for k in nodes}
    for e in edges:
        if e["src"] in adj and e["dst"] in adj:
            adj[e["src"]] += 1; adj[e["dst"]] += 1
    connected = [k for k in nodes if adj[k] > 0]
    islands = [k for k in nodes if adj[k] == 0]

    depth = {k: 0 for k in connected}
    for _ in range(len(connected) + 1):
        changed = False
        for e in edges:
            if e["kind"] in flow and e["src"] in depth and e["dst"] in depth:
                if depth[e["dst"]] < depth[e["src"]] + 1:
                    depth[e["dst"]] = depth[e["src"]] + 1; changed = True
        if not changed:
            break
    bands = {}
    for k in connected:
        bands.setdefault(depth[k], []).append(k)

    pos, y, BAND, PER, CELL = {}, 64, 116, 6, 176
    for d in sorted(bands):
        row = sorted(bands[d], key=lambda k: nodes[k]["label"])
        rows = (len(row) + PER - 1) // PER
        for i, k in enumerate(row):
            per = min(len(row), PER)
            col, r = i % per, i // per
            pos[k] = (round(width * (col + 1) / (per + 1)), y + r * BAND)
        y += BAND * max(1, rows)

    if islands:
        y += 24
        isl = sorted(islands, key=lambda k: (nodes[k]["kind"], nodes[k]["label"]))
        per = min(len(isl), max(4, width // CELL))
        for i, k in enumerate(isl):
            col, r = i % per, i // per
            pos[k] = (round(width * (col + 1) / (per + 1)), y + r * 92)
        y += ((len(isl) + per - 1) // per) * 92
    return pos, width, y + 40

def _radius(n):
    c = (n.get("criticality") or "").lower()
    if c == "critical": return 27
    if c == "high": return 22
    if n["kind"] == "summary": return 15
    return 19

LAYER_COLOR = {"1": "#3fb950", "2": "#58a6ff", "2-rev": "#d29922", "3": "#bc8cff",
               "K": "#f778ba", "meta": "#56d4dd", "companion": "#8b949e", "?": "#8b949e"}

def nexus_skills_graph():
    """Grafo A — las skills de NEXUS desde su frontmatter (layer + requires). Fuente: ~/.claude/skills.
    Nodos = skills (kind = layer); edges = `requires` (dependencia de pipeline)."""
    import glob
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    nodes, edges, seen = {}, [], set()
    def edge(s, d, k):
        if s and d and s != d and (s, d, k) not in seen:
            seen.add((s, d, k)); edges.append({"src": s, "dst": d, "kind": k})
    for p in sorted(glob.glob(os.path.join(root, "skills", "nexus*", "SKILL.md"))):
        txt = open(p, encoding="utf-8", errors="replace").read()
        name = os.path.basename(os.path.dirname(p))
        ml = re.search(r'(?m)^\s*layer:\s*([^\s#]+)', txt)
        layer = ml.group(1) if ml else "companion"
        mr = re.search(r'(?m)^\s*requires:\s*(.+)$', txt)
        reqs = re.findall(r'nexus-[a-z-]+', mr.group(1)) if mr else []
        nodes[name] = {"id": name, "kind": layer, "label": name.replace("nexus-", ""),
                       "file": None, "line": None, "confidence": None, "orphan": False,
                       "criticality": None}
        for r in reqs:
            edge(name, r, "requires")
    edges = [e for e in edges if e["src"] in nodes and e["dst"] in nodes]
    return nodes, edges

def _payload(nodes, edges, color_fn):
    """Corre layout + arma la lista de nodos con x,y,r,color para el viewer."""
    pos, W, H = layout(nodes, edges)
    dn = []
    for k, n in nodes.items():
        x, y = pos.get(k, (W // 2, 40))
        dn.append({"id": k, "label": n["label"], "kind": n["kind"],
                   "confidence": n.get("confidence"), "criticality": n.get("criticality"),
                   "file": n.get("file"), "line": n.get("line"), "orphan": bool(n.get("orphan")),
                   "x": x, "y": y, "r": _radius(n), "color": color_fn(n)})
    return {"nodes": dn, "edges": edges, "w": W, "h": H}

INT_CSS = """
.gwrap{position:relative;background:var(--panel);border:1px solid var(--border);border-radius:12px;padding:8px;margin:10px 0}
svg#map{display:block;width:100%;height:auto;background:transparent}
.ge{transition:opacity .15s,stroke-width .15s}
.gl{font-size:11px;text-anchor:middle;fill:var(--muted);pointer-events:none}
.gn{cursor:pointer} .gc{transition:stroke-width .15s,opacity .15s}
.gn.sel .gc{stroke-width:3.5} .gn.dim{opacity:.13} .gn.dim .gl{opacity:.35}
.gn.pulse .gc{animation:gpulse 1.1s ease-out 2}
@keyframes gpulse{0%{stroke-width:1.6}45%{stroke-width:6.5}100%{stroke-width:1.6}}
.toolbar{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:6px 0 4px}
.legend{display:flex;gap:6px;flex-wrap:wrap;flex:1}
.lchip{display:inline-flex;align-items:center;gap:6px;font-size:11.5px;padding:3px 9px;border:1px solid var(--border);
border-radius:999px;cursor:pointer;color:var(--muted);user-select:none}
.lchip.on{background:var(--panel2);color:var(--txt)} .lchip .d{width:9px;height:9px;border-radius:50%}
.tbtn{font:inherit;font-size:12px;color:var(--txt);background:transparent;border:1px solid var(--border);border-radius:7px;padding:4px 10px;cursor:pointer}
.tbtn:hover{background:var(--panel2)}
.gtabs{display:flex;gap:8px;margin:6px 0 10px}
.gtab{font:inherit;font-size:13.5px;color:var(--muted);background:var(--panel);border:1px solid var(--border);border-radius:8px;padding:7px 15px;cursor:pointer}
.gtab.on{color:var(--txt);background:var(--panel2);border-color:var(--accent)}
.detail{min-height:54px;margin-top:8px;background:var(--panel2);border:1px solid var(--border);border-radius:10px;padding:11px 13px;font-size:13px}
.detail .dname{font-weight:600;font-size:14px;font-family:Consolas,monospace}
.detail .dsrc{color:var(--muted);font-size:11.5px;font-family:Consolas,monospace;margin:3px 0 6px}
.detail .badge{display:inline-block;font-size:11px;padding:2px 8px;border-radius:6px;background:var(--panel);border:1px solid var(--border);margin:0 5px 5px 0}
.detail .dcol{display:inline-block;vertical-align:top;min-width:200px;margin-right:18px}
.detail h5{margin:6px 0 3px;font-size:10.5px;text-transform:uppercase;letter-spacing:.4px;color:var(--muted)}
.detail .lk{display:inline-block;background:var(--panel);border:1px solid var(--border);border-radius:6px;padding:2px 7px;margin:2px 3px 2px 0;font-size:12px}
.detail .lk .rel{color:var(--accent);font-size:10px} .detail .none{color:var(--muted);font-style:italic;font-size:12px}
body.light{--bg:#faf9f5;--panel:#ffffff;--panel2:#f1efe8;--border:#dcd8cc;--txt:#1f1e1b;--muted:#6f6e68;--accent:#185fa5;}
body.light{background:var(--bg);color:var(--txt)}
"""

JS_ENGINE = r'''
(function(){
  const svg=document.getElementById('map'), det=document.getElementById('detail'), leg=document.getElementById('legend');
  const REL={calls:['llama','llamado por'],reachable_from:['alcanza','alcanzado desde'],governs:['gobierna','gobernado por'],depends_on:['depende de','requerido por'],precondition_of:['precondicion de','tiene precondicion'],dispatch:['despacha a','despachado por'],contains:['contiene','parte de'],realizes:['realiza','realizado por'],traces:['traza','trazado en'],contains_rule:['incluye regla','en el flujo'],requires:['requiere','requerido por']};
  const GOV=new Set(['governs','depends_on','precondition_of','contains_rule']);
  const trunc=s=>{s=''+s; return s.length>20?s.slice(0,19)+'…':s;};
  const E=s=>(s==null?'':(''+s)).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  const css=id=>(window.CSS&&CSS.escape)?CSS.escape(id):(''+id);
  let cur='b', G=GRAPHS[cur], byId={}, out={}, inn={}, sel=null, filter=null;
  function index(){byId={};out={};inn={};G.nodes.forEach(n=>byId[n.id]=n);
    G.edges.forEach(e=>{(out[e.src]=out[e.src]||[]).push([e.dst,e.kind]);(inn[e.dst]=inn[e.dst]||[]).push([e.src,e.kind]);});}
  function neigh(id){const s=new Set([id]);(out[id]||[]).forEach(a=>s.add(a[0]));(inn[id]||[]).forEach(a=>s.add(a[0]));return s;}
  function dash(n){return n.confidence==='INFERIDA'?'5 3':((n.confidence==='HIPOTESIS'||n.confidence==='CONDICIONAL')?'2 3':'');}
  function render(){
    svg.setAttribute('viewBox','0 0 '+G.w+' '+G.h);
    let s='';
    G.edges.forEach(e=>{const a=byId[e.src],b=byId[e.dst]; if(!a||!b)return; const g=GOV.has(e.kind);
      s+='<line class="ge" data-f="'+E(e.src)+'" data-t="'+E(e.dst)+'" x1="'+a.x+'" y1="'+a.y+'" x2="'+b.x+'" y2="'+b.y+'" stroke="'+(g?'#e3b341':'#5a6b7a')+'" stroke-width="1" stroke-dasharray="'+(g?'4 4':'')+'" opacity="'+(g?'.55':'.45')+'"/>';});
    G.nodes.forEach(n=>{const orph=n.orphan?'<circle cx="'+(n.x+n.r*0.7)+'" cy="'+(n.y-n.r*0.7)+'" r="4" fill="#d29922"/>':'';
      s+='<g class="gn" data-id="'+E(n.id)+'"><title>'+E(n.label)+'</title><circle class="gc" cx="'+n.x+'" cy="'+n.y+'" r="'+n.r+'" fill="'+n.color+'22" stroke="'+n.color+'" stroke-width="1.6" stroke-dasharray="'+dash(n)+'"/>'+orph+'<text class="gl" x="'+n.x+'" y="'+(n.y+n.r+13)+'">'+E(trunc(n.label))+'</text></g>';});
    svg.innerHTML=s; wire(); if(sel&&byId[sel]){const g=svg.querySelector('[data-id="'+css(sel)+'"]'); if(g)g.classList.add('sel');}
  }
  function dim(set){
    svg.querySelectorAll('.gn').forEach(g=>{const id=g.getAttribute('data-id');
      let vis=true; if(set)vis=set.has(id); else if(filter)vis=(byId[id].kind===filter);
      g.classList.toggle('dim',!vis);});
    svg.querySelectorAll('.ge').forEach(l=>{const inc=set&&set.has(l.getAttribute('data-f'))&&set.has(l.getAttribute('data-t'));
      l.setAttribute('opacity',inc?'.95':'.4'); l.setAttribute('stroke-width',inc?'1.8':'1');});
  }
  function chips(adj,back){ if(!adj||!adj.length)return '<span class="none">—</span>';
    const seen={}; let h='';
    adj.forEach(a=>{const k=a[0]+'|'+a[1]; if(seen[k])return; seen[k]=1;
      const lab=(REL[a[1]]||['',''])[back?1:0]||a[1]; const t=byId[a[0]]; const nm=t?t.label:a[0].split(':').pop();
      h+='<span class="lk"><span class="rel">'+E(lab)+'</span> '+E(nm)+'</span>';}); return h;}
  function detail(n){
    const src=n.file?'<div class="dsrc">'+E(n.file)+(n.line?':'+E(n.line):'')+'</div>':'';
    const crit=n.criticality?'<span class="badge" style="color:#f778ba">crit: '+E(n.criticality)+'</span>':'';
    const orph=n.orphan?'<span class="badge" style="color:#d29922">orphan</span>':'';
    det.innerHTML='<div class="dname">'+E(n.label)+'</div>'+src+
      '<div><span class="badge">'+E(n.kind)+'</span><span class="badge">'+E(n.confidence||'?')+'</span>'+crit+orph+'</div>'+
      '<div class="dcol"><h5>&rarr; salientes</h5>'+chips(out[n.id],false)+'</div>'+
      '<div class="dcol"><h5>&larr; entrantes (backlinks)</h5>'+chips(inn[n.id],true)+'</div>';
  }
  function wire(){
    svg.querySelectorAll('.gn').forEach(g=>{const id=g.getAttribute('data-id'),n=byId[id];
      g.onmouseenter=()=>dim(neigh(id)); g.onmouseleave=()=>dim(null);
      g.onclick=()=>{svg.querySelectorAll('.gn').forEach(x=>x.classList.remove('sel'));g.classList.add('sel');sel=id;detail(n);};});
  }
  function legend(){
    const kinds=[...new Set(G.nodes.map(n=>n.kind))].sort();
    let h='<span class="lchip on" data-k="*">todo</span>';
    kinds.forEach(k=>{const c=(G.nodes.find(n=>n.kind===k)||{}).color||'#888';
      h+='<span class="lchip" data-k="'+E(k)+'"><span class="d" style="background:'+c+'"></span>'+E(k)+'</span>';});
    leg.innerHTML=h;
    leg.querySelectorAll('.lchip').forEach(c=>c.onclick=()=>{const k=c.getAttribute('data-k');
      leg.querySelectorAll('.lchip').forEach(x=>x.classList.remove('on')); c.classList.add('on');
      filter=(k==='*')?null:k; dim(null);});
  }
  function switchTo(key){ if(!GRAPHS[key])return; cur=key; G=GRAPHS[cur]; sel=null; filter=null;
    document.querySelectorAll('.gtab').forEach(t=>t.classList.toggle('on',t.getAttribute('data-g')===key));
    det.innerHTML='Pasá el cursor sobre un nodo · clic para su ficha.';
    index(); legend(); render();
  }
  document.querySelectorAll('.gtab').forEach(t=>t.onclick=()=>switchTo(t.getAttribute('data-g')));
  const tb=document.getElementById('themeBtn'); if(tb)tb.onclick=()=>document.body.classList.toggle('light');
  const cb=document.getElementById('changeBtn'); if(cb)cb.onclick=()=>{if(!G.nodes.length)return;
    const n=G.nodes[Math.floor(Math.random()*G.nodes.length)];
    const g=svg.querySelector('[data-id="'+css(n.id)+'"]'); if(g){g.classList.add('pulse');setTimeout(()=>g.classList.remove('pulse'),2300);} sel=n.id; detail(n);};
  switchTo('b');
})();
'''

def build_html(project_name, scope_info, nodes, edges, out, inn, sig, opmap, notes=None, coverage=None, graph_a=None):
    scope_kind, scope_val = scope_info
    payload_b = _payload(nodes, edges, lambda n: KIND_COLOR.get(n["kind"], "#8b949e"))
    payload_a = graph_a or {"nodes": [], "edges": [], "w": 900, "h": 200}
    graphs = {"b": payload_b, "a": payload_a}
    scope_lbl = "todo el sistema" if scope_kind == "all" else "comando %s" % scope_val
    doc = ["<!DOCTYPE html>", '<html lang="es"><head>', '<meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width, initial-scale=1.0">',
           '<meta name="generator" content="nexus/tools/gen_project_graph.py">',
           '<meta name="nexus-project-graph-signature" content="%s">' % sig,
           "<title>NEXUS — Grafo: %s</title>" % esc(project_name),
           "<style>%s%s</style>" % (CSS, INT_CSS), "</head><body>",
           '<!-- nexus-project-graph-signature: %s -->' % sig,
           "<header><div class='wrap'>",
           '<h1>NEXUS — Doble grafo <span class="ver">%s</span></h1>' % esc(project_name),
           '<p>Dos grafos: el <b>proyecto</b> (derivado del operational_map + registry + flows) y '
           '<b>NEXUS</b> (las 25 skills por su frontmatter). Scope proyecto: <b>%s</b>. '
           'Hover enfoca vecinos; clic = ficha (backlinks).</p>' % esc(scope_lbl),
           '<p class="muted">proyecto: %d nodos · %d edges &nbsp;|&nbsp; NEXUS: %d skills · %d requires</p>'
           % (len(nodes), len(edges), len(payload_a["nodes"]), len(payload_a["edges"])),
           "</div></header>", "<main class='wrap'>"]
    doc.append(coverage_html(coverage))
    for note in (notes or []):
        doc.append('<div class="warn">⚠ degradacion honesta (§2.6): %s</div>' % esc(note))
    if scope_kind == "all" and len(nodes) > HAIRBALL_WARN:
        doc.append('<div class="warn">Scope <code>all</code> con %d nodos (umbral %d). Acota con '
                   '<code>--scope command:&lt;id&gt;</code>.</div>' % (len(nodes), HAIRBALL_WARN))
    doc.append('<div class="gtabs"><button class="gtab on" data-g="b">Grafo Proyecto</button>'
               '<button class="gtab" data-g="a">Grafo NEXUS (skills)</button></div>')
    doc.append('<div class="gwrap"><div class="toolbar"><div class="legend" id="legend"></div>'
               '<button class="tbtn" id="themeBtn">tema</button>'
               '<button class="tbtn" id="changeBtn">simular cambio</button></div>'
               '<svg id="map" viewBox="0 0 900 400" role="img"></svg>'
               '<div class="detail" id="detail">Pasá el cursor sobre un nodo · clic para su ficha.</div></div>')
    doc.append("</main>")
    doc.append('<footer>Proyecto: derivado de <code>.nexus/</code> · NEXUS: <code>skills/nexus*/SKILL.md</code> · '
               'firma <span class="sig">%s</span> · <code>gen_project_graph.py --project &lt;ruta&gt; --write</code></footer>' % sig)
    doc.append('<script>const GRAPHS=%s;</script>' % json.dumps(graphs, ensure_ascii=False))
    doc.append("<script>%s</script>" % JS_ENGINE)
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
    flows_path = os.path.join(nx, "flows.yaml")
    flows_data = load_yaml(flows_path)
    nodes, edges, notes = project(opmap, registry, flows_data)
    nodes, edges, scope_info = scope_filter(nodes, edges, a["scope"], opmap)
    out, inn = adjacency(nodes, edges)
    sig = signature(nodes, edges)
    state = load_yaml(os.path.join(nx, "_state.yaml"))
    govs = sum(1 for e in edges if e["kind"] == "governs")
    flow_br = sum(1 for e in edges if e["kind"] == "contains_rule")
    nbr = len(_br_list(registry)) if registry is not None else 0
    coverage = derive_coverage(state, nx, govs, nbr, flow_br)
    if os.path.isfile(flows_path) and flows_data is None:
        notes.append("flows.yaml presente pero NO parseable (YAML malformado — bug sistemico de "
                     "nexus-extract: excerpts de codigo sin escapar como block-scalar). El vinculo "
                     "flow-level que conectaria las islas no esta disponible hasta corregir el "
                     "artefacto o el extract. Afecta a TODOS los proyectos verificados.")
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

    a_nodes, a_edges = nexus_skills_graph()
    graph_a = _payload(a_nodes, a_edges, lambda n: LAYER_COLOR.get(n["kind"], "#8b949e"))
    doc = build_html(os.path.basename(os.path.abspath(a["project"])) or "proyecto",
                     scope_info, nodes, edges, out, inn, sig, opmap, notes, coverage, graph_a)
    for path, data in ((outfile, doc),
                       (jsonfile, json.dumps({"signature": sig, "scope": a["scope"],
                                              "meta": {"coverage": coverage},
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
