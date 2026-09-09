# -*- coding: utf-8 -*-
"""Valida un artefacto de `.nexus/` ANTES de que reemplace al bueno.

POR QUE EXISTE. `nexus-inventory` 4.2 dice "escribir .tmp -> validar -> rename", y las cinco
skills del pipeline repiten esa forma. Pero "validar" no tenia herramienta: lo hacia el modelo
leyendo. El 2026-09-05, midiendo crewAI-examples, el `inventory.yaml` salio con la clave
`exclusions_applied:` separada de su lista por TODO el bloque `totals:` en medio -- YAML
invalido, el proyecto entero quedo ilegible para el indice, y ninguna de las verificaciones que
la skill declara haber hecho lo noto (EVAL_cobertura-universal.md C6). Es la misma familia que
`validar-html-en-navegador-real`: lo que no se ejecuta, no se verifico.

QUE VERIFICA (y nada mas: no juzga el contenido, solo que el archivo sea legible y se declare)
  1. Parsea como YAML.
  2. La raiz es un mapa.
  3. Trae `schema_version` y `artifact_type`.
  4. Si se pasa `--tipo X`, el `artifact_type` es X.
  5. Ninguna clave se repite, a ninguna profundidad: PyYAML se queda con la ultima en
     silencio, pero `serde_yaml` (el lector real del indice) rechaza el archivo entero.
  6. La cabecera esta re-sellada: si el archivo se escribio DESPUES de la fecha que declara
     en `last_updated`, va un aviso. No es un fallo -- el artefacto se lee igual -- pero el
     conocimiento aparenta ser mas viejo de lo que es, y quien lo lee decide con esa fecha.
     Medido el 2026-09-08 en asistente-voz: `coverage_ledger.yaml` reescrito ese dia a las
     09:58 declaraba `last_updated: 2026-08-20`, `flows.yaml` reescrito a las 09:59 declaraba
     el 18 de agosto, y `audit.yaml` reescrito a las 10:18 declaraba el 21. El dashboard leia
     la auditoria como vencida hacia 18 dias. Con `--exigir-frescura` el aviso es un fallo.

QUE NO VERIFICA, dicho para que nadie lo suponga: que el contenido sea correcto, que los
`archivo:linea` existan, ni que el conocimiento este completo. Un artefacto puede pasar esto y
estar vacio de valor. Esto solo garantiza que se puede LEER.

uso:  python validar_artefacto.py <ruta.yaml> [--tipo inventory] [--exigir-frescura]
salida: JSON en stdout; codigo 0 si es valido, 1 si no.
"""
import argparse
import datetime
import io
import json
import os
import sys

try:
    import yaml
except ImportError:
    print(json.dumps({"ok": False, "error": "falta PyYAML"}, ensure_ascii=False))
    sys.exit(1)


class CargadorEstricto(yaml.SafeLoader):
    """SafeLoader que RECHAZA claves repetidas, a cualquier profundidad.

    PyYAML acepta el duplicado y se queda con el ultimo; `serde_yaml`, que es el lector real
    del indice, lo rechaza. Validar con el criterio mas laxo que el consumidor es no validar:
    `agents-template/_state.yaml` pasaba aca y el indexador lo rechazaba con
    "pipeline.extract: duplicate entry with key objective_check", dejando el proyecto ilegible.
    """


def _mapa_sin_duplicados(loader, nodo, deep=False):
    salida = {}
    for k_nodo, v_nodo in nodo.value:
        k = loader.construct_object(k_nodo, deep=deep)
        if k in salida:
            raise yaml.constructor.ConstructorError(
                "mapa", nodo.start_mark, "clave repetida: %r" % (k,), k_nodo.start_mark)
        salida[k] = loader.construct_object(v_nodo, deep=deep)
    return salida


CargadorEstricto.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapa_sin_duplicados)


def perfiles_sin_traza(datos):
    """Los perfiles de `stack_profiles_applied` que no traen `matched_in` (contrato §4 paso 4).
    Medido el 2026-09-06 (VER-spring_petclinic-003): la skill escribio `- sql` a secas porque la
    forma prescrita era una lista de nombres y el campo no tenia donde caer."""
    perfiles = datos.get("stack_profiles_applied") or []
    malos = []
    for p in perfiles:
        if not isinstance(p, dict):
            malos.append(str(p))
        elif not p.get("profile_id") or not p.get("matched_in"):
            malos.append(str(p.get("profile_id") or p))
    return malos


