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

POLITICA DE RETENCION — eventos crudos EFIMEROS + agregados DURABLES:
  invocations.log         crudo, efimero. Rota por tamaño y lo viejo SE DESCARTA. Es un buffer
                          de observacion reciente, no un archivo historico.
  invocations_archive/    rollup DURABLE de agregados (conteos por actor/event/outcome y por
                          dia). Lo produce `rollup()` antes de descartar, y es lo que sostiene
                          el gate de PROMOCION: ">=2 violaciones" puede acumularse en semanas,
                          asi que una rotacion puramente destructiva borraria la base de
                          evidencia del gate justo cuando empieza a servir.
  Se conservan los CONTEOS, no los eventos. Un agregado de 200 bytes por dia responde
  "¿cuantas veces disparo este enforcement en 3 semanas?"; el evento crudo individual, no.
  CORE §5 declara ambos artefactos y esta es la politica real que los explica.

COSTO (condicion C2): un append por evaluacion de hook. NO se lee en contexto por default —
solo el parte de guardia lee un resumen acotado. El costo de contexto por sesion es ~0; el de
disco se acota por rotacion + rollup.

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

MAX_BYTES = 512 * 1024          # al superar: rollup de agregados + descarte del crudo
OUTCOMES = {"fired", "passed", "precondition_absent", "error"}


def _ruta(repo):
    return os.path.join(repo, ".nexus", "invocations.log")


def _rollup(repo, path):
    """Antes de descartar eventos crudos, persiste sus AGREGADOS en invocations_archive/.
    Sin esto la rotacion seria destructiva y borraria la base de evidencia del gate de
    promocion (>=2 violaciones acumulables en semanas)."""
    try:
        arch = os.path.join(repo, ".nexus", "invocations_archive")
        os.makedirs(arch, exist_ok=True)
        agg = {}
        with open(path, encoding="utf-8") as f:
            for linea in f:
                try:
                    ev = json.loads(linea)
                except Exception:
                    continue
                dia = str(ev.get("ts", ""))[:10]
                k = f"{dia}|{ev.get('actor','?')}|{ev.get('event','?')}|{ev.get('outcome','?')}"
                agg[k] = agg.get(k, 0) + 1
        if not agg:
            return
        dest = os.path.join(arch, "rollup.jsonl")
        with open(dest, "a", encoding="utf-8") as f:
            for k, n in sorted(agg.items()):
                dia, actor, event, outcome = k.split("|", 3)
                fila = {"dia": dia, "actor": actor, "event": event,
                        "outcome": outcome, "n": n}
                f.write(json.dumps(fila, ensure_ascii=False) + "\n")
    except Exception:
        pass


def _rotar(repo, path):
    try:
        if os.path.getsize(path) < MAX_BYTES:
            return
        _rollup(repo, path)          # conservar los CONTEOS antes de perder los eventos
        os.unlink(path)              # el crudo es efimero por politica, no por descuido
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
        _rotar(repo, path)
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
    for p in (_ruta(repo),):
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


def sesiones_observadas(repo, desde=None):
    """Cuantas SESIONES distintas cubre el log (crudo + rollup). Unidad = dia calendario con
    actividad: aproximacion honesta y barata, ya que el log no ve el session_id del harness.

    Existe para que W4 pueda distinguir "todavia no ocurrio" de "no corre": sin una ventana
    de observacion, un hook de SessionEnd recien instrumentado parece muerto solo porque la
    sesion no termino. Acusarlo ahi seria H-02 automatizado.

    LEE CRUDO **Y** ROLLUP, y eso no es opcional: si contara solo el crudo, la primera
    rotacion resetearia la cuenta y la ventana de 5 no cerraria JAMAS — aviso perpetuo, el
    falso negativo especular del falso positivo que la ventana vino a arreglar. Verificado
    por experimento (2026-08-19): 3 sesiones antes de rotar -> 4 despues, no 1.

    `desde` ('YYYY-MM-DD', inclusive) acota la ventana a las sesiones POSTERIORES a un ancla.
    Sin el, la ventana es global y un hook cableado hoy hereda la observacion de sesiones que
    no vivio — nace acusado el primer dia (W4-VENTANA-GLOBAL). Default None = comportamiento
    previo intacto, para no mover a los llamadores que quieren la cuenta global."""
    dias = set()
    for ev in leer(repo):
        d = str(ev.get("ts", ""))[:10]
        if d:
            dias.add(d)
    try:
        arch = os.path.join(repo, ".nexus", "invocations_archive", "rollup.jsonl")
        with open(arch, encoding="utf-8") as f:
            for linea in f:
                try:
                    dias.add(json.loads(linea).get("dia", ""))
                except Exception:
                    continue
    except Exception:
        pass
    dias.discard("")
    if desde:
        dias = {d for d in dias if d >= desde}
    return len(dias)


def resumen(repo):
    """Conteo por (actor, event, outcome) sobre TODA la historia disponible: los eventos
    crudos vivos MAS los agregados ya rotados a invocations_archive/.

    Leer solo el crudo daria una ventana corta y haria que el gate de promocion perdiera
    evidencia cada vez que el log rota — justamente lo que la politica de retencion evita.
    Base del meta-check W4 y del parte de guardia."""
    agg = {}
    for ev in leer(repo):
        k = (ev.get("actor", "?"), ev.get("event", "?"), ev.get("outcome", "?"))
        agg[k] = agg.get(k, 0) + 1
    try:
        arch = os.path.join(repo, ".nexus", "invocations_archive", "rollup.jsonl")
        with open(arch, encoding="utf-8") as f:
            for linea in f:
                try:
                    r = json.loads(linea)
                except Exception:
                    continue
                k = (r.get("actor", "?"), r.get("event", "?"), r.get("outcome", "?"))
                agg[k] = agg.get(k, 0) + int(r.get("n", 0))
    except Exception:
        pass
    return agg
