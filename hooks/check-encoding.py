#!/usr/bin/env python3
# NEXUS encoding guard (contrato CORE 19).
# Rechaza BOM / mojibake (firmas C3=A-tilde, E2-80, C2) / U+FFFD / UTF-8 invalido
# en archivos OPERACIONALES del framework (skills + CORE + contratos/yaml).
#
# Limites honestos:
#  - El '?'-lossy NO se detecta (es ambiguo con signos de pregunta reales) -> lo cubre
#    el contrato CORE 19 + disciplina de herramienta UTF-8, no este guard.
#  - Las firmas DENTRO de inline-code/code-fence (backticks) son ejemplos del patron
#    (este mismo archivo, CORE 19, los checks de HEALTH) -> no cuentan.
#
# Modos:
#  - sin args  -> escanea los archivos STAGED (uso como pre-commit hook).
#  - con args  -> escanea esos paths del working tree (uso de test/manual).
import subprocess, sys, re, os, fnmatch

SIG = re.compile("Ã|â€|Â")  # C3.. | E2 80.. (â€) | C2..
FFFD = "�"
DEGRADED = re.compile(r"\?{3,}")   # 3+ '?' seguidos = caracteres degradados (ver scan())


def staged_files():
    out = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"],
        capture_output=True, text=True).stdout
    return [l.strip() for l in out.splitlines() if l.strip()]


def is_operational(p):
    p = p.replace("\\", "/")
    base = os.path.basename(p)
    # meta-docs que documentan corrupcion como ejemplo -> NUNCA operacionales
    if base in ("audit_ledger.yaml", "_decision_log.yaml", "registry_of_projects.yaml"):
        return False
    for g in ("NEXUS_*.md", "B2_*.md", "MEJORA_*.md", "EXPERIMENTO_*", "*.bak", "*.bak-*", "*.bak_*"):
        if fnmatch.fnmatch(base, g):
            return False
    if fnmatch.fnmatch(p, "skills/nexus-*/SKILL.md"):
        return True
    if p == "nexus/CORE.md":
        return True
    # Los .ps1 no se escaneaban: install.ps1 quedo publicado y sin poder ejecutarse en
    # Windows por 598 caracteres no-ASCII, sin que ningun gate lo viera (coupling B22).
    if p.endswith(".ps1"):
        return True
    OPS = {"coverage_ledger.contract.md", "operational_map.contract.md",
           "stack_profile.contract.md", "framework_invariants.yaml",
           "evaluation_protocol.md", "error_templates.yaml", "RULES.md",
           "architecture_decisions.md", "INSTALL.md"}
    if p.startswith("nexus/") and base in OPS:
        return True
    if fnmatch.fnmatch(p, "nexus/stack_profiles/*.yaml"):
        return True
    return False


def staged_bytes(p):
    return subprocess.run(["git", "show", ":" + p], capture_output=True).stdout


def strip_code(t):
    t = re.sub(r"```.*?```", "", t, flags=re.S)   # code fences
    t = re.sub(r"`[^`\n]*`", "", t)               # inline code
    return t


