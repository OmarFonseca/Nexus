#!/usr/bin/env python3
# NEXUS framework consistency guard (complemento de check-encoding.py).
#
# Enforcea MECANICAMENTE los acoplamientos cross-archivo que es facil olvidar al editar
# CORE o una skill — "actualizar CORE/otra skill cuando se modifica algo" deja de depender
# de la memoria. Bloquea el commit (exit 1) ante drift. Determinista, sin LLM.
#
# Checks:
#   C1  version sync     — CORE version == cada nexus_core_version/titulo/Comply de cada skill canonica
#   C2  catalogo         — #SKILL.md declarado en CORE 5 == instaladas; filas 16.1+16.2 == canonical
#   C3  routing parity   — skills en CORE 24.1 == tabla de routing del template en nexus-prepare 4.1
#   C4  umbrales ASCII   — sin simbolos Unicode de comparacion (>= <= !=) en CORE/skills (CORE 19)
#   C5  contract files   — cada *.contract.md referenciado en CORE 5 existe en disco
#   C6  skill diagram    — nexus/NEXUS_diagrama_flujo.html al dia con el inventario de skills
#
# Run: python hooks/check-consistency.py    (escanea el working tree; exit 1 si hay drift)
# Bypass deliberado: git commit --no-verify
import os, re, sys, glob, subprocess