def cabecera_sin_resellar(ruta, datos):
    """(aviso, dias) si el archivo se escribio despues de la fecha que declara. None si esta al dia.

    No mira git: el mtime es el dato que siempre esta, tambien en un repo sin historia."""
    crudo = datos.get("last_updated")
    if crudo is None:
        return None, None
    if isinstance(crudo, datetime.datetime):
        declarada = crudo
    elif isinstance(crudo, datetime.date):
        declarada = datetime.datetime.combine(crudo, datetime.time())
    else:
        try:
            declarada = datetime.datetime.fromisoformat(str(crudo).replace("Z", "+00:00"))
        except ValueError:
            return "`last_updated: %s` no es una fecha que se pueda leer" % crudo, None
    if declarada.tzinfo is None:
        declarada = declarada.replace(tzinfo=datetime.timezone.utc)
    try:
        escrito = datetime.datetime.fromtimestamp(os.path.getmtime(ruta), datetime.timezone.utc)
    except OSError:
        return None, None
    # Se comparan DIAS de calendario, no segundos: una skill estampa la hora al empezar y
    # termina de escribir despues, y con un margen en segundos el `operational_map.yaml` de
    # asistente-voz salia marcado por 13 minutos (medido el 2026-09-08). Un falso positivo se
    # aprende a ignorar en una semana y entonces no queda ni el aviso.
    if escrito.date() <= declarada.date():
        return None, None
    dias = (escrito - declarada).total_seconds() / 86400.0
    return ("el archivo se escribio el %s y su cabecera declara %s: la skill que lo reescribio "
            "no re-sello `last_updated`, asi que el conocimiento aparenta %.1f dias mas viejo "
            "de lo que es" % (escrito.strftime("%Y-%m-%d %H:%M UTC"),
                              declarada.strftime("%Y-%m-%d"), dias)), dias


def validar(ruta, tipo=None, exigir_perfiles=False, solo_parse=False,
            exigir_frescura=False):
    try:
        texto = io.open(ruta, encoding="utf-8").read()
    except OSError as e:
        return {"ok": False, "ruta": ruta, "error": "no se pudo leer: %s" % e}

    try:
        datos = yaml.load(texto, Loader=CargadorEstricto)
    except yaml.YAMLError as e:
        marca = getattr(e, "problem_mark", None)
        return {"ok": False, "ruta": ruta, "error": "no parsea como YAML",
                "detalle": str(e).replace("\n", " ")[:300],
                "linea": (marca.line + 1) if marca else None,
                "columna": (marca.column + 1) if marca else None}

    if not isinstance(datos, dict):
        return {"ok": False, "ruta": ruta,
                "error": "la raiz es %s, se esperaba un mapa" % type(datos).__name__}

    if solo_parse:
        # Artefactos sin encabezado por forma (fix_log.yaml): lo que los rompe es la clave
        # repetida (3 proyectos, 2026-09-06), y eso el parse estricto ya lo atrapa.
        return {"ok": True, "ruta": ruta, "claves_raiz": len(datos),
                "alcance": "solo parse estricto (sin encabezado ni tipo)"}

    faltan = [c for c in ("schema_version", "artifact_type") if c not in datos]
    if faltan:
        return {"ok": False, "ruta": ruta, "error": "faltan claves obligatorias",
                "claves": faltan}

    if tipo and datos.get("artifact_type") != tipo:
        return {"ok": False, "ruta": ruta, "error": "artifact_type inesperado",
                "esperado": tipo, "encontrado": datos.get("artifact_type")}

    # Solo bajo el flag: los inventarios anteriores a esta regla son listas de nombres y siguen
    # siendo legibles; el barrido no debe volverlos rojos, la skill al escribir uno nuevo si.
    if exigir_perfiles:
        malos = perfiles_sin_traza(datos)
        if malos:
            return {"ok": False, "ruta": ruta, "error": "perfil aplicado sin matched_in",
                    "perfiles": malos,
                    "detalle": "stack_profile.contract.md §4 paso 4: cada perfil es {profile_id, matched_in, basis}"}

    salida = {"ok": True, "ruta": ruta, "artifact_type": datos.get("artifact_type"),
              "schema_version": datos.get("schema_version"),
              "claves_raiz": len(datos),
              "alcance": "solo legibilidad y declaracion; NO valida el contenido ni la evidencia"}
    aviso, dias = cabecera_sin_resellar(ruta, datos)
    if aviso:
        salida["cabecera_sin_resellar"] = aviso
        if dias is not None:
            salida["dias_de_atraso"] = round(dias, 1)
        if exigir_frescura:
            salida["ok"] = False
            salida["error"] = "cabecera sin re-sellar"
    return salida


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ruta")
    ap.add_argument("--tipo", default=None, help="artifact_type esperado (inventory, flows, ...)")
    ap.add_argument("--exigir-perfiles", action="store_true",
                    help="inventory: cada perfil aplicado trae profile_id y matched_in (contrato §4 paso 4)")
    ap.add_argument("--solo-parse", action="store_true",
                    help="solo parse estricto (claves repetidas), sin exigir encabezado: para fix_log.yaml")
    ap.add_argument("--exigir-frescura", action="store_true",
                    help="la cabecera sin re-sellar deja de ser aviso y pasa a ser fallo")
    a = ap.parse_args()
    r = validar(a.ruta, a.tipo, a.exigir_perfiles, a.solo_parse, a.exigir_frescura)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0 if r.get("ok") else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
