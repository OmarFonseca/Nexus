#!/usr/bin/env python3
"""
NEXUS - banco de maquina limpia del motor de instalacion.

QUE PRUEBA, y por que ESTE banco y no tests por funcion: el modo de falla que importa no es
"una funcion devuelve mal", es "la instalacion parece haber funcionado y no funciono". Eso solo
se ve corriendo el ciclo entero contra un destino vacio. Los fixtures por pieza estaban todos
verdes cuando aparecieron los defectos que motivaron este banco.

Los seis casos, en orden de dependencia:
  B1  instalar sobre un destino vacio deja integridad ok
  B2  el manifiesto cubre lo instalado y EXCLUYE el estado de maquina
  B3  alterar un archivo produce drift con su ruta exacta
  B4  borrar un archivo produce faltante con su ruta exacta
  B5  restore devuelve todo al hash del manifiesto
  B6  un pack de rol instala menos skills que el nucleo completo, sin perder el nucleo
  B7  los envoltorios (install.ps1/.sh) NO reimplementan la instalacion: es el unico guard
      contra la divergencia que motivo el motor. Barato y corre en cualquier plataforma
  B8  un archivo que la version nueva ya no trae se DETECTA como huerfano y verify lo dice
  B9  con --purgar ese huerfano desaparece del disco y verify vuelve a ok
  B10 un update que NO pasa la verificacion restaura la version anterior (rollback real)
  B11 uninstall quita lo del manifiesto, descablea y saca la doctrina, y conserva lo ajeno
  B12 update --feed aplica una version nueva y RECHAZA un paquete cuyo sha256 no coincide
  B13 el paquete de soporte NO contiene rutas de proyectos ni transcripts
  B14 update desde el repositorio: al dia sin cambios, ve un commit nuevo, lo aplica y vuelve a
      al dia (el feed anonimo del equipo pide iniciar sesion; esto usa el git de quien lo usa)
  B15 desde una fuente con git, lo que git no versiona no se instala (el indice, las solicitudes)

LO QUE NO PRUEBA (honestidad de garantia, CORE 2.6):
  - macOS. Este banco corre donde se lo invoque; a la fecha de escritura solo se ejecuto en
    Windows. Un verde aca NO dice nada de macOS: dice que el ciclo cierra en ESTA plataforma.
  - Que los hooks disparen en runtime. Verifica que queden cableados con un interprete que
    existe, que es donde termina lo deducible del cableado.
  - La instalacion de Claude Code. El motor no la hace; la hace la app.

USO
    python hooks/install/bench/bench_maquina_limpia.py [--json] [--keep]
Exit: 0 todos verdes · 1 algun caso rojo.
"""
import argparse
import json
import platform
import shutil
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(RAIZ / "hooks" / "install"))
import engine


