#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NEXUS — token audit (motor). Read-only. Mide DONDE se van los tokens.

Fuente de datos: los transcripts JSONL de Claude Code en ~/.claude/projects/*/*.jsonl
(cada turno assistant trae message.usage con input/output/cache; los registros traen
attributionSkill / attributionMcpServer / hookCount). NO instrumenta nada: la medicion
es retroactiva sobre lo ya registrado. "No puedes reducir lo que no mediste."

Estilo B2: medir primero, cortar despues. Este tool es el paso 1 del catalogo
(nexus-token-audit) en forma de engine; el wrapper de skill es un paso posterior gated.

Uso:
  python nexus/tools/token_audit.py                  # reporte global a consola
  python nexus/tools/token_audit.py --project asistente-voz   # filtra por substring del path
  python nexus/tools/token_audit.py --include-subagents       # cuenta tambien subagents/*.jsonl
  python nexus/tools/token_audit.py --limit 15                # top-N en rankings
  python nexus/tools/token_audit.py --md nexus/token_audit_report.md   # escribe reporte md
"""
import os, sys, json, glob, collections

def toplevel():
    import subprocess
    try:
        r = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    except Exception:
        pass
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ROOT = toplevel()
CATS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")

def parse_args(argv):
    o = {"project": None, "subagents": False, "limit": 12, "md": None}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--project": o["project"] = argv[i+1]; i += 2
        elif a == "--include-subagents": o["subagents"] = True; i += 1
        elif a == "--limit": o["limit"] = int(argv[i+1]); i += 2
        elif a == "--md": o["md"] = argv[i+1]; i += 2
        else: i += 1
    return o

def transcripts(opt):
    pats = [os.path.join(ROOT, "projects", "*", "*.jsonl")]
    if opt["subagents"]:
        pats.append(os.path.join(ROOT, "projects", "*", "*", "subagents", "*.jsonl"))
    files = []
    for p in pats:
        files += glob.glob(p)
    if opt["project"]:
        files = [f for f in files if opt["project"].lower() in f.lower()]
    return sorted(set(files))

def usage_of(o):
    m = o.get("message") or {}
    return m.get("usage") if isinstance(m, dict) else None

def human(n):
    n = float(n)
    for u in ("", "K", "M", "B"):
        if abs(n) < 1000: return ("%.1f%s" % (n, u)).replace(".0", "")
        n /= 1000
    return "%.1fT" % n

def audit(opt):
    files = transcripts(opt)
    tot = collections.Counter()
    by_skill = collections.Counter()        # output_tokens atribuidos a una skill
    by_mcp = collections.Counter()          # output_tokens atribuidos a un MCP server
    by_session = collections.Counter()      # output_tokens por sesion (proxy de trabajo)
    by_project = collections.Counter()      # cache_read por proyecto (proxy de peso de contexto)
    ctx_per_turn = []                        # input-side tokens por turno (peso de contexto)
    turns = hook_turns = hook_errors = attachments = 0
    sessions = set()

    for fp in files:
        proj = os.path.basename(os.path.dirname(fp))
        sess = os.path.splitext(os.path.basename(fp))[0]
        try:
            with open(fp, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line: continue
                    try: o = json.loads(line)
                    except Exception: continue
                    if o.get("type") == "attachment": attachments += 1
                    if o.get("hookCount"): hook_turns += 1
                    if o.get("hookErrors"): hook_errors += 1
                    u = usage_of(o)
                    if not u: continue
                    turns += 1; sessions.add(fp)
                    for k in CATS:
                        tot[k] += u.get(k, 0) or 0
                    inp = (u.get("input_tokens", 0) or 0) + \
                          (u.get("cache_creation_input_tokens", 0) or 0) + \
                          (u.get("cache_read_input_tokens", 0) or 0)
                    ctx_per_turn.append(inp)
                    out = u.get("output_tokens", 0) or 0
                    by_session[(proj, sess)] += out
                    by_project[proj] += (u.get("cache_read_input_tokens", 0) or 0)
                    sk = o.get("attributionSkill")
                    if sk: by_skill[sk] += out
                    mc = o.get("attributionMcpServer")
                    if mc: by_mcp[mc] += out
        except Exception:
            continue

    billable_in = sum(tot[k] for k in CATS if k != "output_tokens")
    cache_ratio = 100 * tot["cache_read_input_tokens"] / max(1, billable_in)
    ctx_per_turn.sort()
    def pct(p):
        if not ctx_per_turn: return 0
        return ctx_per_turn[min(len(ctx_per_turn)-1, int(p*len(ctx_per_turn)))]
    return {
        "files": len(files), "turns": turns, "sessions": len(sessions),
        "tot": tot, "cache_ratio": cache_ratio,
        "ctx_avg": (sum(ctx_per_turn)//max(1, len(ctx_per_turn))),
        "ctx_p50": pct(0.5), "ctx_p90": pct(0.9),
        "by_skill": by_skill, "by_mcp": by_mcp,
        "by_session": by_session, "by_project": by_project,
        "hook_turns": hook_turns, "hook_errors": hook_errors, "attachments": attachments,
        "opt": opt,
    }

def render(r):
    o = r["opt"]; lim = o["limit"]; L = []
    L.append("# NEXUS token audit")
    scope = ("proyecto~'%s'" % o["project"]) if o["project"] else "todos los proyectos"
    L.append("scope: %s%s  ·  %d transcripts  ·  %d turnos con usage  ·  %d sesiones"
             % (scope, " (+subagents)" if o["subagents"] else "", r["files"], r["turns"], r["sessions"]))
    L.append("")
    L.append("## 1. Donde se van los tokens (input-side vs generacion)")
    t = r["tot"]
    for k in CATS:
        L.append("  %-30s %14d  (%s)" % (k, t[k], human(t[k])))
    L.append("  %-30s %14.1f%%" % ("cache hit ratio (read/in)", r["cache_ratio"]))
    L.append("")
    L.append("## 2. Peso de contexto por turno  <- LA PALANCA")
    L.append("  (input + cache_creation + cache_read re-leido en cada turno assistant)")
    L.append("  avg %s/turno  ·  p50 %s  ·  p90 %s"
             % (human(r["ctx_avg"]), human(r["ctx_p50"]), human(r["ctx_p90"])))
    L.append("  Interpretacion: output total = %s; el costo dominante es RE-LEER contexto," % human(t["output_tokens"]))
    L.append("  no generar. Reducir = inyectar/cargar menos por turno (context-budget / Sparse §15.2).")
    L.append("")
    L.append("## 3. Atribucion por MCP server (output_tokens)")
    if r["by_mcp"]:
        for s, v in r["by_mcp"].most_common(lim):
            L.append("  %-32s %12d  (%s)" % (s, v, human(v)))
    else:
        L.append("  (sin atribucion MCP)")
    L.append("")
    L.append("## 4. Atribucion por skill (output_tokens)  [PARCIAL: solo turnos con skill activa]")
    if r["by_skill"]:
        for s, v in r["by_skill"].most_common(lim):
            L.append("  %-32s %12d  (%s)" % (s, v, human(v)))
    else:
        L.append("  (sin atribucion de skill en el scope)")
    L.append("")
    L.append("## 5. Overhead de hooks / inyeccion de contexto")
    L.append("  turnos con hooks: %d  ·  turnos con hook ERRORS: %d  ·  attachments (inyecciones): %d"
             % (r["hook_turns"], r["hook_errors"], r["attachments"]))
    L.append("")
    L.append("## 6. Top sesiones por output_tokens (donde paso el trabajo)")
    for (proj, sess), v in r["by_session"].most_common(lim):
        L.append("  %-44s %10d  (%s)" % (proj[:44], v, human(v)))
    L.append("")
    L.append("## 7. Top proyectos por cache_read (peso de contexto acumulado)")
    for proj, v in r["by_project"].most_common(lim):
        L.append("  %-44s %14d  (%s)" % (proj[:44], v, human(v)))
    L.append("")
    L.append("nota: tokens, no costo. Convertir a $ exige pricing vigente del modelo (skill claude-api).")
    return "\n".join(L)

def main():
    opt = parse_args(sys.argv[1:])
    r = audit(opt)
    report = render(r)
    print(report)
    if opt["md"]:
        path = opt["md"] if os.path.isabs(opt["md"]) else os.path.join(ROOT, opt["md"])
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            f.write("```\n" + report + "\n```\n")
        os.replace(tmp, path)
        print("\n[token_audit] reporte escrito en %s" % opt["md"])
    return 0

if __name__ == "__main__":
    sys.exit(main())
