#!/usr/bin/env python3
"""
NEXUS framework - motor de instalacion. Punto de entrada unico y sin humano.

PROBLEMA QUE RESUELVE: hasta hoy la instalacion vivia en dos scripts gemelos (install.ps1 e
install.sh) que duplicaban las reglas de exclusion, el trato del registry y el orden de
cableado. Dos copias de una regla divergen: la de Windows se corrigio dos veces sin que la de
POSIX se enterara. Ademas ninguno de los dos dejaba rastro de QUE quedo instalado, asi que
nadie podia responder "lo que hay en disco, es lo que se publico?".

Este modulo es esa fuente unica, y agrega lo que faltaba: un manifiesto de hashes por
instalacion, un cache de la version aplicada, y restauracion sin red.

NO reimplementa el cableado: importa install.py (framework) e invoca al instalador de
nexus-anclaje y a claude_md.py, que son quienes saben escribir settings.json y el bloque de
doctrina. Este motor orquesta y mide; ellos escriben lo suyo.

USO
    python engine.py detect  [--json]
    python engine.py verify  [--json]
    python engine.py smoke   [--json]
    python engine.py install --source <dir> | --package <zip> | --repo <url> [--role <rol>] [--json]
    python engine.py install --package <zip> [--role <rol>] [--json]
    python engine.py update  --source <dir> | --package <zip> [--json]
    python engine.py restore [--version <v>] [--json]
    python engine.py uninstall [--json]     # quita NEXUS; nunca Claude Code ni .nexus/ de proyectos
    python engine.py adopt [--role <rol>]   # manifiesto de lo que ya hay, sin copiar nada
    python engine.py update [--repo <url>] [--solo-consultar] [--json]   # sin feed del equipo: su repositorio
    python engine.py update --feed <url> [--solo-consultar] [--json]
    python engine.py report [--url <endpoint>] [--json]
    python engine.py log --nivel info|warn|error --mensaje <texto> [--origen app]
    python engine.py eventos [--n 200] [--json]
    python engine.py support-bundle [--out <zip>] [--json]   # sin prompts ni codigo

SALIDA
    Con --json: un objeto JSON en stdout, siempre con la clave "ok".
    Sin --json: lineas legibles. La clave "ok" se refleja en el codigo de salida.
    Exit 0 = ok · 2 = fallo · 3 = fallo y se restauro la version previa.

HONESTIDAD DE GARANTIA (CORE 2.6). Lo que este motor NO verifica:
  - Que los hooks DISPAREN. verify comprueba que esten cableados y que su interprete exista;
    que el evento ocurra en runtime no se deduce del cableado (misma frontera que check_wiring).
  - Que el contenido instalado sea correcto. Compara contra el manifiesto de lo que se
    instalo, no contra un juicio sobre si eso estaba bien.
  - macOS. Todo lo especifico de macOS en este archivo es razonamiento sobre el codigo; a la
    fecha de escritura no se ejecuto en una maquina macOS (DESIGN-20260902-1, supuesto [I]).
"""
import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install as wiring_mod  # hermano: WIRING, atomic_write, python_command, _smoke_o_excluir

SCHEMA = 1
# NEXUS_CLAUDE_DIR existe para poder ejercitar la app entera contra un destino de prueba sin
# tocar la instalacion real: es lo que permite simular una actualizacion en la maquina de quien
# desarrolla el framework (un clon, donde aplicar un paquete pisaria su trabajo).
CLAUDE_DIR_DEFAULT = Path(os.environ.get("NEXUS_CLAUDE_DIR") or (Path.home() / ".claude"))
FEED_DEFAULT = "https://git.seguritech.org:92/bigdata-seguritech/skills-nexus/-/releases/permalink/latest/downloads/feed.json"
# De donde se actualiza cuando el equipo no fijo un feed: el mismo repositorio desde el que la app
# instala, con el git y las credenciales de quien lo usa.
REPO_DEFAULT = "https://git.seguritech.org:92/bigdata-seguritech/skills-nexus.git"

# Reglas de exclusion. Fuente unica: hasta hoy vivian duplicadas en install.ps1 e install.sh.
DIRS_EXCLUIDOS = {"__pycache__", "health_reports", "probe_history", ".git", ".installed", ".indice"}
SUFIJOS_EXCLUIDOS = {".pyc", ".pyo"}
# Estado de ESTA maquina, no del framework: que proyectos hay y donde. Se conserva al
# instalar y se excluye del manifiesto, o verify reportaria deriva permanente (DESIGN C3).
ESTADO_DE_MAQUINA = {"nexus/registry_of_projects.yaml"}

REGISTRY_VACIO = (
    "schema_version: 1\n"
    "artifact_type: registry_of_projects\n"
    "last_updated: {stamp}\n"
    "projects: []\n"
)


def _sin_consola():
    """Bandera para lanzar procesos hijos sin ventana en Windows.

    Sin ella, un programa de consola (git, claude, python) lanzado desde un proceso que no tiene
    consola —la app de escritorio— abre una ventana negra por unos milisegundos. Se veia al cambiar
    de vista en la app: cada `detect` corre `claude --version` y `git --version`. En otros
    sistemas no existe y no hace falta.
    """
    return getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0


def ahora():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def es_binario(rel):
    return Path(rel).suffix.lower() in {
        ".png", ".jpg", ".jpeg", ".gif", ".ico", ".pdf", ".zip", ".woff", ".woff2", ".db"
    }


def hash_archivo(path, rel):
    """sha256 sobre bytes normalizados a LF en texto, crudos en binario.

    Sin la normalizacion, un checkout con CRLF en Windows y otro con LF en macOS producen
    hashes distintos para el mismo contenido, y verify reportaria deriva en archivos que
    nadie toco.
    """
    data = path.read_bytes()
    if not es_binario(rel):
        data = data.replace(b"\r\n", b"\n")
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _excluido(rel_parts, nombre):
    if any(p in DIRS_EXCLUIDOS for p in rel_parts):
        return True
    if Path(nombre).suffix.lower() in SUFIJOS_EXCLUIDOS:
        return True
    return ".bak_" in nombre or nombre.endswith(".bak")


