#!/usr/bin/env python3
"""evlog.py — escritor de eventos de NEXUS (track PROPIOCEPCION, entrega 1).

Implementa `.nexus/invocations.log`, que CORE §5 ya declaraba desde hace versiones pero que
nadie escribia (H-14). No se inventa un artefacto nuevo: se implementa el declarado.

QUE REGISTRA — hechos crudos y verificables, NUNCA juicios (condicion C1 del architect):
  OK    hook evaluado, con su outcome; aviso emitido y cual; enforcement que denego; gate que
        fallo; hipotesis descartada; diff vacio o no vacio.
  NO    "la skill funciono bien", "el analisis fue exhaustivo", cualquier autoevaluacion.
        Un LLM que registra sus propios exitos reintroduce el punto ciego por la puerta del
        logging — el sesgo entra igual, solo que ahora con timestamp y apariencia de dato.

POR QUE `outcome` Y NO UN BOOLEANO "disparo" — la leccion cara de H-02:
  Se diagnostico un hook como "muerto 10 semanas" leyendo un contador congelado. El hook
  estaba vivo: salia temprano porque su PRECONDICION estaba apagada. Ausencia de disparos NO
  es evidencia de mecanismo muerto. Un meta-check que no distinga "evaluado y no disparo" de
  "nunca evaluado" reconstruye ese mismo diagnostico falso — ahora automatizado, y por eso
  peor: con apariencia de rigor.

  outcome:
    fired                -> el mecanismo actuo (denego, aviso, invalido)
    passed               -> se evaluo y no habia nada que hacer (caso sano)
    precondition_absent  -> se evaluo y salio temprano: su precondicion no estaba dada
    error                -> fallo al evaluar

  "evaluado 40 veces, disparo 0"  -> senal real, investigar el umbral o la regla.
  "nunca evaluado"                -> otra cosa: no esta cableado, o el evento no ocurre.

COSTO (condicion C2): un append por evaluacion de hook. NO se lee en contexto por default —
solo el parte de guardia lee un resumen acotado. El costo de contexto por sesion es ~0; el de
disco se acota por rotacion.

Uso desde un hook:
    import sys, os
    sys.path.insert(0, os.path.join(REPO, "nexus", "tools"))
    from evlog import log
    log(REPO, actor="scope_guard", event="edit_gate", outcome="fired", detail={"rel": rel})

Fail-safe absoluto: si no puede escribir, no rompe el hook que lo llamo. Un instrumento que
tira abajo lo que mide es peor que no tenerlo.
"""
import json
import os
import tempfile
from datetime import datetime, timezone

MAX_BYTES = 512 * 1024          # rota al superar; conserva un .1 y descarta lo anterior
OUTCOMES = {"fired", "passed", "precondition_absent", "error"}


def _ruta(repo):
    return os.path.join(repo, ".nexus", "invocations.log")


def _rotar(path):
    try:
        if os.path.getsize(path) < MAX_BYTES:
            return
        prev = path + ".1"
        if os.path.exists(prev):
            os.unlink(prev)
        os.replace(path, prev)
    except Exception:
        pass


def log(repo, actor, event, outcome, detail=None):
    """Append de un evento. Devuelve True si escribio, False si no pudo (nunca lanza).

    actor   : quien lo produjo — nombre de hook, skill o tool
    event   : que se evaluo — 'edit_gate', 'map_freshness', 'hypothesis_discarded', ...
    outcome : uno de OUTCOMES. Ver el docstring: NO es un booleano a proposito.
    detail  : dict pequeno de hechos verificables. Sin prosa evaluativa.
    """
    try:
        if outcome not in OUTCOMES:
            outcome = "error"
        d = os.path.join(repo, ".nexus")
        if not os.path.isdir(d):
            return False
        path = _ruta(repo)
        _rotar(path)
        ev = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "actor": actor,
            "event": event,
            "outcome": outcome,
        }
        if detail:
            ev["detail"] = detail
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(ev, ensure_ascii=False) + "\n")
        return True
    except Exception:
        return False   # fail-safe: el instrumento jamas rompe lo instrumentado


def leer(repo, limite=None):
    """Lee eventos (para los checks y el parte de guardia). Lista de dicts, tolerante a
    lineas corruptas — una linea rota no invalida el resto del log."""
    out = []
    for p in (_ruta(repo) + ".1", _ruta(repo)):
        try:
            with open(p, encoding="utf-8") as f:
                for linea in f:
                    linea = linea.strip()
                    if not linea:
                        continue
                    try:
                        out.append(json.loads(linea))
                    except Exception:
                        continue
        except Exception:
            continue
    return out[-limite:] if limite else out


def resumen(repo):
    """Conteo por (actor, event, outcome). Base del meta-check W4 y del parte de guardia."""
    agg = {}
    for ev in leer(repo):
        k = (ev.get("actor", "?"), ev.get("event", "?"), ev.get("outcome", "?"))
        agg[k] = agg.get(k, 0) + 1
    return agg