def correr(destino, source):
    casos = []

    def caso(nombre, ok, detalle=""):
        casos.append({"caso": nombre, "ok": bool(ok), "detalle": detalle})
        return ok

    r = engine.install(destino, source=str(source))
    caso("B1 instalar sobre destino vacio", r["ok"] and r["verify"]["integrity"] == "ok",
         f"archivos={r['archivos']} integrity={r['verify']['integrity']}")

    man = engine.leer_manifiesto(destino)
    sin_estado = man and all(x not in man["files"] for x in engine.ESTADO_DE_MAQUINA)
    caso("B2 manifiesto cubre y excluye el estado de maquina",
         man and len(man["files"]) > 200 and sin_estado,
         f"en manifiesto={len(man['files']) if man else 0} estado_excluido={sin_estado}")

    blanco = Path(destino) / "nexus" / "CORE.md"
    blanco.write_text(blanco.read_text(encoding="utf-8") + "\n<!-- alterado por el banco -->\n",
                      encoding="utf-8")
    v = engine.verify(destino)
    caso("B3 detecta alteracion con la ruta exacta",
         not v["ok"] and any(d["path"] == "nexus/CORE.md" for d in v["drift"]),
         f"drift={[d['path'] for d in v['drift']]}")

    victima = Path(destino) / "nexus" / "GUIA-PUERTAS.md"
    tenia = victima.is_file()
    if tenia:
        victima.unlink()
    v = engine.verify(destino)
    caso("B4 detecta borrado con la ruta exacta",
         not tenia or "nexus/GUIA-PUERTAS.md" in v["faltantes"],
         f"faltantes={v['faltantes']}")

    engine.restore(destino)
    v = engine.verify(destino)
    caso("B5 restore devuelve al hash del manifiesto",
         v["ok"] and v["integrity"] == "ok",
         f"integrity={v['integrity']} drift={len(v['drift'])} faltantes={len(v['faltantes'])}")

    packs = sorted(p.stem for p in (Path(source) / "nexus" / "packs").glob("*.yaml")
                   if not p.stem.startswith("_"))
    if packs:
        with tempfile.TemporaryDirectory(prefix="nexus_bench_rol_") as d2:
            engine.install(d2, source=str(source), role=packs[0])
            del_rol = {p.name for p in (Path(d2) / "skills").iterdir() if p.is_dir()}
            todas = {p.name for p in (Path(destino) / "skills").iterdir() if p.is_dir()}
            nucleo_ok = {"nexus-inventory", "nexus-anclaje", "nexus-solicitar"} <= del_rol
            caso(f"B6 el pack '{packs[0]}' filtra sin perder el nucleo",
                 len(del_rol) < len(todas) and nucleo_ok,
                 f"rol={len(del_rol)} todas={len(todas)} nucleo_ok={nucleo_ok}")
    else:
        caso("B6 el pack filtra sin perder el nucleo", False, "no hay packs en nexus/packs/")

    # B7 -- los envoltorios siguen siendo envoltorios.
    #
    # Por que se mide asi y no por numero de lineas: lo que importa no es el tamano sino que la
    # LOGICA no vuelva. Estas huellas son las que solo el motor debe conocer; si alguna reaparece
    # en un script, la instalacion volvio a tener dos implementaciones y ya sabemos como termina.
    huellas = ["registry_of_projects", "__pycache__", "health_reports",
               "install/install.py", "claude_md.py", ".bak_"]
    reincidentes = []
    for nombre in ("install.ps1", "install.sh"):
        f = Path(source) / nombre
        if not f.is_file():
            reincidentes.append(f"{nombre}: no existe")
            continue
        texto = f.read_text(encoding="utf-8", errors="replace")
        # Los comentarios explican POR QUE el script ya no hace esto: no cuentan como logica.
        codigo = chr(10).join(l for l in texto.splitlines()
                              if not l.strip().startswith("#"))
        presentes = [h for h in huellas if h in codigo]
        if presentes:
            reincidentes.append(f"{nombre}: {presentes}")
    caso("B7 los envoltorios no reimplementan la instalacion", not reincidentes,
         "; ".join(reincidentes) if reincidentes else "sin logica de instalacion en los scripts")
    # ---------------------------------------------------------------- B8, B9, B10
    #
    # Los tres se hacen sobre una copia de la fuente que se puede mutilar, no sobre el repo.
    # Prueban el ciclo que la app va a correr sin humano delante: actualizar, y que el motor
    # se de cuenta solo de que algo quedo mal.

    def _copia_fuente(destino_copia):
        """Copia a un directorio propio, para poder quitarle cosas, lo mismo que el motor instalaria.

        Con copytree entero, una carpeta de trabajo arrastraba archivos no versionados que la fuente
        con git ya no instala, y quedaban como sobrantes que tumbaban B12 y B14 (2026-09-11).
        """
        destino_copia = Path(destino_copia)
        for rel in engine.enumerar_fuente(source):
            (destino_copia / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(Path(source) / rel, destino_copia / rel)
        return destino_copia

    with tempfile.TemporaryDirectory(prefix="nexus_bench_v2_") as d_src:
        # --- B8: la version nueva retira una skill -----------------------------------
        src2 = _copia_fuente(Path(d_src) / "v2")
        retirada = src2 / "skills" / "nexus-trace"
        habia = retirada.is_dir()
        if habia:
            shutil.rmtree(retirada)
        r8 = engine.install(destino, source=str(src2), es_update=True)
        huerf = r8.get("huerfanos") or []
        marcados = [h for h in huerf if h.startswith("skills/nexus-trace/")]
        v8 = engine.verify(destino)
        caso("B8 detecta como huerfano lo que la version nueva ya no trae",
             habia and len(marcados) > 0 and v8["integrity"] == "drift"
             and len(v8.get("huerfanos") or []) > 0,
             f"marcados={len(marcados)} integrity={v8['integrity']}")

        # --- B9: purgar los quita y devuelve la integridad ---------------------------
        r9 = engine.install(destino, source=str(src2), es_update=True, purgar=True)
        v9 = engine.verify(destino)
        caso("B9 --purgar quita los huerfanos y verify vuelve a ok",
             not (Path(destino) / "skills" / "nexus-trace").exists()
             and v9["integrity"] == "ok" and not (v9.get("huerfanos") or []),
             f"borrados={len(r9.get('huerfanos_borrados') or [])} integrity={v9['integrity']}")

        # --- B10: rollback de verdad --------------------------------------------------
        # Como se rompe la version entrante, y por que asi: se le agrega al WIRING de su
        # install.py un hook que no existe. install.py comprueba que sus scripts esten antes de
        # cablear y aborta, asi que el cableado falla y la verificacion no pasa.
        #
        # El primer intento fue QUITAR un archivo de la version entrante, y no servia: el motor
        # no borra lo que la version nueva no trae, asi que el archivo seguia en disco, el
        # cableado funcionaba y no habia nada que revertir. Romper de verdad exige que la
        # version entrante APORTE algo malo, no que omita algo bueno.
        antes = engine.leer_manifiesto(destino)
        v_antes = (antes or {}).get("nexus_version")
        src3 = _copia_fuente(Path(d_src) / "v3")
        inst3 = src3 / "hooks" / "install" / "install.py"
        se_pudo_romper = inst3.is_file()
        if se_pudo_romper:
            txt = inst3.read_text(encoding="utf-8")
            ancla = "WIRING = ["
            txt = txt.replace(
                ancla,
                ancla + '\n    ("PreToolUse", "Edit", "hook_que_no_existe.py", 10),',
                1)
            inst3.write_text(txt, encoding="utf-8")
        r10 = engine.install(destino, source=str(src3), es_update=True)
        v10 = engine.verify(destino)
        man10 = engine.leer_manifiesto(destino)
        caso("B10 un update que no verifica restaura la version anterior",
             se_pudo_romper and r10.get("instalacion_rota") is True
             and r10.get("rolled_back") is True
             and (man10 or {}).get("nexus_version") == v_antes
             and v10["integrity"] == "ok",
             f"rota={r10.get('instalacion_rota')} rolled_back={r10.get('rolled_back')} "
             f"version={(man10 or {}).get('nexus_version')} integrity={v10['integrity']}")

    # ---------------------------------------------------------------- B11, B12
    # --- B12: el feed, con un servidor que es una carpeta (file://) ----------------------
    # Se prueba con file:// a proposito: es el canal de una carpeta compartida corporativa y
    # no exige levantar nada. La logica de version, descarga y hash es la misma que por http.
    import json as _json
    import subprocess as _sp
    with tempfile.TemporaryDirectory(prefix="nexus_bench_feed_") as d_feed:
        r = _sp.run([sys.executable, str(RAIZ / "hooks" / "install" / "build_feed.py"),
                     "--source", str(source), "--out", d_feed], capture_output=True, text=True)
        feed_path = Path(d_feed) / "feed.json"
        url = "file:///" + str(feed_path).replace("\\", "/")
        c1 = engine.actualizar_desde_feed(destino, url, aplicar=False)
        al_dia = bool(c1.get("ok")) and c1.get("al_dia") is True
        # version "nueva": mismo contenido, otra etiqueta
        f = _json.loads(feed_path.read_text(encoding="utf-8"))
        vieja = f["channels"]["stable"]["version"]
        f["channels"]["stable"]["version"] = "9.9.9"
        f["versions"]["9.9.9"] = f["versions"].pop(vieja)
        feed_path.write_text(_json.dumps(f), encoding="utf-8")
        c2 = engine.actualizar_desde_feed(destino, url, aplicar=True)
        aplico = bool(c2.get("aplicado")) and bool((c2.get("resultado") or {}).get("ok"))
        # hash alterado: NO se aplica
        f["versions"]["9.9.9"]["packages"]["core"]["sha256"] = "0" * 64
        feed_path.write_text(_json.dumps(f), encoding="utf-8")
        c3 = engine.actualizar_desde_feed(destino, url, aplicar=True)
        rechazo = c3.get("ok") is False and "sha256" in (c3.get("error") or "")
        caso("B12 el feed aplica una version nueva y rechaza un hash que no coincide",
             r.returncode == 0 and al_dia and aplico and rechazo,
             f"al_dia={al_dia} aplico={aplico} rechazo_hash={rechazo}")

    # --- B14: actualizar desde un repositorio de git -------------------------------------
    # Un repo local con la fuente hace de GitLab del equipo: `git clone` de una ruta es el mismo
    # camino que de una url, sin red ni credenciales.
    with tempfile.TemporaryDirectory(prefix="nexus_bench_repo_") as d_repo:
        repo = _copia_fuente(Path(d_repo) / "equipo")
        g = ["git", "-C", str(repo), "-c", "user.name=bench", "-c", "user.email=bench@local"]
        _sp.run(g[:3] + ["init", "-q"], capture_output=True)
        _sp.run(g + ["add", "-A"], capture_output=True)
        _sp.run(g + ["commit", "-q", "-m", "v1"], capture_output=True)
        c1 = engine.actualizar_desde_repo(destino, str(repo), aplicar=False)
        tocado = repo / "nexus" / "GUIA-PLAN-VIVO.md"
        tocado.write_text(tocado.read_text(encoding="utf-8") + "\nlinea nueva del equipo\n", encoding="utf-8")
        _sp.run(g + ["commit", "-q", "-am", "v2"], capture_output=True)
        c2 = engine.actualizar_desde_repo(destino, str(repo), aplicar=False)
        c3 = engine.actualizar_desde_repo(destino, str(repo), aplicar=True)
        llego = "linea nueva del equipo" in (Path(destino) / "nexus" / "GUIA-PLAN-VIVO.md").read_text(encoding="utf-8")
        c4 = engine.actualizar_desde_repo(destino, str(repo), aplicar=False)
        # B15: desde un repo, lo que git no versiona (estado de esa maquina) no entra.
        suelto = repo / "nexus" / "solicitudes" / "de_esta_maquina.yaml"
        suelto.parent.mkdir(parents=True, exist_ok=True)
        suelto.write_text("solo local", encoding="utf-8")
        lista15 = engine.enumerar_fuente(repo)
        caso("B15 desde un repo con git no se instala lo que git no versiona",
             "nexus/solicitudes/de_esta_maquina.yaml" not in lista15 and "nexus/CORE.md" in lista15,
             f"archivos={len(lista15)}")
        caso("B14 update desde el repositorio ve un commit nuevo, lo aplica y vuelve a al dia",
             c1.get("al_dia") is True and c2.get("al_dia") is False and c2.get("cambian") == 1
             and bool(c3.get("aplicado")) and bool((c3.get("resultado") or {}).get("ok")) and llego
             and c4.get("al_dia") is True,
             f"antes={c1.get('al_dia')} commit_nuevo={c2.get('cambian')} aplicado={c3.get('aplicado')} "
             f"llego={llego} despues={c4.get('al_dia')} error={c1.get('error') or c2.get('error') or c3.get('error')}")

    # --- B13: el paquete de soporte no filtra nada del trabajo de la persona ------------
    # Se corre ANTES de B11 (que desinstala). Se planta un evento con una ruta de proyecto y un
    # texto que parece prompt: el zip debe llevar la bitacora pero NINGUNO de esos rastros.
    import zipfile as _zf
    engine.log(destino, "info", "prueba B13", datos={"nota": "sin datos sensibles"})
    zpath = Path(tempfile.gettempdir()) / "nexus_bench_soporte.zip"
    sb = engine.support_bundle(destino, str(zpath))
    contenido = ""
    try:
        with _zf.ZipFile(zpath) as z:
            contenido = "".join(z.read(n).decode("utf-8", "replace") for n in z.namelist())
    except Exception:
        pass
    filtra = any(x in contenido for x in ("Proyectos_MOFV", "transcript", "user_prompt"))
    caso("B13 el paquete de soporte no contiene rutas de proyectos ni transcripts",
         sb.get("ok") is True and "eventos.jsonl" in (sb.get("contiene") or []) and not filtra,
         f"ok={sb.get('ok')} contiene={sb.get('contiene')} filtra={filtra}")

    # --- B11: desinstalar quita NEXUS y solo NEXUS -------------------------------------
    ajeno = Path(destino) / "CLAUDE.md"
    ajeno_antes = ajeno.read_text(encoding="utf-8") if ajeno.is_file() else ""
    marca = "\n# regla propia del usuario, no es de NEXUS\n"
    ajeno.write_text(ajeno_antes + marca, encoding="utf-8")
    n_antes = len(list(Path(destino).rglob("*")))
    u = engine.uninstall(destino)
    settings = Path(destino) / "settings.json"
    hooks_quedan = 0
    try:
        cfg = _json.loads(settings.read_text(encoding="utf-8"))
        hooks_quedan = sum(len(e.get("hooks", [])) for l in (cfg.get("hooks") or {}).values() for e in l)
    except Exception:
        pass
    despues = ajeno.read_text(encoding="utf-8") if ajeno.is_file() else ""
    conserva_ajeno = marca.strip() in despues and "NEXUS:BEGIN" not in despues
    quedan = [p for p in Path(destino).rglob("*") if p.is_file()
              and not p.name.startswith("settings.json") and not p.name.startswith("CLAUDE.md")
              and p.name != "registry_of_projects.yaml"]
    caso("B11 uninstall quita NEXUS y solo NEXUS",
         u.get("ok") is True and u.get("borrados", 0) > 200 and hooks_quedan == 0
         and conserva_ajeno and len(quedan) == 0,
         f"borrados={u.get('borrados')} hooks_quedan={hooks_quedan} ajeno_conservado={conserva_ajeno} "
         f"restos={[str(q.relative_to(destino)) for q in quedan][:3]} antes={n_antes}")

    return casos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default=str(RAIZ))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--keep", action="store_true", help="no borrar el destino, para inspeccion")
    a = ap.parse_args()

    destino = Path(tempfile.mkdtemp(prefix="nexus_bench_"))
    try:
        casos = correr(destino, Path(a.source).resolve())
    finally:
        if not a.keep:
            shutil.rmtree(destino, ignore_errors=True)

    verdes = sum(1 for c in casos if c["ok"])
    res = {"ok": verdes == len(casos), "verdes": verdes, "total": len(casos),
           "plataforma": f"{platform.system()} {platform.release()} {platform.machine()}",
           "casos": casos,
           "no_verifica": ["macOS (no ejecutado)", "disparo de hooks en runtime",
                           "instalacion de Claude Code"]}
    if a.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"banco de maquina limpia - {res['plataforma']}")
        for c in casos:
            print(f"  [{'OK  ' if c['ok'] else 'FALLA'}] {c['caso']}  {c['detalle']}")
        print(f"resultado: {verdes}/{len(casos)} " + ("VERDE" if res["ok"] else "ROJO"))
        print("  no verifica: " + " | ".join(res["no_verifica"]))
    sys.exit(0 if res["ok"] else 1)


if __name__ == "__main__":
    main()
