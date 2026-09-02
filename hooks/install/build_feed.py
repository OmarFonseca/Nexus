#!/usr/bin/env python3
"""
NEXUS framework - empaqueta una version por rol y arma el feed que la app consulta.

PROBLEMA QUE RESUELVE: hasta hoy "actualizar NEXUS" era volver a correr el instalador, que
clona la rama por defecto. Eso no tiene version fijable, ni canal, ni forma de saber si lo que
llego es lo que se publico. Este script convierte un tag del repo en artefactos con hash: un
.zip por rol y un feed.json que los indexa.

CADENA DE CONFIANZA, declarada sin adornos:
  - sha256 por paquete: SIEMPRE. Detecta corrupcion y transporte roto. No detecta un
    atacante que reescriba el feed y el paquete a la vez.
  - firma minisign del feed: cuando la herramienta este disponible en el runner. Es la que
    convierte el sha256 en garantia de origen. Si falta, el feed sale sin firmar y lo DICE en
    `signed: false`; el motor decide si acepta eso. Preferir un feed sin firma declarada a
    bloquear la entrega por una dependencia de infraestructura (DESIGN-20260902-1, [H]).

USO
    python hooks/install/build_feed.py --version 1.30.0 --out dist/ [--base-url <url>]
    python hooks/install/build_feed.py --version 1.30.0 --out dist/ --sign
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from engine import enumerar_fuente, leer_pack, version_de

RAIZ = Path(__file__).resolve().parent.parent.parent


def packs_disponibles(source):
    d = Path(source) / "nexus" / "packs"
    if not d.is_dir():
        return []
    return sorted(p.stem for p in d.glob("*.yaml") if not p.stem.startswith("_"))


def empaquetar(source, rol, destino):
    """Un .zip con exactamente los archivos que engine.py instalaria para ese rol.

    Se usa la MISMA enumeracion que la instalacion: si divergen, el paquete trae archivos que
    el motor no instala o al reves, y el manifiesto nunca cierra.
    """
    pack = leer_pack(source, rol) if rol != "core" else None
    archivos = enumerar_fuente(source, pack)
    destino.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in archivos:
            z.write(Path(source) / rel, rel)
    data = destino.read_bytes()
    return {
        "url": destino.name,
        "sha256": hashlib.sha256(data).hexdigest(),
        "size": len(data),
        "archivos": len(archivos),
    }


def firmar(path):
    """Firma minisign si la herramienta esta. Devuelve si firmo, sin abortar si no."""
    if not shutil.which("minisign"):
        return False, "minisign no esta en el runner"
    try:
        r = subprocess.run(["minisign", "-S", "-m", str(path)],
                           capture_output=True, text=True, timeout=120)
        return r.returncode == 0, (r.stderr or r.stdout).strip()
    except Exception as e:
        return False, str(e)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", help="version a publicar (default: la de CORE.md)")
    ap.add_argument("--source", default=str(RAIZ))
    ap.add_argument("--out", default="dist")
    ap.add_argument("--channel", default="stable")
    ap.add_argument("--base-url", default="")
    ap.add_argument("--min-app", default="0.3.0")
    ap.add_argument("--sign", action="store_true")
    a = ap.parse_args()

    source = Path(a.source).resolve()
    version = a.version or version_de(source)
    if version == "desconocida":
        print("no se pudo determinar la version (nexus/CORE.md sin `version:`)")
        sys.exit(2)
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)

    paquetes = {}
    for rol in ["core"] + packs_disponibles(source):
        info = empaquetar(source, rol, out / f"nexus-{version}-{rol}.zip")
        if a.base_url:
            info["url"] = f"{a.base_url.rstrip('/')}/{info['url']}"
        paquetes[rol] = info
        print(f"  {rol:<14} {info['archivos']:>4} archivos  {info['size']:>9} bytes")

    feed = {
        "schema": 1,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "signed": False,
        "channels": {a.channel: {"version": version, "min_app": a.min_app}},
        "versions": {version: {
            "published_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "packages": paquetes,
        }},
    }
    feed_path = out / "feed.json"
    feed_path.write_text(json.dumps(feed, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if a.sign:
        ok, detalle = firmar(feed_path)
        feed["signed"] = ok
        feed_path.write_text(json.dumps(feed, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"  firma: {'ok' if ok else 'NO firmado -- ' + detalle}")

    print(f"  feed  : {feed_path}")
    sys.exit(0)


if __name__ == "__main__":
    main()