def toplevel():
    try:
        r = subprocess.run(["git", "rev-parse", "--show-toplevel"],
                           capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    except Exception:
        pass
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ROOT = toplevel()
CORE = os.path.join(ROOT, "nexus", "CORE.md")
SKILLS_GLOB = os.path.join(ROOT, "skills", "*", "SKILL.md")

VER = re.compile(r"\b(\d+\.\d+\.\d+)\b")
fails = []      # bloquean el commit
warns = []      # informativos (parser no encontro la estructura — no bloquea)

def rd(p):
    with open(p, encoding="utf-8") as f:
        return f.read()

def section(text, start_anchor, *end_anchors):
    i = text.find(start_anchor)
    if i < 0:
        return None
    j = len(text)
    for a in end_anchors:
        k = text.find(a, i + len(start_anchor))
        if 0 <= k < j:
            j = k
    return text[i:j]

# ---------------------------------------------------------------- CORE version
core = rd(CORE)
m = re.search(r"(?m)^version:\s*(\d+\.\d+\.\d+)", core)
if not m:
    print("[consistency] FATAL: no encontre 'version:' en CORE.md", file=sys.stderr)
    sys.exit(1)
CORE_VER = m.group(1)

# C1a — CORE header version == stamp interno del cuerpo (nexus_core_version en 5 schema)
body_stamps = re.findall(r"(?m)^\s*nexus_core_version:\s*(\d+\.\d+\.\d+)", core)
for s in body_stamps:
    if s != CORE_VER:
        fails.append(f"C1 CORE: stamp interno nexus_core_version={s} != version={CORE_VER}")
        break

# ------------------------------------------------------- inventario de skills
skill_files = sorted(glob.glob(SKILLS_GLOB))
canonical, companions = [], []
for p in skill_files:
    name = os.path.basename(os.path.dirname(p))
    txt = rd(p)
    if re.search(r"(?m)^\s*nexus_core_version:", txt):
        canonical.append((name, p, txt))   # tiene contrato -> pipeline o Capa K
    else:
        companions.append(name)             # companion (anclaje, atlas, las-4) o alias (nexus)

# C1b — cada skill canonica sincronizada con CORE_VER
for name, p, txt in canonical:
    seen = set()
    for mt in re.finditer(r"nexus_core_version:\s*(\d+\.\d+\.\d+)", txt):
        seen.add(mt.group(1))
    # titulo "# NEXUS-X vA.B.C" y "Comply with NEXUS-CORE vA.B.C"
    for mt in re.finditer(r"NEXUS(?:-CORE|-[A-Z]+)?\s+v(\d+\.\d+\.\d+)", txt):
        seen.add(mt.group(1))
    bad = sorted(v for v in seen if v != CORE_VER)
    if bad:
        fails.append(f"C1 {name}: version(es) {bad} != CORE {CORE_VER} (bumpeaste CORE y olvidaste esta skill)")

# C2 — conteo de catalogo declarado en CORE 5 (la linea cuenta la FAMILIA nexus-*/:
# 20 canonical + companion nexus-anclaje + alias nexus; atlas/las-4 son companions de
# Claude Code, NO familia nexus-*, y NO entran en ese conteo — viven en 16.3).
def _is_nexus_family(p):
    nm = os.path.basename(os.path.dirname(p))
    return nm == "nexus" or nm.startswith("nexus-")
nexus_family = [p for p in skill_files if _is_nexus_family(p)]
installed_total = len(nexus_family)
mcount = re.search(r"~/\.claude/skills/nexus-\*/\s*#\s*(\d+)\s+SKILL\.md", core)
if not mcount:
    warns.append("C2: no encontre la linea de conteo de skills en CORE 5 (parser) — revisar a mano")
else:
    declared = int(mcount.group(1))
    if declared != installed_total:
        fam_companions = sorted(os.path.basename(os.path.dirname(p)) for p in nexus_family
                                if (os.path.basename(os.path.dirname(p)), 0) not in
                                [(n, 0) for n, _, _ in canonical])
        fails.append(f"C2 catalogo: CORE 5 declara {declared} SKILL.md (familia nexus-*), hay "
                     f"{installed_total} (canonical={len(canonical)} + companion/alias={fam_companions}) "
                     f"— instalaste/quitaste una skill y olvidaste el conteo de CORE 5")

# C2b — filas de 16.1 + 16.2 == set canonical instalado (EXCLUYE 16.3 companions)
sec16 = section(core, "## 16. Skill Set", "### 16.3", "## 17.")
if sec16:
    rows = set(re.findall(r"\|\s*`(nexus-[a-z-]+)`", sec16))
    canon_names = {n for n, _, _ in canonical}
    missing = canon_names - rows           # instalada pero NO en la tabla
    extra = rows - canon_names             # en la tabla pero NO instalada
    if missing:
        fails.append(f"C2b: skills canonical SIN fila en CORE 16.1/16.2: {sorted(missing)} "
                     f"(instalaste/editaste una skill y olvidaste registrarla en CORE)")
    if extra:
        fails.append(f"C2b: filas en CORE 16.1/16.2 sin skill instalada: {sorted(extra)}")
else:
    warns.append("C2b: no encontre la seccion 16 en CORE (parser)")

# C3 — routing parity: CORE 24.1 vs template en nexus-prepare 4.1
sec241 = section(core, "### 24.1", "### 24.2")
prep = None
for n, p, txt in canonical:
    if n == "nexus-prepare":
        prep = txt
if sec241 and prep:
    core_routes = set(re.findall(r"/(nexus-[a-z-]+)", sec241))
    prep_tpl = section(prep, "## NEXUS — Framework activo", "*Gestionado por nexus-prepare")
    if prep_tpl:
        prep_routes = set(re.findall(r"/(nexus-[a-z-]+)", prep_tpl))
        only_core = core_routes - prep_routes
        only_prep = prep_routes - core_routes
        if only_core or only_prep:
            fails.append(f"C3 routing: CORE 24.1 y el template de nexus-prepare 4.1 difieren "
                         f"(solo en CORE: {sorted(only_core)} · solo en prepare: {sorted(only_prep)})")
    else:
        warns.append("C3: no encontre el bloque del template en nexus-prepare (parser)")
else:
    warns.append("C3: no encontre CORE 24.1 o nexus-prepare (parser)")

# C4 — umbrales ASCII (CORE 19): sin >= <= != Unicode en CORE/skills
UNI = {"≥": ">=", "≤": "<=", "≠": "!="}
for p in [CORE] + [pp for _, pp, _ in canonical]:
    txt = rd(p)
    for ln, line in enumerate(txt.split("\n"), 1):
        for u in UNI:
            if u in line:
                rel = os.path.relpath(p, ROOT).replace("\\", "/")
                fails.append(f"C4 {rel}:{ln}: comparador Unicode '{u}' — usar ASCII '{UNI[u]}' (CORE 19)")
                break

# C5 — contract files referenciados en CORE 5 existen
for cf in set(re.findall(r"([a-z_]+\.contract\.md)", core)):
    if not os.path.isfile(os.path.join(ROOT, "nexus", cf)):
        fails.append(f"C5: CORE referencia {cf} pero no existe en nexus/ "
                     f"(moviste un schema a un contract file y olvidaste crearlo)")

# C6 — diagrama de skills al dia (generado desde el inventario por gen_skill_diagram.py).
# Stale -> bloquea: editar/crear/quitar una skill sin regenerar el diagrama no debe pasar.
GEN = os.path.join(ROOT, "nexus", "tools", "gen_skill_diagram.py")
if os.path.isfile(GEN):
    try:
        r = subprocess.run([sys.executable, GEN, "--check"], capture_output=True, text=True)
        if r.returncode == 3:
            fails.append("C6 diagrama: nexus/NEXUS_diagrama_flujo.html desfasado del inventario de "
                         "skills — regenera con: python nexus/tools/gen_skill_diagram.py --write")
        elif r.returncode == 2:
            warns.append("C6 diagrama: nexus/NEXUS_diagrama_flujo.html no existe — "
                         "genera con: python nexus/tools/gen_skill_diagram.py --write")
        elif r.returncode != 0:
            warns.append("C6 diagrama: gen_skill_diagram.py --check devolvio %s (%s)"
                         % (r.returncode, (r.stdout or r.stderr).strip()[:120]))
    except Exception as e:
        warns.append("C6 diagrama: no pude correr gen_skill_diagram.py (%s)" % e)
else:
    warns.append("C6 diagrama: falta nexus/tools/gen_skill_diagram.py (parser)")

# C7 — esquema de fichas (bugs y huecos): dos reglas que salieron de romperlas en vivo.
#
# C7a  Un verificador debe EMITIR SALIDA al pasar. `rc 0` sin nada escrito no distingue "el
#      defecto no se reproduce" de "el comando no corrio": medido el 2026-08-27, un comando mal
#      formado en Windows devuelve 0 con stdout y stderr vacios. El runner ya lo trata como
#      NO_VERIFICABLE; aca se avisa al AUTOR, cuando todavia puede elegir otro comando.
#
# C7b  Una precondicion prueba la dependencia QUE CUELGA, no un proxy suyo. Caso real del mismo
#      dia: `test -f .env` como guarda de un repro que se colgaba por Langfuse — el `.env` existia,
#      la guarda pasaba y el verificador se colgaba igual. Una guarda que no mide lo que frena da
#      la sensacion de estar protegido, que es peor que no tenerla.
FORMAS_SILENCIOSAS = ("test -f", "test -d", "test -e", "grep -q", "[ -f", "[ -e", "[ -d")
fichas_docs = os.path.join(ROOT, "docs", "bugs")
if os.path.isdir(fichas_docs):
    for _fn in sorted(os.listdir(fichas_docs)):
        if not _fn.endswith(".md"):
            continue
        try:
            _txt = rd(os.path.join(fichas_docs, _fn))
        except Exception:
            continue
        _fm = _txt.split("---")[1] if _txt.startswith("---") else ""
        _mv = re.search(r"^verificador:\s*(.+)$", _fm, re.M)
        _ver = _mv.group(1).strip() if _mv else ""
        if _ver and _ver != "null":
            _base = _ver.split("#")[0].strip().strip('"')
            if any(_base.startswith(f) or f" {f}" in _base for f in FORMAS_SILENCIOSAS):
                warns.append(
                    f"C7a ficha {_fn}: el verificador usa una forma tipicamente SILENCIOSA "
                    f"({_base[:40]}...). Un verificador que pasa sin escribir nada es "
                    f"indistinguible de uno que no corrio — el runner lo marcara NO_VERIFICABLE. "
                    f"Usa un comando que imprima su resultado")
        # C7c — doctrina C5: un verificador se acepta con su prueba en AMBAS direcciones. La
        # direccion "pasa" la ejerce el propio verificador al correr; la direccion "falla" solo
        # queda registrada en `fallo_registrado`. Sin el, la ficha probo una sola direccion, y de
        # ahi salieron los dos falsos del 2026-08-27 (el verde de las precondiciones truncadas y
        # el rojo de --check-parte). Solo se avisa en fichas NUEVAS: exigirlo a las 27 existentes
        # obligaria a reconstruir fallos de bugs cerrados hace meses, que cuesta mas de lo que dice.
        if _ver and _ver != "null":
            _tiene_fallo = re.search(r"^fallo_registrado:\s*(?!null\s*$)\S", _fm, re.M)
            _es_hueco = re.search(r"^tipo:\s*hueco", _fm, re.M)
            if not _tiene_fallo and _es_hueco:
                warns.append(
                    f"C7c ficha {_fn}: tiene verificador y no declara `fallo_registrado`. "
                    f"Eso deja probada una sola direccion — que pasa hoy — y no que falle cuando "
                    f"el defecto esta presente. Un verificador que nunca fallo no demostro que "
                    f"sirva, solo que corre (doctrina C5)")
        # C7b: la precondicion no puede ser solo presencia de archivo cuando el verificador
        # sale a la red. No es mecanizable en general; si lo es este caso concreto y frecuente.
        _pre = re.search(r"^precondiciones:[ \t]*$(.*?)(?=^[a-z_]+:|^---)", _txt, re.M | re.S)
        if _pre and _ver:
            _bloque = _pre.group(1)
            _solo_archivo = ("cmd:" in _bloque and
                             all(any(f in _l for f in ("test -f", "test -d", "test -e"))
                                 for _l in _bloque.splitlines() if "cmd:" in _l))
            _sale_a_red = any(k in _txt.lower() for k in
                              ("langfuse", "llm real", "http", "socket", "api", "remoto"))
            if _solo_archivo and _sale_a_red:
                warns.append(
                    f"C7b ficha {_fn}: sus precondiciones solo comprueban presencia de archivos, "
                    f"pero el verificador depende de un servicio remoto. Prueba la dependencia "
                    f"que cuelga (alcanzabilidad), no un proxy de ella")

# ---------------------------------------------------------------- veredicto
w = sys.stderr.write
if warns:
    w("\n[NEXUS consistency] avisos (no bloquean):\n")
    for x in warns:
        w(f"  ~ {x}\n")
if fails:
    w("\n[NEXUS consistency] BLOQUEADO - drift de sincronizacion del framework:\n")
    for x in fails:
        w(f"  - {x}\n")
    w("\n  Sincroniza lo acoplado y re-stagea. Este guard existe porque 'se olvida\n")
    w("  actualizar CORE/otra skill al modificar algo' — y eso no debe pasar.\n")
    w("  Bypass deliberado: git commit --no-verify\n\n")
    sys.exit(1)
print(f"[NEXUS consistency] OK — CORE {CORE_VER} · {len(canonical)} canonical · "
      f"{installed_total} SKILL.md · routing/contratos/ASCII consistentes")
sys.exit(0)