def scan(name, raw):
    if raw[:3] == b"\xef\xbb\xbf":
        return "BOM (U+FEFF)"
    try:
        t = raw.decode("utf-8")
    except UnicodeDecodeError:
        return "UTF-8 invalido"
    # Windows PowerShell 5.1 lee los .ps1 sin BOM como ANSI: cualquier no-ASCII rompe el
    # parseo antes de ejecutar una linea. El BOM que lo arreglaria lo prohibe la regla de
    # arriba, asi que la unica salida que satisface a ambas es ASCII puro.
    if name.replace("\\", "/").endswith(".ps1"):
        pos = next((i for i, c in enumerate(t) if ord(c) > 127), -1)
        if pos >= 0:
            linea = t[:pos].count("\n") + 1
            return ("no-ASCII en .ps1 (linea %d: %r) — PowerShell 5.1 no puede parsearlo. "
                    "Usar ASCII: '+---+' por cajas, '->' por flechas, sin acentos "
                    "(framework_coupling B22)" % (linea, t[pos]))

    real = strip_code(t)
    if SIG.search(real):
        return "mojibake (firma C3/E2-80/C2 fuera de backticks)"
    if FFFD in real:
        return "U+FFFD (replacement char)"
    # Degradacion a '?' ASCII: un caracter que se perdio y quedo como 0x3F ya NO es byte
    # invalido ni U+FFFD, asi que las tres reglas de arriba son ciegas a el. Se escanea
    # sobre el texto COMPLETO (no sobre strip_code) a proposito: esta corrupcion vive en
    # las cajas de las plantillas de salida, que estan dentro de code fences — justo lo
    # que strip_code descarta. Por eso 3 casos reales (correct 148/186/249, extract
    # 159/169, validate 302) sobrevivieron a dos auditorias completas.
    m = DEGRADED.search(t)
    if m:
        linea = t[:m.start()].count("\n") + 1
        return (f"degradacion a '?' ASCII en la linea {linea} ({len(m.group(0))} seguidos) — "
                "caracteres perdidos que ya no son bytes invalidos. Reemplazar por ASCII "
                "estable (convencion '--- Titulo ---' / '------')")
    return None


def main():
    args = sys.argv[1:]
    problems = []
    if args:
        for f in args:
            try:
                raw = open(f, "rb").read()
            except OSError as e:
                problems.append((f, "no leible: %s" % e)); continue
            why = scan(f, raw)
            if why:
                problems.append((f, why))
    else:
        for f in staged_files():
            if not is_operational(f):
                continue
            why = scan(f, staged_bytes(f))
            if why:
                problems.append((f, why))

    # ── YAML que no parsea (familia pilar-escribe-yaml-sin-validar-el-parse) ──────────────
    # `yaml_guard.py` cubre Write y Edit, y DECLARA no ver las escrituras por Bash (heredoc,
    # `cat >>`, `python -c`): el hook de Bash no puede saber que archivo produce un comando
    # arbitrario sin ejecutarlo. Esa via existe y se usa — el propio registry roto salio de ahi.
    # Aca se cierra en el ultimo punto donde todavia se puede: lo que entra al commit.
    #
    # Se valida el contenido STAGED, no el del working tree: el commit lleva lo staged, y un
    # archivo arreglado sin re-stagear pasaria un check que mirase el disco mientras commitea
    # la version rota.
    yaml_malos = []
    try:
        import yaml
        for f in (args or staged_files()):
            if not f.lower().endswith((".yaml", ".yml")):
                continue
            try:
                crudo = open(f, "rb").read() if args else staged_bytes(f)
                yaml.safe_load(crudo.decode("utf-8", "replace"))
            except Exception as e:
                yaml_malos.append((f, str(e).replace("\n", " ")[:200]))
    except ImportError:
        sys.stderr.write("[NEXUS pre-commit] aviso: sin PyYAML, no se valida el parse de los "
                         ".yaml staged\n")

    if yaml_malos:
        w = sys.stderr.write
        w("\n[NEXUS pre-commit] BLOQUEADO - YAML que no parsea:\n")
        for f, why in yaml_malos:
            w("  - %s: %s\n" % (f, why))
        w("\n  Un artefacto YAML invalido no le da error a quien lo escribio: se lo da al proximo\n")
        w("  que intente leerlo, en otra sesion y por otro motivo. Arreglalo y re-stagealo.\n")
        w("  Bypass deliberado (solo si sabes lo que haces): git commit --no-verify\n\n")
        return 1

    if problems:
        w = sys.stderr.write
        w("\n[NEXUS pre-commit] BLOQUEADO - corrupcion de encoding (contrato CORE 19):\n")
        for f, why in problems:
            w("  - %s: %s\n" % (f, why))
        w("\n  Arregla el archivo a UTF-8 limpio (sin BOM, sin mojibake) y re-stagealo.\n")
        w("  El '?'-lossy NO se detecta aqui (ambiguo con signos de pregunta).\n")
        w("  Bypass deliberado (solo si sabes lo que haces): git commit --no-verify\n\n")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