def enumerar_fuente(source, pack=None):
    """Archivos que componen una instalacion, como rutas relativas con barras normales.

    Reproduce lo que install.ps1 copia: nexus/ completo, skills/nexus* completos, hooks/
    completo. Con `pack`, filtra las skills a las que el rol declara (el nucleo siempre entra).
    """
    source = Path(source)
    archivos = []

    def barrer(base, prefijo):
        if not base.is_dir():
            return
        for p in sorted(base.rglob("*")):
            if not p.is_file():
                continue
            rel_parts = p.relative_to(base).parts
            if _excluido(rel_parts, p.name):
                continue
            archivos.append(f"{prefijo}/{'/'.join(rel_parts)}")

    barrer(source / "nexus", "nexus")
    barrer(source / "hooks", "hooks")
    skills_dir = source / "skills"
    if skills_dir.is_dir():
        for d in sorted(skills_dir.iterdir()):
            # `nexus*` y no `nexus-*`: el alias `skills/nexus/` no lleva guion.
            if not d.is_dir() or not d.name.startswith("nexus"):
                continue
            if pack is not None and d.name not in pack:
                continue
            barrer(d, f"skills/{d.name}")
    # Si la fuente es un repo, se instala solo lo versionado: una carpeta de trabajo trae estado
    # de su maquina (el indice, las solicitudes) que no es del framework (medido el 2026-09-11).
    if (source / ".git").exists():
        r = subprocess.run(["git", "-C", str(source), "ls-files"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", creationflags=_sin_consola())
        if r.returncode == 0:
            versionados = set(r.stdout.splitlines())
            archivos = [a for a in archivos if a in versionados]
    return archivos


def leer_pack(source, role):
    """Conjunto de nombres de skill que instala un rol: nucleo + las del pack.

    Sin `role`, o sin packs en la fuente, devuelve None = instalar todas (comportamiento
    historico de install.ps1, que no conoce roles).
    """
    if not role:
        return None
    packs_dir = Path(source) / "nexus" / "packs"
    nucleo = packs_dir / "_nucleo.yaml"
    pack = packs_dir / f"{role}.yaml"
    if not pack.is_file():
        return None
    nombres = set()
    for f in (nucleo, pack):
        if not f.is_file():
            continue
        for linea in f.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*-\s+(nexus[\w-]*)\s*$", linea)
            if m:
                nombres.add(m.group(1))
    return nombres or None


def version_de(source):
    core = Path(source) / "nexus" / "CORE.md"
    if not core.is_file():
        return "desconocida"
    for linea in core.read_text(encoding="utf-8", errors="replace").splitlines()[:40]:
        m = re.match(r"\s*version:\s*[\"']?([\w.\-]+)", linea)
        if m:
            return m.group(1)
    return "desconocida"


def dir_instalado(claude_dir):
    return Path(claude_dir) / "nexus" / ".installed"


def ruta_manifiesto(claude_dir):
    return dir_instalado(claude_dir) / "manifest.json"


def leer_manifiesto(claude_dir):
    p = ruta_manifiesto(claude_dir)
    if not p.is_file():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


# --------------------------------------------------------------------------- detect

def _cmd(args):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=20, creationflags=_sin_consola())
        return (r.stdout or r.stderr).strip() if r.returncode == 0 else None
    except Exception:
        return None


def detect(claude_dir):
    claude_bin = shutil.which("claude")
    version_cc = _cmd([claude_bin, "--version"]) if claude_bin else None
    man = leer_manifiesto(claude_dir)
    core_local = Path(claude_dir) / "nexus" / "CORE.md"
    return {
        "ok": True,
        "claude_code": {
            "instalado": bool(claude_bin),
            "ruta": claude_bin,
            "version": (version_cc or "").split()[0] if version_cc else None,
        },
        "nexus": {
            "instalado": core_local.is_file(),
            # Un clon = alguien desarrolla NEXUS aqui. La deriva es su trabajo, no un defecto,
            # y restaurar se lo pisaria. La interfaz y `restore` se comportan distinto.
            "es_clon": (Path(claude_dir) / ".git").is_dir(),
            "version": version_de(claude_dir) if core_local.is_file() else None,
            "manifiesto": bool(man),
            "version_manifiesto": (man or {}).get("nexus_version"),
            "rol": (man or {}).get("role"),
        },
        "git": {"instalado": bool(shutil.which("git")), "version": _cmd(["git", "--version"])},
        "python": {"ejecutable": Path(sys.executable).as_posix(), "version": platform.python_version()},
        "os": {
            "sistema": platform.system(),
            "version": platform.release(),
            "arquitectura": platform.machine(),
        },
        "claude_dir": str(claude_dir),
        "reporte": _estado_reporte(claude_dir),
    }


def _estado_reporte(claude_dir):
    cfg = _config(claude_dir)
    ultimo = None
    try:
        ultimo = json.loads((dir_instalado(Path(claude_dir)) / "reporte.json").read_text(encoding="utf-8"))
    except Exception:
        pass
    return {"configurado": bool(cfg.get("reporte_url")),
            "ultimo": (ultimo or {}).get("generado"),
            "enviado": bool(((ultimo or {}).get("enviado") or {}).get("http"))}


# --------------------------------------------------------------------------- verify

def wiring_instalado(claude_dir):
    """El cableado que DEBE tener esta maquina: el que declara el install.py INSTALADO.

    No el del motor que esta corriendo. Son cosas distintas y se separan a proposito: la app
    lleva su propio motor empaquetado, que puede ser mas nuevo o mas viejo que el NEXUS que hay
    en disco. Verificar contra el WIRING del motor acusaria de 'hook sin cablear' a una
    instalacion sana cuya version simplemente no declara ese hook todavia.

    Si el instalado no se puede leer, cae al del motor: es peor no verificar nada.
    """
    ruta = Path(claude_dir) / "hooks" / "install" / "install.py"
    if not ruta.is_file():
        return wiring_mod.WIRING
    try:
        import ast
        arbol = ast.parse(ruta.read_text(encoding="utf-8", errors="replace"))
        for nodo in arbol.body:
            if isinstance(nodo, ast.Assign) and any(
                    getattr(t, "id", None) == "WIRING" for t in nodo.targets):
                return [tuple(ast.literal_eval(e)) for e in nodo.value.elts]
    except Exception:
        pass
    return wiring_mod.WIRING



def verificar_interprete(cmd):
    """Extrae el interprete de un comando cableado y dice si existe.

    Es el hueco que check_wiring no cubria: un hook cableado contra un binario inexistente
    pasa como 'cableado'. En macOS `python` a secas no existe desde 12.3.
    """
    cmd = cmd.strip()
    if cmd.startswith('"'):
        fin = cmd.find('"', 1)
        interprete = cmd[1:fin] if fin > 0 else cmd
    else:
        interprete = cmd.split()[0] if cmd.split() else ""
    if not interprete:
        return None, False
    existe = Path(interprete).is_file() or bool(shutil.which(interprete))
    return interprete, existe


def verify(claude_dir):
    claude_dir = Path(claude_dir)
    man = leer_manifiesto(claude_dir)

    faltantes, derivados = [], []
    for rel, esperado in sorted((man or {}).get("files", {}).items()):
        p = claude_dir / rel
        if not p.is_file():
            faltantes.append(rel)
            continue
        actual = hash_archivo(p, rel)
        if actual != esperado:
            derivados.append({
                "path": rel,
                "esperado": esperado,
                "actual": actual,
                "modificado": datetime.fromtimestamp(p.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            })

    # Cableado: presente y con interprete que existe.
    settings_path = claude_dir / "settings.json"
    hooks_cfg = {}
    if settings_path.is_file():
        try:
            hooks_cfg = json.loads(settings_path.read_text(encoding="utf-8")).get("hooks", {})
        except Exception:
            hooks_cfg = {}
    hooks_estado, hooks_rotos = [], []
    for evento, _m, script, _t in wiring_instalado(claude_dir):
        entradas = hooks_cfg.get(evento, [])
        cmd = None
        for e in entradas:
            for h in e.get("hooks", []):
                if script in h.get("command", ""):
                    cmd = h["command"]
        interprete, existe = verificar_interprete(cmd) if cmd else (None, False)
        estado = {"event": evento, "script": script, "wired": bool(cmd),
                  "interprete": interprete, "interprete_existe": existe}
        hooks_estado.append(estado)
        if not cmd or not existe:
            hooks_rotos.append(estado)

    doctrina = claude_dir / "CLAUDE.md"
    doctrina_ok = doctrina.is_file() and "NEXUS:BEGIN" in doctrina.read_text(encoding="utf-8", errors="replace")

    # Huerfanos: lo que una version anterior instalo y la actual ya no trae. La lista la
    # calculo `install` comparando los dos manifiestos; aca solo se confirma cuales siguen en
    # disco. Importan porque una skill retirada que se queda sigue ofreciendose a Claude, y
    # porque mientras esten, lo instalado NO es igual a lo publicado.
    huerfanos = [h for h in (man or {}).get("huerfanos", []) if (claude_dir / h).is_file()]

    # El cableado se mide SIEMPRE, con manifiesto o sin el: no depende de que la instalacion
    # se haya hecho con este motor. Devolver un verify vacio por falta de manifiesto escondia
    # el estado del enforcement, que es justo lo que mas necesita ver quien llega a esta
    # pantalla con una instalacion vieja.
    # Un manifiesto SIN archivos no puede estar integro: no se comparo nada. Decir "ok" ahi es
    # una verdad vacia que se lee como tranquilidad, y es peor que no decir nada. Medido el
    # 2026-09-02 en la app: mostraba "Integro 0/0" con un manifiesto de prueba en blanco.
    manifiesto_vacio = bool(man) and not man.get("files")
    integro = (not faltantes and not derivados and not hooks_rotos
               and not huerfanos and doctrina_ok)
    if not man:
        integridad = "sin_manifiesto"
    elif manifiesto_vacio:
        integridad = "manifiesto_vacio"
    elif integro:
        integridad = "ok"
    else:
        integridad = "drift"
    return {
        "ok": integro and man is not None and not manifiesto_vacio,
        "integrity": integridad,
        "detalle": ("no hay .installed/manifest.json: esta instalacion no se hizo con engine.py, "
                    "asi que no hay contra que comparar los archivos. El cableado de hooks SI se "
                    "verifico.") if not man else
                   ("el manifiesto existe pero no lista ningun archivo: no se comparo nada. "
                    "Reinstalar para regenerarlo.") if manifiesto_vacio else None,
        "nexus_version": (man or {}).get("nexus_version"),
        "role": (man or {}).get("role"),
        "verificados": len((man or {}).get("files", {})),
        "faltantes": faltantes,
        "drift": derivados,
        "huerfanos": huerfanos,
        "hooks": hooks_estado,
        "hooks_rotos": hooks_rotos,
        "doctrina_presente": doctrina_ok,
    }


# --------------------------------------------------------------------------- install / update

def _clonar(repo, destino):
    """Trae el framework a un directorio temporal.

    Vive aca y no en los scripts porque la app tambien necesita traerlo, y si cada quien clona
    a su manera volvemos a tener tres implementaciones de lo mismo. `--depth=1`: nadie instala
    desde la historia, solo desde la punta.
    """
    cmd = ["git", "clone", "--depth=1", "--quiet", repo, str(destino)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900, creationflags=_sin_consola())
    if r.returncode != 0:
        raise RuntimeError(f"git clone fallo: {(r.stderr or r.stdout).strip()[:300]}")
    return destino


def _preparar_fuente(source, package, tmp, repo=None):
    if repo:
        return _clonar(repo, Path(tmp) / "repo")
    if package:
        destino = Path(tmp) / "pkg"
        destino.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(package) as z:
            z.extractall(destino)
        hijos = [d for d in destino.iterdir() if d.is_dir()]
        return hijos[0] if len(hijos) == 1 and not (destino / "nexus").is_dir() else destino
    return Path(source).resolve()


def _copiar(source, claude_dir, archivos):
    copiados = 0
    for rel in archivos:
        origen = Path(source) / rel
        destino = Path(claude_dir) / rel
        if rel in ESTADO_DE_MAQUINA:
            if destino.is_file() and destino.stat().st_size > 50:
                continue                      # se conserva el de esta maquina
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_text(REGISTRY_VACIO.format(stamp=ahora()), encoding="utf-8")
            continue
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(origen, destino)
        copiados += 1
    return copiados


def _cablear(claude_dir, py=None):
    """Invoca a quienes saben escribir settings.json y el bloque de doctrina."""
    py = py or sys.executable
    claude_dir = Path(claude_dir)
    resultados = []
    objetivos = [
        (claude_dir / "hooks" / "install" / "install.py", ["--settings", str(claude_dir / "settings.json")]),
        (claude_dir / "skills" / "nexus-anclaje" / "install" / "install.py", ["--settings", str(claude_dir / "settings.json")]),
        (claude_dir / "nexus" / "install" / "claude_md.py", ["--claude-md", str(claude_dir / "CLAUDE.md")]),
    ]
    for script, args in objetivos:
        if not script.is_file():
            resultados.append({"script": script.name, "ok": False, "motivo": "no encontrado"})
            continue
        try:
            r = subprocess.run([py, str(script)] + args, capture_output=True, text=True, timeout=300, creationflags=_sin_consola())
            resultados.append({"script": script.name, "ok": r.returncode == 0, "exit": r.returncode})
        except Exception as e:
            resultados.append({"script": script.name, "ok": False, "motivo": str(e)})
    return resultados


def _escribir_manifiesto(claude_dir, source, archivos, version, role, channel, huerfanos=None):
    claude_dir = Path(claude_dir)
    files = {}
    for rel in archivos:
        if rel in ESTADO_DE_MAQUINA:
            continue
        p = claude_dir / rel
        if p.is_file():
            files[rel] = hash_archivo(p, rel)
    man = {
        "schema": SCHEMA,
        "nexus_version": version,
        "role": role,
        "channel": channel,
        "installed_at": ahora(),
        "engine_version": version,
        "python": Path(sys.executable).as_posix(),
        "os": f"{platform.system().lower()} {platform.release()} {platform.machine()}",
        "excluidos_por_diseno": sorted(ESTADO_DE_MAQUINA),
        # Lo que la version anterior traia y esta ya no, y sigue en disco. Se registra aca
        # porque es el UNICO lugar donde la comparacion entre dos versiones existe: verify
        # sola no puede deducirlo sin barrer el disco y acusar en falso.
        "huerfanos": list(huerfanos or []),
        "files": files,
    }
    d = dir_instalado(claude_dir)
    d.mkdir(parents=True, exist_ok=True)
    wiring_mod.atomic_write(ruta_manifiesto(claude_dir), man)
    return man


def _guardar_cache(claude_dir, source, archivos, version):
    """Copia integra de una version, para reparar sin red (`restore`).

    Se escribe DESPUES de que la verificacion pase. Antes se escribia antes, y eso destruia el
    unico respaldo de la version saliente cuando la entrante declaraba la misma cadena de
    version: el rollback restauraba la version rota creyendo que era la buena.
    """
    cache = dir_instalado(claude_dir) / "cache" / version
    if cache.is_dir():
        shutil.rmtree(cache, ignore_errors=True)
    for rel in archivos:
        if rel in ESTADO_DE_MAQUINA:
            continue
        origen = Path(source) / rel
        if not origen.is_file():
            continue
        destino = cache / rel
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(origen, destino)
    return str(cache)


# Ranura FIJA con el estado anterior a la ultima instalacion. Fija y no por version a
# proposito: es lo unico que garantiza tener a donde volver aunque la version entrante declare
# la misma cadena que la saliente, que es el caso que rompia el rollback.
SALIENTE = "_saliente"


def _snapshot_saliente(claude_dir, previo):
    """Respalda lo que HAY instalado ahora, antes de pisarlo. Devuelve la ruta, o None."""
    if not previo or not previo.get("files"):
        return None
    cache = dir_instalado(claude_dir) / "cache" / SALIENTE
    if cache.is_dir():
        shutil.rmtree(cache, ignore_errors=True)
    n = 0
    for rel in previo["files"]:
        origen = Path(claude_dir) / rel
        if not origen.is_file():
            continue
        destino = cache / rel
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(origen, destino)
        n += 1
    return str(cache) if n else None


def _huerfanos(previo, archivos_nuevos):
    """Lo que la version instalada traia y la entrante ya no.

    Se calcula comparando los DOS manifiestos, no barriendo el disco: barrer produciria falsos
    positivos con todo lo que el runtime escribe bajo nexus/ (telemetria, reportes), y un
    detector que acusa en falso se apaga. Aca la respuesta es exacta o no es.

    Los ya registrados se ARRASTRAN. Sin eso, un huerfano detectado hoy desaparecia del
    manifiesto en la siguiente instalacion —porque ya no esta en `files` de ninguna de las dos
    versiones— y el archivo se quedaba en disco para siempre, invisible. Medido al escribir el
    caso B9 del banco: la purga no encontraba nada que purgar.
    """
    nuevos = set((previo or {}).get("files", {})) - set(archivos_nuevos)
    arrastrados = set((previo or {}).get("huerfanos", [])) - set(archivos_nuevos)
    return sorted(nuevos | arrastrados)


def _purgar(claude_dir, huerfanos):
    """Borra los huerfanos. Solo se llama con --purgar explicito: CORE 3 dice propose_only."""
    borrados = []
    for rel in huerfanos:
        f = Path(claude_dir) / rel
        try:
            if f.is_file():
                f.unlink()
                borrados.append(rel)
        except Exception:
            pass
    for rel in huerfanos:                      # una skill retirada deja su carpeta vacia
        d = (Path(claude_dir) / rel).parent
        for _ in range(4):
            try:
                if d.is_dir() and not any(d.iterdir()):
                    d.rmdir()
                    d = d.parent
                else:
                    break
            except Exception:
                break
    return borrados


def install(claude_dir, source=None, package=None, role=None, channel="stable",
            es_update=False, repo=None, purgar=False):
    if not source and not package and not repo:
        return {"ok": False, "error": "hace falta --source <dir>, --package <zip> o --repo <url>"}
    claude_dir = Path(claude_dir)
    previo = leer_manifiesto(claude_dir)
    with tempfile.TemporaryDirectory(prefix="nexus_engine_") as tmp:
        try:
            src = _preparar_fuente(source, package, tmp, repo)
        except Exception as e:
            return {"ok": False, "error": str(e)}
        if not (src / "nexus" / "CORE.md").is_file():
            return {"ok": False, "error": f"la fuente no parece el framework (falta nexus/CORE.md): {src}"}
        version = version_de(src)
        pack = leer_pack(src, role)
        archivos = enumerar_fuente(src, pack)

        # ORDEN, y este orden ES el arreglo: respaldar lo saliente ANTES de pisarlo.
        saliente = _snapshot_saliente(claude_dir, previo)
        huerfanos = _huerfanos(previo, archivos)
        copiados = _copiar(src, claude_dir, archivos)
        borrados = _purgar(claude_dir, huerfanos) if purgar else []
        pendientes = [] if purgar else [h for h in huerfanos if (claude_dir / h).is_file()]
        cableado = _cablear(claude_dir)
        man = _escribir_manifiesto(claude_dir, src, archivos, version, role, channel,
                                   huerfanos=pendientes)

        humo = smoke(claude_dir)
        post = verify(claude_dir)

        # DOS veredictos, y la diferencia entre ellos decide si se revierte.
        #
        #   roto  = la version entrante NO quedo bien puesta: falta un archivo suyo, alguno no
        #           coincide, el cableado fallo o la doctrina no entro. Eso SI se revierte.
        #   sobras= quedaron archivos de la version anterior que esta ya no trae. La entrante
        #           esta bien; lo que pasa es que el disco tiene de mas. Revertir por esto
        #           seria tirar una actualizacion correcta por una limpieza pendiente.
        #
        # Confundirlos costo caro al escribirlo: con un solo veredicto, retirar una skill en la
        # version nueva disparaba un rollback y la actualizacion nunca se aplicaba.
        roto = (bool(post.get("faltantes")) or bool(post.get("drift"))
                or bool(post.get("hooks_rotos")) or not post.get("doctrina_presente")
                or not all(c["ok"] for c in cableado))
        ok = not roto and not pendientes

        # El cache de la entrante se guarda si la entrante quedo bien, aunque haya sobras: sus
        # archivos son correctos y sirven para reparar.
        cache = _guardar_cache(claude_dir, src, archivos, version) if not roto else None

    resultado = {
        "ok": ok,
        "from": (previo or {}).get("nexus_version"),
        "to": version,
        "role": role,
        "archivos": copiados,
        "en_manifiesto": len(man["files"]),
        "cache": cache,
        "cableado": cableado,
        "smoke": humo,
        "verify": {"integrity": post["integrity"], "drift": len(post.get("drift", [])),
                   "hooks_rotos": len(post.get("hooks_rotos", []))},
        "instalacion_rota": roto,
        "huerfanos": pendientes,
        "huerfanos_borrados": borrados,
        "rolled_back": False,
    }

    # Rollback: solo en update, solo si la verificacion fallo, y solo hacia la ranura saliente,
    # que es el unico respaldo que esta corrida no pudo pisar.
    if es_update and roto and saliente:
        r = _restaurar_desde(claude_dir, Path(saliente),
                             (previo or {}).get("nexus_version"),
                             (previo or {}).get("role"),
                             (previo or {}).get("channel", "stable"))
        resultado["rolled_back"] = True
        resultado["restaurado_a"] = (previo or {}).get("nexus_version")
        resultado["restaurados"] = len(r.get("restaurados", []))
    return resultado


def _restaurar_desde(claude_dir, cache, version, role=None, channel="stable"):
    """Devuelve el arbol al contenido de un cache y reescribe el manifiesto a esa version."""
    claude_dir = Path(claude_dir)
    restaurados = []
    rels = [f.relative_to(cache).as_posix() for f in cache.rglob("*") if f.is_file()]
    for rel in rels:
        origen = cache / rel
        destino = claude_dir / rel
        if destino.is_file() and hash_archivo(destino, rel) == hash_archivo(origen, rel):
            continue
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(origen, destino)
        restaurados.append(rel)
    _cablear(claude_dir)
    _escribir_manifiesto(claude_dir, cache, rels, version, role, channel, huerfanos=[])
    post = verify(claude_dir)
    return {"ok": post["ok"], "version": version, "restaurados": restaurados,
            "integrity": post["integrity"]}


def adopt(claude_dir, role=None, channel="stable"):
    """Escribe el manifiesto de lo que YA esta instalado, sin copiar ni borrar nada.

    Para quien tiene NEXUS por otro camino: un clon del repo (el architect, que desarrolla ahi
    mismo) o una instalacion por script anterior al motor. Reinstalar desde el canal les
    pisaria el arbol de trabajo; adoptar solo toma huella. A partir de aqui verify compara
    contra ESTA huella: si la persona edita el framework a mano, verify lo dira, y eso es lo
    que se quiere. Recablear es idempotente y se hace para que el intérprete quede registrado.
    """
    claude_dir = Path(claude_dir)
    if not (claude_dir / "nexus" / "CORE.md").is_file():
        return {"ok": False, "error": f"no hay NEXUS en {claude_dir}: nada que adoptar"}
    version = version_de(claude_dir)
    pack = leer_pack(claude_dir, role)
    archivos = enumerar_fuente(claude_dir, pack)
    cableado = _cablear(claude_dir)
    man = _escribir_manifiesto(claude_dir, claude_dir, archivos, version, role, channel, huerfanos=[])
    cache = _guardar_cache(claude_dir, claude_dir, archivos, version)
    post = verify(claude_dir)
    es_clon = (claude_dir / ".git").is_dir()
    return {"ok": post["ok"], "nexus_version": version, "en_manifiesto": len(man["files"]),
            "cableado": cableado, "cache": cache, "verify": {"integrity": post["integrity"],
            "hooks_rotos": len(post.get("hooks_rotos", []))}, "es_clon_del_framework": es_clon,
            "nota": ("esta carpeta es un clon del framework: verify reportara deriva cada vez que "
                     "edites NEXUS aqui, y es correcto" if es_clon else None)}



def restore(claude_dir, version=None, forzar=False):
    claude_dir = Path(claude_dir)
    if (claude_dir / ".git").is_dir() and not forzar:
        # Pedido por el architect al ver el boton rojo en su propia maquina: un clic pisaria lo
        # que esta desarrollando. En un clon, deshacer se hace con git, que sabe que cambio.
        return {"ok": False, "clon": True,
                "error": "esta carpeta es un clon del framework: restaurar pisaria tu trabajo. "
                         "Usa git para deshacer (git checkout -- <archivo>) o vuelve a adoptar para "
                         "tomar la huella nueva. Si de verdad quieres restaurar: --forzar"}
    man = leer_manifiesto(claude_dir)
    version = version or (man or {}).get("nexus_version")
    if not version:
        return {"ok": False, "error": "no se sabe que version restaurar: sin manifiesto y sin --version"}
    raiz = dir_instalado(claude_dir) / "cache"
    cache = raiz / version
    if not cache.is_dir():
        disponibles = sorted(d.name for d in raiz.glob("*") if d.is_dir()) if raiz.is_dir() else []
        return {"ok": False, "error": f"no hay cache de la version {version}",
                "disponibles": disponibles}
    return _restaurar_desde(claude_dir, cache, version,
                            (man or {}).get("role"), (man or {}).get("channel", "stable"))


def uninstall(claude_dir, purgar_cache=True):
    """Quita NEXUS de esta maquina y NADA mas.

    Lo que se quita: los archivos del manifiesto, el cableado de hooks (los tres instaladores
    saben descablear lo suyo con --uninstall), el bloque de doctrina del CLAUDE.md global, y el
    estado de instalacion. Lo que NO se toca, y es a proposito: Claude Code, el resto del
    CLAUDE.md (es del usuario), settings.json fuera de las entradas de NEXUS, y el `.nexus/` de
    cada proyecto, que es conocimiento del equipo y no de esta instalacion.

    Sin manifiesto no hay lista de que borrar: se descablea y se saca la doctrina, pero los
    archivos se dejan y se dice. Borrar `nexus/` entero a ciegas podria llevarse algo que no
    instalo este motor.
    """
    claude_dir = Path(claude_dir)
    man = leer_manifiesto(claude_dir)
    resultado = {"ok": True, "descableado": [], "borrados": 0, "doctrina_quitada": False,
                 "sin_manifiesto": man is None, "avisos": []}

    # 1) descablear ANTES de borrar los scripts: los instaladores necesitan existir para correr
    py = sys.executable
    objetivos = [
        (claude_dir / "hooks" / "install" / "install.py", ["--uninstall", "--settings", str(claude_dir / "settings.json")]),
        (claude_dir / "skills" / "nexus-anclaje" / "install" / "install.py", ["--uninstall", "--settings", str(claude_dir / "settings.json")]),
        (claude_dir / "nexus" / "install" / "claude_md.py", ["--uninstall", "--claude-md", str(claude_dir / "CLAUDE.md")]),
    ]
    for script, args in objetivos:
        if not script.is_file():
            resultado["avisos"].append(f"no encontrado: {script.name}; se sigue")
            continue
        try:
            r = subprocess.run([py, str(script)] + args, capture_output=True, text=True, timeout=120, creationflags=_sin_consola())
            ok = r.returncode == 0
        except Exception as e:
            ok, r = False, None
            resultado["avisos"].append(f"{script.name}: {e}")
        resultado["descableado"].append({"script": script.name, "ok": ok})
        if script.name == "claude_md.py" and ok:
            resultado["doctrina_quitada"] = True

    # 2) los archivos del manifiesto, y solo esos
    if man:
        for rel in list(man.get("files", {})) + list(man.get("huerfanos", [])):
            f = claude_dir / rel
            try:
                if f.is_file():
                    f.unlink()
                    resultado["borrados"] += 1
            except Exception as e:
                resultado["avisos"].append(f"no se pudo borrar {rel}: {e}")
        # carpetas que quedaron vacias, de abajo hacia arriba, solo bajo lo que gobierna NEXUS.
        # Antes, los __pycache__: no van al manifiesto (los .pyc se excluyen a proposito) y
        # sin esto quedaban como unico rastro de la instalacion.
        for raiz in ("nexus", "hooks", "skills"):
            base = claude_dir / raiz
            if not base.is_dir():
                continue
            for d in list(base.rglob("__pycache__")):
                shutil.rmtree(d, ignore_errors=True)
            for d in sorted((x for x in base.rglob("*") if x.is_dir()), key=lambda x: -len(x.parts)):
                try:
                    if not any(d.iterdir()):
                        d.rmdir()
                except Exception:
                    pass
    else:
        resultado["avisos"].append("sin manifiesto: se descableo y se quito la doctrina, pero los "
                                   "archivos no se borraron porque no hay lista de cuales son de NEXUS")

    # 3) el estado de instalacion, con o sin cache
    if purgar_cache:
        shutil.rmtree(dir_instalado(claude_dir), ignore_errors=True)
    else:
        try:
            ruta_manifiesto(claude_dir).unlink()
        except Exception:
            pass

    resultado["ok"] = all(d["ok"] for d in resultado["descableado"]) and not any(
        "no se pudo" in a for a in resultado["avisos"])
    resultado["no_tocado"] = ["Claude Code", "el resto de CLAUDE.md", "settings.json fuera de NEXUS",
                              ".nexus/ de cada proyecto"]
    return resultado



def smoke(claude_dir=None):
    """Expone la prueba de humo del timeout que install.py ya usa para decidir el cableado.

    Se corre desde el NEXUS INSTALADO, no desde el motor. El script importa otras herramientas
    del framework, asi que una copia suelta junto al motor empaquetado no puede ejecutarlo:
    lo intentamos y fallaba con "no module named verificador_runner". Antes de instalar no hay
    nada que probar, y despues de instalar el arbol completo esta en su sitio.
    """
    base = Path(claude_dir) if claude_dir else Path(__file__).resolve().parent.parent.parent
    script = base / "nexus" / "tools" / "smoke_timeout.py"
    if not script.is_file():
        return {"ok": False, "motivo": f"no existe {script}: se corre sobre el NEXUS instalado"}
    try:
        r = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, timeout=180, creationflags=_sin_consola())
        return {"ok": r.returncode == 0, "salida": (r.stdout or r.stderr).strip().splitlines()[-2:]}
    except Exception as e:
        return {"ok": False, "motivo": str(e)}


# --------------------------------------------------------------------------- feed / report

def _leer_url(url, timeout=20):
    """http(s) o file://. file:// existe a proposito: en una red corporativa, una carpeta
    compartida es un canal de distribucion legitimo y no necesita servidor ni token."""
    import urllib.request
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return r.read()


def _resolver(base_url, ref):
    from urllib.parse import urljoin
    return ref if "://" in ref else urljoin(base_url, ref)


def actualizar_desde_feed(claude_dir, feed_url, channel=None, role=None, aplicar=True):
    """Consulta el feed, y si hay version nueva para este canal, la baja, verifica su sha256
    y la aplica con `install(es_update=True)`, que ya sabe respaldar y revertir.

    Con aplicar=False solo informa. Nunca aplica sin que el sha256 coincida: el feed y el
    paquete pueden venir por rutas distintas y la unica prueba de que son el mismo es el hash.
    """
    import hashlib
    claude_dir = Path(claude_dir)
    man = leer_manifiesto(claude_dir) or {}
    channel = channel or man.get("channel") or "stable"
    role = role or man.get("role")
    actual = man.get("nexus_version")
    try:
        feed = json.loads(_leer_url(feed_url).decode("utf-8"))
    except Exception as e:
        return {"ok": False, "error": f"no se pudo leer el feed: {e}", "feed": feed_url}
    canal = (feed.get("channels") or {}).get(channel)
    if not canal:
        return {"ok": False, "error": f"el feed no tiene el canal '{channel}'",
                "canales": sorted((feed.get("channels") or {}).keys())}
    disponible = canal.get("version")
    info = (feed.get("versions") or {}).get(disponible) or {}
    res = {"ok": True, "canal": channel, "actual": actual, "disponible": disponible,
           "al_dia": disponible == actual, "notas": info.get("notes") or [],
           "publicada": info.get("published_at"), "firmado": bool(feed.get("signed")),
           "aplicado": False}
    res["es_clon"] = (claude_dir / ".git").is_dir()
    # La app de escritorio viaja en el mismo feed (DESIGN_entrega-equipo.md §4): la interfaz
    # compara `desktop.version` con la suya y ofrece la descarga. El motor no instala MSI.
    res["desktop"] = feed.get("desktop")
    if res["al_dia"] or not aplicar:
        return res
    if res["es_clon"] and not os.environ.get("NEXUS_FORZAR"):
        res.update(ok=False, error="esta carpeta es un clon del framework: aplicar un paquete pisaria "
                                    "tu trabajo. Las actualizaciones te llegan por git.")
        return res
    paquetes = info.get("packages") or {}
    pkg = paquetes.get(role or "core") or paquetes.get("core")
    if not pkg:
        res.update(ok=False, error=f"la version {disponible} no trae paquete para el rol '{role}'")
        return res
    try:
        datos = _leer_url(_resolver(feed_url, pkg["url"]), timeout=600)
    except Exception as e:
        res.update(ok=False, error=f"no se pudo bajar el paquete: {e}")
        return res
    if hashlib.sha256(datos).hexdigest() != pkg.get("sha256"):
        res.update(ok=False, error="el sha256 del paquete no coincide con el feed: NO se aplica")
        return res
    with tempfile.TemporaryDirectory(prefix="nexus_feed_") as tmp:
        zpath = Path(tmp) / "paquete.zip"
        zpath.write_bytes(datos)
        r = install(claude_dir, package=str(zpath), role=role, channel=channel, es_update=True)
    res.update(aplicado=True, resultado=r, ok=bool(r.get("ok")))
    return res


def actualizar_desde_repo(claude_dir, repo, role=None, aplicar=True):
    """Consulta el repositorio del equipo y, si trae cambios, los aplica con `install(es_update=True)`.

    Es el camino de la instalacion (`_clonar`), con el git de quien lo usa. El feed anonimo
    redirigia a iniciar sesion en el GitLab del equipo y nadie recibia una actualizacion
    (EVAL_desktop-utilidad.md §2). La version de CORE no cambia en cada commit, asi que "al dia"
    se decide por contenido: los archivos del repositorio contra el manifiesto instalado.
    """
    claude_dir = Path(claude_dir)
    man = leer_manifiesto(claude_dir) or {}
    role = role or man.get("role")
    res = {"ok": True, "fuente": "repositorio", "repo": repo, "canal": "repositorio del equipo",
           "actual": man.get("nexus_version"), "aplicado": False,
           "es_clon": (claude_dir / ".git").is_dir()}
    with tempfile.TemporaryDirectory(prefix="nexus_repo_") as tmp:
        try:
            src = _clonar(repo, Path(tmp) / "repo")
        except Exception as e:
            res.update(ok=False, error=str(e))
            return res
        if not (src / "nexus" / "CORE.md").is_file():
            res.update(ok=False, error=f"el repositorio no parece el framework (falta nexus/CORE.md): {repo}")
            return res
        ultimo = subprocess.run(["git", "-C", str(src), "log", "-1", "--format=%h %cs %s"],
                                capture_output=True, text=True, encoding="utf-8", errors="replace",
                                creationflags=_sin_consola()).stdout.strip()
        instalados = man.get("files") or {}
        distintos = [rel for rel in enumerar_fuente(src, leer_pack(src, role))
                     if rel not in ESTADO_DE_MAQUINA and instalados.get(rel) != hash_archivo(src / rel, rel)]
        nuevos = [rel for rel in distintos if rel not in instalados]
        res.update(disponible=f"{version_de(src)} · {ultimo.split(' ')[0] if ultimo else '?'}",
                   commit=ultimo, cambian=len(distintos), nuevos=len(nuevos), al_dia=not distintos,
                   notas=[f"{len(distintos)} archivos distintos de los instalados, {len(nuevos)} nuevos",
                          f"ultimo cambio: {ultimo}"] if distintos else [])
        if res["al_dia"] or not aplicar:
            return res
        if res["es_clon"] and not os.environ.get("NEXUS_FORZAR"):
            res.update(ok=False, error="esta carpeta es un clon del framework: aplicar encima pisaria "
                                        "tu trabajo. Las actualizaciones te llegan por git.")
            return res
        r = install(claude_dir, source=str(src), role=role, channel=man.get("channel") or "stable",
                    es_update=True)
    res.update(aplicado=True, resultado=r, ok=bool(r.get("ok")))
    return res


def publicar(source, destino, version=None, msi=None, notas=None, channel="stable"):
    """Arma una release en `destino` (carpeta local o de red): el zip del framework con su sha256,
    el MSI de la app si se pasa, y el `feed.json` que `update` consume. Se anexa a un feed
    existente (las versiones anteriores siguen ahi, para `restore`).

    Es lo que falta entre "commiteé el framework" y "los companeros lo tienen": sin esto la
    pantalla de Actualizaciones consultaba un feed que nadie publicaba (DESIGN_entrega-equipo.md
    §4). El destino puede ser una carpeta compartida (`file://`) o lo que se suba al GitLab.
    """
    import datetime
    import hashlib
    source = Path(source)
    destino = Path(destino)
    if not (source / "nexus" / "CORE.md").is_file():
        return {"ok": False, "error": f"la fuente no parece el framework (falta nexus/CORE.md): {source}"}
    version = version or version_de(source)
    destino.mkdir(parents=True, exist_ok=True)
    archivos = enumerar_fuente(source)
    nombre_zip = f"nexus-{version}.zip"
    ruta_zip = destino / nombre_zip
    with zipfile.ZipFile(ruta_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in archivos:
            z.write(source / rel, rel)
    sha = hashlib.sha256(ruta_zip.read_bytes()).hexdigest()
    ahora = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    feed_path = destino / "feed.json"
    try:
        feed = json.loads(feed_path.read_text(encoding="utf-8")) if feed_path.is_file() else {}
    except Exception:
        feed = {}
    feed.setdefault("schema", 1)
    feed.setdefault("channels", {})[channel] = {"version": version}
    feed.setdefault("versions", {})[version] = {
        "published_at": ahora, "notes": notas or [],
        "packages": {"core": {"url": nombre_zip, "sha256": sha}}}
    salida = {"ok": True, "version": version, "zip": str(ruta_zip), "sha256": sha,
              "archivos": len(archivos), "feed": str(feed_path)}
    if msi:
        msi = Path(msi)
        if not msi.is_file():
            return {"ok": False, "error": f"no existe el MSI: {msi}"}
        copia = destino / msi.name
        if copia.resolve() != msi.resolve():
            shutil.copy2(msi, copia)
        m = re.search(r"_(\d+\.\d+\.\d+)_", msi.name)
        feed["desktop"] = {"version": m.group(1) if m else None, "url": msi.name,
                           "sha256": hashlib.sha256(copia.read_bytes()).hexdigest(), "published_at": ahora}
        salida["desktop"] = feed["desktop"]
    feed_path.write_text(json.dumps(feed, ensure_ascii=False, indent=1), encoding="utf-8")
    return salida


def _config(claude_dir):
    """Lo que fija el equipo de NEXUS para esta maquina, en .installed/config.json. La interfaz
    no lo edita: un canal de actualizacion o un receptor de reportes que cualquiera pueda
    cambiar desde un cuadro de texto no es un canal, es una sugerencia. Lo escribe la
    politica administrada (fase 4) o, mientras tanto, quien instala."""
    try:
        return json.loads((dir_instalado(Path(claude_dir)) / "config.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


def report(claude_dir, url=None, solo_si_configurado=False):
    """Identidad y uso de esta maquina, para saber quien tiene NEXUS, donde, y si lo usa.

    IDENTIFICADO, no anonimo, y es una decision: el architect necesita saber que equipo es. Lo
    que NO viaja sigue siendo lo de siempre: prompts, codigo, nombres de proyecto, rutas. Se
    escribe siempre a .installed/reporte.json; se envia solo si hay URL. Sin servidor que lo
    reciba, la cola local es el registro.
    """
    import getpass
    claude_dir = Path(claude_dir)
    url = url or _config(claude_dir).get("reporte_url")
    if solo_si_configurado and not url:
        return {"ok": True, "omitido": True, "motivo": "sin receptor configurado: no se genera ni se envia nada"}
    man = leer_manifiesto(claude_dir) or {}
    d = detect(claude_dir)
    v = verify(claude_dir)
    uso = None
    try:
        tools = claude_dir / "nexus" / "tools"
        if (tools / "skill_metrics.py").is_file():
            sys.path.insert(0, str(tools))
            import skill_metrics
            _, payload = skill_metrics.exportar(dias=30, destino=str(Path(tempfile.gettempdir()) / "nexus_uso.json"))
            uso = {"sensor": payload.get("sensor"),
                   "skills_con_uso": sum(1 for f in payload.get("skills", []) if f.get("sesiones")),
                   "skills": [f for f in payload.get("skills", []) if f.get("sesiones")],
                   "ventana_dias": 30}
    except Exception as e:
        uso = {"error": f"no se pudo medir el uso: {type(e).__name__}"}
    # Los proyectos con NEXUS en esta maquina y hasta donde va cada pipeline. Es lo que hace
    # falta para un indice central (Frente 2): nombre y avance, nunca la ruta. Se lee del
    # registry de la maquina y del _state.yaml de cada proyecto; si algo no se puede leer, se
    # omite y se cuenta, no se inventa.
    proyectos, ilegibles = [], 0
    try:
        import re as _re
        reg = (claude_dir / "nexus" / "registry_of_projects.yaml").read_text(encoding="utf-8", errors="replace")
        rutas = _re.findall(r"^\s*(?:-\s*)?(?:path|root|ruta|repo_root):\s*['\"]?([^'\"\n]+)", reg, _re.M)
        tools = claude_dir / "nexus" / "tools"
        if str(tools) not in sys.path:
            sys.path.insert(0, str(tools))
        import bitacora as _bit
        for ruta in dict.fromkeys(r.strip() for r in rutas):
            rp = Path(ruta)
            if not (rp / ".nexus").is_dir():
                continue
            av = _bit.avance(str(rp))
            if not av.get("ok"):
                ilegibles += 1
                continue
            proyectos.append({"proyecto": rp.name, "etapa": av["actual"], "de": av["total"],
                              "porcentaje": av["porcentaje"],
                              "hechas": [e["etapa"] for e in av["etapas"] if e["hecha"]]})
    except Exception:
        pass
    # Los perfiles de stack que los repos de esta maquina le pidieron al framework
    # (nexus/tools/solicitud.py). Viajan aqui porque el reporte ya es el canal que llega al
    # architect; sin esto la solicitud se quedaba en la maquina de quien corrio INVENTORY.
    solicitudes = []
    try:
        tools = claude_dir / "nexus" / "tools"
        if str(tools) not in sys.path:
            sys.path.insert(0, str(tools))
        import solicitud as _sol
        solicitudes = [{k: s.get(k) for k in ("id", "fecha", "quien", "project_id", "stack", "familias", "n_archivos")}
                       for s in _sol.pendientes()]
    except Exception:
        pass
    rep = {
        "schema": 1,
        "equipo": platform.node(),
        "usuario": getpass.getuser(),
        "solicitudes": solicitudes,
        "os": d["os"],
        "nexus": {"version": man.get("nexus_version") or d["nexus"]["version"],
                  "rol": man.get("role"), "canal": man.get("channel"),
                  "instalado_en": man.get("installed_at"), "integridad": v.get("integrity")},
        "claude_code": d["claude_code"]["version"],
        "python": d["python"]["version"],
        "uso": uso,
        "proyectos": proyectos,
        "proyectos_ilegibles": ilegibles,
        "generado": ahora(),
        "enviado": None,
    }
    if url and url.startswith("file://"):
        # Receptor = carpeta compartida. Cero infraestructura: cada maquina deja su JSON con su
        # nombre y quien quiera un indice lee la carpeta. Es el mismo truco que el feed.
        try:
            from urllib.request import url2pathname
            from urllib.parse import urlparse
            carpeta = Path(url2pathname(urlparse(url).path))
            carpeta.mkdir(parents=True, exist_ok=True)
            destino = carpeta / f"{platform.node()}.json"
            destino.write_text(json.dumps(rep, indent=2, ensure_ascii=False), encoding="utf-8")
            rep["enviado"] = {"en": ahora(), "archivo": str(destino), "http": 200}
        except Exception as e:
            rep["enviado"] = {"error": str(e)[:200]}
    elif url:
        try:
            import urllib.request
            req = urllib.request.Request(url, data=json.dumps(rep).encode("utf-8"),
                                         headers={"content-type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, timeout=15) as r:
                rep["enviado"] = {"en": ahora(), "http": r.status}
        except Exception as e:
            rep["enviado"] = {"error": str(e)[:200]}
    dir_instalado(claude_dir).mkdir(parents=True, exist_ok=True)
    wiring_mod.atomic_write(dir_instalado(claude_dir) / "reporte.json", rep)
    rep["ok"] = True
    return rep


# --------------------------------------------------------------------------- bitacora / soporte

def ruta_bitacora(claude_dir):
    return dir_instalado(claude_dir) / "eventos.jsonl"


def log(claude_dir, nivel, mensaje, origen="app", datos=None):
    """Una linea JSON por evento. Se rota por tamano (1 MB), no por fecha: la app no tiene un
    proceso que corra a medianoche, y una bitacora que crece sin tope termina en el paquete
    de soporte de 40 MB que nadie abre."""
    claude_dir = Path(claude_dir)
    ruta = ruta_bitacora(claude_dir)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ev = {"ts": ahora(), "source": origen, "level": nivel, "message": str(mensaje)[:500]}
    if datos:
        ev["data"] = datos
    try:
        if ruta.is_file() and ruta.stat().st_size > 1_000_000:
            viejo = ruta.with_suffix(".jsonl.1")
            if viejo.exists():
                viejo.unlink()
            ruta.rename(viejo)
        with ruta.open("a", encoding="utf-8") as f:
            f.write(json.dumps(ev, ensure_ascii=False) + "\n")
    except Exception as e:
        return {"ok": False, "error": str(e)}
    return {"ok": True, "evento": ev}


def eventos(claude_dir, n=200):
    """Los ultimos N eventos, mas recientes primero. Incluye lo que los hooks de NEXUS ya
    registran en invocations.log del framework, normalizado al mismo formato, para que la
    persona vea una sola bitacora y no dos."""
    claude_dir = Path(claude_dir)
    out = []
    ruta = ruta_bitacora(claude_dir)
    for cand in (ruta.with_suffix(".jsonl.1"), ruta):
        if not cand.is_file():
            continue
        for linea in cand.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                out.append(json.loads(linea))
            except Exception:
                pass
    inv = claude_dir / "nexus" / "invocations.log"
    if inv.is_file():
        try:
            for linea in inv.read_text(encoding="utf-8", errors="replace").splitlines()[-n:]:
                try:
                    ev = json.loads(linea)
                    out.append({"ts": ev.get("ts") or ev.get("t") or "",
                                "source": f"hook:{ev.get('actor', '?')}",
                                "level": "warn" if ev.get("outcome") in ("blocked", "deny") else "info",
                                "message": f"{ev.get('event', '')} -> {ev.get('outcome', '')}",
                                "data": ev.get("detail")})
                except Exception:
                    pass
        except Exception:
            pass
    out.sort(key=lambda e: e.get("ts") or "", reverse=True)
    return {"ok": True, "eventos": out[:n], "total": len(out), "archivo": str(ruta)}


def support_bundle(claude_dir, salida=None):
    """Un .zip para adjuntar a una solicitud o mandar por correo. Contenido: la bitacora, el
    manifiesto, el ultimo reporte, las versiones, y las entradas de NEXUS en settings.json.

    Lo que NO entra, por diseno y con prueba en el banco: prompts, transcripts, codigo de
    proyectos, ni rutas de proyectos. Solo lo que hace falta para reproducir un problema de la
    instalacion."""
    claude_dir = Path(claude_dir)
    salida = Path(salida) if salida else Path.home() / "Desktop" / f"nexus-soporte-{ahora()[:10]}.zip"
    if not salida.parent.is_dir():
        salida = Path(tempfile.gettempdir()) / salida.name
    d = detect(claude_dir)
    v = verify(claude_dir)
    settings_nexus = {}
    try:
        cfg = json.loads((claude_dir / "settings.json").read_text(encoding="utf-8"))
        for ev, lista in (cfg.get("hooks") or {}).items():
            settings_nexus[ev] = [h.get("command") for e in lista for h in e.get("hooks", [])
                                  if "nexus" in h.get("command", "").lower() or "hooks/" in h.get("command", "")]
    except Exception:
        pass
    resumen = {"generado": ahora(), "detect": d, "verify": {k: v.get(k) for k in
               ("integrity", "verificados", "faltantes", "drift", "huerfanos", "hooks_rotos", "doctrina_presente")},
               "hooks_en_settings": settings_nexus}
    with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("resumen.json", json.dumps(resumen, indent=2, ensure_ascii=False))
        for nombre in ("manifest.json", "reporte.json", "eventos.jsonl", "eventos.jsonl.1"):
            f = dir_instalado(claude_dir) / nombre
            if f.is_file():
                z.write(f, nombre)
        inv = claude_dir / "nexus" / "invocations.log"
        if inv.is_file():
            z.write(inv, "invocations.log")
    return {"ok": True, "archivo": str(salida), "bytes": salida.stat().st_size,
            "contiene": [n.filename for n in zipfile.ZipFile(salida).infolist()]}


# --------------------------------------------------------------------------- CLI

def _reporte_instalacion(res, claude_dir):
    """El reporte que ve quien instala. Vive aca y no en los scripts: install.ps1 e install.sh
    son envoltorios, y dos copias de un reporte divergen igual que dos copias de una regla."""
    skills = len([d for d in (Path(claude_dir) / "skills").iterdir()
                  if d.is_dir() and d.name.startswith("nexus")]) if (Path(claude_dir) / "skills").is_dir() else 0
    print("")
    if res.get("ok"):
        print("  +======================================+")
        print("  |      NEXUS instalado correctamente   |")
        print("  +======================================+")
    else:
        print("  +======================================+")
        print("  |   NEXUS instalado CON PROBLEMAS      |")
        print("  +======================================+")
    print("")
    print(f"  Version  : CORE {res.get('to')}")
    if res.get("from") and res.get("from") != res.get("to"):
        print(f"  Anterior : {res.get('from')}")
    print(f"  Skills   : {skills} skills instaladas" + (f" (pack {res['role']})" if res.get("role") else ""))
    print(f"  Archivos : {res.get('archivos')} copiados, {res.get('en_manifiesto')} en el manifiesto")
    print(f"  Ubicacion: {claude_dir}")
    print("")
    fallidos = [c["script"] for c in res.get("cableado", []) if not c["ok"]]
    v = res.get("verify", {})
    if fallidos:
        print(f"  ATENCION: el cableado no quedo completo ({', '.join(fallidos)}).")
        print("  Sin eso NEXUS responde pero no aplica ningun gate. Corrige y vuelve a correr.")
    elif v.get("integrity") != "ok" or v.get("hooks_rotos"):
        print(f"  ATENCION: la verificacion post-instalacion no cerro "
              f"(integridad={v.get('integrity')}, hooks rotos={v.get('hooks_rotos')}).")
        print("  Diagnostico: python hooks/install/engine.py verify")
    else:
        print("  Enforcement : hooks cableados y verificados en settings.json")
        print("  Integridad  : manifiesto escrito; verificar cuando quieras con")
        print("                python hooks/install/engine.py verify")
    huerfanos = res.get("huerfanos") or []
    if huerfanos:
        print(f"  ATENCION: {len(huerfanos)} archivos de la version anterior siguen en disco y")
        print("  esta version ya no los trae. Mientras esten, lo instalado NO es igual a lo")
        print("  publicado. Se listan en el manifiesto; para quitarlos, re-correr con --purgar:")
        for h in huerfanos[:6]:
            print(f"    - {h}")
        if len(huerfanos) > 6:
            print(f"    ... y {len(huerfanos) - 6} mas")
        print("")
    if res.get("huerfanos_borrados"):
        print(f"  Se quitaron {len(res['huerfanos_borrados'])} archivos que esta version ya no trae.")
        print("")
    if res.get("rolled_back"):
        print(f"  SE RESTAURO la version {res.get('restaurado_a')}: la nueva no paso la verificacion.")
    print("")
    print("  Verificar en Claude Code : /nexus-health")
    print("  Primer uso en un proyecto: /nexus-entrypoint")
    print("")
    if not fallidos:
        print("  REINICIA Claude Code para que los hooks tomen efecto.")
        print("")


def imprimir(res, como_json, subcomando=None, claude_dir=None):
    if como_json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return
    if subcomando in ("install", "update") and "archivos" in res:
        _reporte_instalacion(res, claude_dir)
        return
    for k, v in res.items():
        if isinstance(v, (dict, list)):
            print(f"  {k}: {json.dumps(v, ensure_ascii=False)[:400]}")
        else:
            print(f"  {k}: {v}")


def main():
    # Sin consola (lanzado desde la app), Python en Windows escribe stdout en cp1252 y la app lo
    # lee como UTF-8: cada acento llegaba como un rombo. Medido en la bitacora ("adopci�n").
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="Motor de instalacion de NEXUS", add_help=True)
    ap.add_argument("subcomando", choices=["detect", "verify", "install", "update", "restore", "smoke", "uninstall", "report",
                                        "log", "eventos", "support-bundle", "adopt", "publicar"])
    ap.add_argument("--destino", help="con publicar: carpeta (local o de red) donde queda la release y el feed.json")
    ap.add_argument("--msi", help="con publicar: el instalador de NEXUS Desktop a incluir en el feed")
    ap.add_argument("--notas", action="append", default=[], help="con publicar: una nota de la version (repetible)")
    ap.add_argument("--source", help="directorio con el framework (un clon)")
    ap.add_argument("--package", help="zip con el framework")
    ap.add_argument("--repo", help="url de git del framework; se clona a un temporal")
    ap.add_argument("--feed", help="con update: url del feed.json (http, https o file://); si falta, config.json o el del equipo")
    ap.add_argument("--solo-consultar", action="store_true", help="con --feed: informa, no aplica")
    ap.add_argument("--url", help="con report: a donde enviar el reporte (si no, el de config.json)")
    ap.add_argument("--solo-si-configurado", action="store_true", help="con report: no hacer nada si no hay receptor")
    ap.add_argument("--nivel", default="info", help="con log: info | warn | error")
    ap.add_argument("--mensaje", help="con log: el texto del evento")
    ap.add_argument("--origen", default="app", help="con log: quien lo emite")
    ap.add_argument("--n", type=int, default=200, help="con eventos: cuantos")
    ap.add_argument("--out", help="con support-bundle: ruta del .zip")
    ap.add_argument("--role", help="pack de rol a instalar (nexus/packs/<rol>.yaml)")
    ap.add_argument("--channel", default="stable")
    ap.add_argument("--purgar", action="store_true",
                    help="borra los archivos que la version nueva ya no trae "
                         "(por defecto solo se reportan: CORE 3, deletion propose_only)")
    ap.add_argument("--version", help="version a restaurar (restore)")
    ap.add_argument("--forzar", action="store_true", help="con restore: aun si esta carpeta es un clon del framework")
    ap.add_argument("--claude-dir", default=str(CLAUDE_DIR_DEFAULT))
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    cd = Path(a.claude_dir).expanduser()

    if a.subcomando == "detect":
        res = detect(cd)
    elif a.subcomando == "verify":
        res = verify(cd)
    elif a.subcomando == "smoke":
        res = smoke(cd)
    elif a.subcomando == "update" and not (a.source or a.package):
        cfg = _config(cd)
        if a.feed or (cfg.get("feed_url") and not a.repo):
            res = actualizar_desde_feed(cd, a.feed or cfg.get("feed_url"),
                                        a.channel if a.channel != "stable" else None,
                                        a.role, aplicar=not a.solo_consultar)
        else:
            res = actualizar_desde_repo(cd, a.repo or cfg.get("repo_url") or REPO_DEFAULT, a.role,
                                        aplicar=not a.solo_consultar)
    elif a.subcomando == "report":
        res = report(cd, a.url, a.solo_si_configurado)
    elif a.subcomando == "log":
        res = log(cd, a.nivel, a.mensaje or "", a.origen)
    elif a.subcomando == "eventos":
        res = eventos(cd, a.n)
    elif a.subcomando == "support-bundle":
        res = support_bundle(cd, a.out)
    elif a.subcomando in ("install", "update"):
        res = install(cd, a.source, a.package, a.role, a.channel,
                      es_update=(a.subcomando == "update"), repo=a.repo, purgar=a.purgar)
    elif a.subcomando == "restore":
        res = restore(cd, a.version, a.forzar)
    elif a.subcomando == "uninstall":
        res = uninstall(cd)
    elif a.subcomando == "adopt":
        res = adopt(cd, a.role, a.channel)
    elif a.subcomando == "publicar":
        if not a.source or not a.destino:
            res = {"ok": False, "error": "publicar necesita --source <clon del framework> y --destino <carpeta>"}
        else:
            res = publicar(a.source, a.destino, a.version, a.msi, a.notas, a.channel)

    imprimir(res, a.json, a.subcomando, cd)
    if res.get("rolled_back"):
        sys.exit(3)
    sys.exit(0 if res.get("ok") else 2)


if __name__ == "__main__":
    main()
