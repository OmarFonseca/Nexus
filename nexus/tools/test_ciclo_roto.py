#!/usr/bin/env python3
"""
NEXUS framework - banco del CICLO de la puerta «roto», ejecutable.

Implementa `nexus/EVAL_banco-ciclo-roto.md`, que se cerro ANTES que este archivo.

QUE PRUEBA QUE LOS FIXTURES NO
------------------------------
Los fixtures prueban cada pieza por separado y estaban TODOS VERDES cuando aparecieron los
cuatro falsos positivos del piloto. Esos salieron de usar las piezas JUNTAS: el check con el
molde, el molde con el feeder, el feeder con el guard. Este banco prueba el CONJUNTO.

TRES CLASES, NUNCA PROMEDIADAS (L1 de F-G0)
-------------------------------------------
    (A) camino feliz    -> CONTROL POSITIVO. Si falla, nada mas se lee.
    (B) gates que frenan
    (C) falsos positivos -> regresion permanente de lo que ya costo

USO
---
    python test_ciclo_roto.py            # reporte por clase
    python test_ciclo_roto.py --quiet    # solo el veredicto (para hooks)

SALIDA
------
    exit 0 = las tres clases pasan · 1 = alguna falla · 2 = no se pudo correr
"""
import sys, os, json, subprocess, tempfile, shutil

TOOLS = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(TOOLS)                       # nexus/
REPO = os.path.dirname(RAIZ)                        # ~/.claude
CHECK = os.path.join(TOOLS, "check_procedencia.py")
FEED = os.path.join(TOOLS, "feed_scope.py")
GUARD = os.path.join(REPO, "skills", "nexus-anclaje", "hooks", "scope_guard.py")

# ── plantillas minimas de parte, por estado ─────────────────────────────────────────────
_S2_S7 = """
  s2_ubicacion_causa_raiz:
    _clase: juicio_sobre_enumeracion
    arbol: "src/a.py <- CAUSA RAIZ"
    nodos:
      elementos: [src/a.py]
      procedencia: {comando: "grep -rln pat src/", salida: "src/a.py"}
  s5_dependencias:
    _clase: enumeracion
    callers:
      n: 1
      elementos: ["src/b.py:10"]
      procedencia: {comando: "grep -rn 'f(' src/", salida: "src/b.py:10\\n-> 1 caller"}
  s6_radio_impacto:
    _clase: enumeracion_y_ausencia
    pregunta_de_familia:
      familia_declarada_existe: false
      procedencia_consulta: {comando: "grep F familias.yaml", salida: "", salida_vacia_declarada: true, exit_code: 1}
      poblacion:
        n: %(pob)d
        elementos: %(pobel)s
        procedencia: {comando: "grep -rn pat src/", salida: "%(pobsal)s"}
      familia_candidata: %(cand)s
"""

_S8 = """
  s8_puntos_modificacion:
    _clase: enumeracion
    puntos:
      - archivo: src/a.py
        cambio: arreglar
  s9_regresion:
    _clase: plan
    caso_original: "test_repro()"
"""

_S10_OK = """
  s10_verificacion_propagacion:
    resolver_familia_recorrido:
      n_sitios_restantes: 0
      procedencia: {comando: "grep -rn pat src/", salida: "0 sitios restantes"}
    familia_depositada:
      _clase: registro
      declarada_en_familias_yaml: %(dep)s
      %(alt)s
      familia_id: FAM-X
      poblacion: %(pob)d
"""


def parte(nivel="L2", replica="pendiente", aprobado=False, s8=False, s10=False,
          estado=None, pob=1, deposito="familias"):
    """Construye un parte-bug en el estado pedido. Un solo constructor para que las
    variaciones del banco se lean como lo que son: transiciones del mismo artefacto."""
    if replica == "pendiente":
        cond = "      replica: pendiente\n      procedencia: {comando: '(intake/debug)', salida: 'pendiente'}"
    elif replica == "si":
        cond = "      reproducida: true\n      procedencia: {comando: 'pytest -q', salida: 'FAILED test_x\\nreproducida'}"
    else:  # no reproducible
        cond = ("      no_reproducible: true\n      procedencia: {comando: 'grep -rn pat src/', "
                "salida: '', salida_vacia_declarada: true, exit_code: 1}")

    pobel = "[src/a.py:1]" if pob == 1 else "[" + ", ".join(
        "src/a.py:%d" % i for i in range(1, pob + 1)) + "]"
    pobsal = "\\n".join("src/a.py:%d" % i for i in range(1, pob + 1)) + "\\n-> %d sitios" % pob

    t = "parte_bug:\n  bug_id: BANCO\n  nivel: %s\n  puerta: roto\n" % nivel
    t += "  s1_resumen:\n    _clase: juicio_con_un_campo_medido\n    problema: 'x'\n"
    t += "    condicion_que_dispara:\n" + cond + "\n"
    t += _S2_S7 % {"pob": pob, "pobel": pobel, "pobsal": pobsal,
                   "cand": "true" if pob > 1 else "false"}
    if nivel == "L3":
        # §3 y §4 solo son obligatorias en L3 (tabla de proporcionalidad, SPEC §3). Omitirlas
        # hacia fallar casos de clase (C) por construccion del banco, no por el ciclo.
        t += ("  s3_mapa_propagacion:\n    _clase: juicio\n    cadena: 'a -> b'\n"
              "    punto_de_quiebre:\n      operacion: 'f()'\n"
              "      procedencia: {comando: 'pytest -q', salida: 'FAILED en f()'}\n"
              "  s4_matriz_impacto:\n    _clase: enumeracion_mas_juicio\n"
              "    filas: [{modulo: a.py, relacion: causa raiz, riesgo: alto}]\n"
              "    procedencia: {comando: 'grep -rln pat src/', salida: 'src/a.py'}\n")
    t += "  s7_causa_raiz_vs_sintomas:\n    _clase: juicio\n    filas: [{hallazgo: x, clasificacion: causa raiz}]\n"
    if aprobado:
        t += "  aprobacion_architect: 'aprobado en el banco'\n"
    if s8:
        t += _S8
    if s10:
        alt = ('depositada_en: nexus/audit_ledger.yaml' if deposito == "alt" else "")
        t += _S10_OK % {"dep": "true" if deposito == "familias" else "false",
                        "alt": alt, "pob": pob}
    if estado:
        t += "  s11_conclusion:\n    _clase: juicio\n    estado_del_analisis: %s\n    ramas_abiertas: []\n" % estado
    return t


def escribir(d, nombre, texto):
    p = os.path.join(d, nombre)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(texto)
    return p


def rc_check(path):
    r = subprocess.run([sys.executable, CHECK, path], capture_output=True, timeout=60)
    return r.returncode


def rc_feed(path, repo):
    r = subprocess.run([sys.executable, FEED, path, "--dry-run"],
                       capture_output=True, timeout=60, cwd=repo)
    return r.returncode


def guard_decide(repo, contrato, archivo, tool="Edit", cmd=None):
    """True = DENY."""
    with open(os.path.join(repo, ".nexus", "_task_contract.json"), "w",
              encoding="utf-8") as f:
        json.dump(contrato, f)
    ti = {"command": cmd} if tool == "Bash" else {"file_path": archivo}
    payload = json.dumps({"tool_name": tool, "tool_input": ti, "cwd": repo})
    r = subprocess.run([sys.executable, GUARD], input=payload.encode(),
                       capture_output=True, timeout=60)
    return b'"deny"' in r.stdout


# ── el banco ────────────────────────────────────────────────────────────────────────────
def correr(tmp):
    A, B, C = [], [], []
    d = os.path.join(tmp, ".nexus")
    os.makedirs(d, exist_ok=True)

    # (A) CAMINO FELIZ — control positivo
    A.append(("A1 diagnostico sin aprobacion",
              rc_check(escribir(d, "_parte-bug-a1.yaml", parte())) == 0))
    A.append(("A2 aprobado con §8 y replica",
              rc_check(escribir(d, "_parte-bug-a2.yaml",
                                parte(replica="si", aprobado=True, s8=True))) == 0))
    A.append(("A3 CONFIRMADO con §10",
              rc_check(escribir(d, "_parte-bug-a3.yaml",
                                parte(replica="si", aprobado=True, s8=True, s10=True,
                                      estado="CONFIRMADO"))) == 0))
    A.append(("A4 NO_REPRODUCIBLE",
              rc_check(escribir(d, "_parte-bug-a4.yaml",
                                parte(replica="no", estado="NO_REPRODUCIBLE"))) == 0))
    contrato_ok = {"active": True, "puerta": "roto", "task": "banco",
                   "scope_in": ["src/a.py", ".nexus/*"], "scope_out": []}
    A.append(("A5 edicion DENTRO de §8",
              not guard_decide(tmp, contrato_ok, os.path.join(tmp, "src", "a.py"))))
    # A6 — la fase del MEDIO. A2 la cubria en L2, donde §10/§11 no son obligatorias, asi que
    # el hueco solo aparece en L3: aprobado y sin cierre se exigia la verificacion de un fix
    # que todavia no se hizo. Hallado escribiendo §8 del bug real de adv, no por el banco.
    A.append(("A6 L3 aprobado sin cierre (fase plan)",
              rc_check(escribir(d, "_parte-bug-a6.yaml",
                                parte(nivel="L3", replica="si", aprobado=True, s8=True))) == 0))

    # (B) GATES QUE FRENAN
    B.append(("B1 §8 con replica pendiente",
              rc_check(escribir(d, "_parte-bug-b1.yaml", parte(s8=True))) == 1))
    B.append(("B2 aprobacion con replica pendiente",
              rc_check(escribir(d, "_parte-bug-b2.yaml", parte(aprobado=True))) == 1))
    B.append(("B3 CONFIRMADO sin §10",
              rc_check(escribir(d, "_parte-bug-b3.yaml",
                                parte(replica="si", aprobado=True, s8=True,
                                      estado="CONFIRMADO"))) == 1))
    B.append(("B4 poblacion>1 con nivel L2",
              rc_check(escribir(d, "_parte-bug-b4.yaml", parte(pob=3))) == 1))
    p_inval = escribir(d, "_parte-bug-b5.yaml", parte(s8=True))       # invalido (B1)
    B.append(("B5 feed_scope con parte invalido", rc_feed(p_inval, tmp) == 1))
    p_sinap = escribir(d, "_parte-bug-b6.yaml", parte(replica="si", s8=True))
    B.append(("B6 feed_scope sin aprobacion", rc_feed(p_sinap, tmp) == 1))
    B.append(("B7 edicion FUERA de §8",
              guard_decide(tmp, contrato_ok, os.path.join(tmp, "otro.py"))))
    contrato_mal = dict(contrato_ok, puerta="rotoo")
    B.append(("B8 puerta fuera del enum",
              guard_decide(tmp, contrato_mal, os.path.join(tmp, "src", "a.py"))))
    B.append(("B9 CONFIRMADO con familia>1 sin depositar",
              rc_check(escribir(d, "_parte-bug-b9.yaml",
                                parte(nivel="L3", replica="si", aprobado=True, s8=True,
                                      s10=True, estado="CONFIRMADO", pob=3,
                                      deposito="ninguno"))) == 1))

    # (C) FALSOS POSITIVOS — regresion permanente
    c1 = parte(replica="si", aprobado=True, s8=True).replace(
        "    problema: 'x'",
        "    problema: 'puerta != PUERTA_VIGILADA con != y $ raros'")
    C.append(("C1 string no se itera por caracteres",
              rc_check(escribir(d, "_parte-bug-c1.yaml", c1)) == 0))
    c2 = parte(replica="si", aprobado=True, s8=True).replace(
        "      n: 1\n      elementos: [\"src/b.py:10\"]\n      procedencia: {comando: \"grep -rn 'f(' src/\", salida: \"src/b.py:10\\n-> 1 caller\"}",
        "      n: 0\n      procedencia: {comando: \"grep -rn 'f(' src/\", salida: \"0 sitios restantes\"}")
    C.append(("C2 n:0 con salida no vacia", rc_check(escribir(d, "_parte-bug-c2.yaml", c2)) == 0))
    assets = os.path.join(tmp, "assets")
    os.makedirs(assets, exist_ok=True)
    C.append(("C3 molde en assets/ se omite",
              rc_check(escribir(assets, "_parte-bug.yaml", parte(s8=True))) == 0))
    C.append(("C4 deposito en artefacto alternativo",
              rc_check(escribir(d, "_parte-bug-c4.yaml",
                                parte(nivel="L3", replica="si", aprobado=True, s8=True,
                                      s10=True, estado="CONFIRMADO", pob=3,
                                      deposito="alt"))) == 0))
    C.append(("C5 fase diagnostico sin §8-§11", rc_check(
        escribir(d, "_parte-bug-c5.yaml", parte(nivel="L3"))) == 0))
    c6 = parte(replica="si", aprobado=True, s8=True).replace(
        "  s9_regresion:",
        "  s9b_evidencia_autonoma:\n    procedencia: {comando: 'pytest -q', salida: '1 passed'}\n  s9_regresion:")
    C.append(("C6 bloque procedencia sin claim", rc_check(escribir(d, "_parte-bug-c6.yaml", c6)) == 0))

    return A, B, C


def main(argv):
    quiet = "--quiet" in argv
    for req in (CHECK, FEED, GUARD):
        if not os.path.isfile(req):
            sys.stderr.write("[banco-ciclo] falta %s — no se puede correr\n" % req)
            return 2

    tmp = tempfile.mkdtemp(prefix="nexus_banco_")
    try:
        A, B, C = correr(tmp)
    except Exception as e:
        sys.stderr.write("[banco-ciclo] ERROR: %s\n" % str(e)[:300])
        return 2
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    clases = [("(A) camino feliz — CONTROL POSITIVO", A),
              ("(B) gates que frenan", B),
              ("(C) falsos positivos — regresion", C)]
    fallo_a = any(not ok for _, ok in A)
    total_mal = 0

    if not quiet:
        print("banco del ciclo «roto» — veredicto POR CLASE (nunca promediado, L1 de F-G0)")
    for titulo, casos in clases:
        mal = [n for n, ok in casos if not ok]
        total_mal += len(mal)
        if not quiet:
            print("\n%s: %d/%d" % (titulo, len(casos) - len(mal), len(casos)))
            for n, ok in casos:
                print("   %s %s" % ("ok  " if ok else "FALLA", n))
        if fallo_a and titulo.startswith("(A)") and not quiet:
            print("   >> (A) es bloqueante: el ciclo esta roto en su camino feliz.")
            print("      (B) y (C) NO se leen hasta arreglarlo (criterio fijado en el banco).")

    if not quiet:
        print()
    if total_mal:
        print("banco del ciclo: ROJO — %d caso(s) en fallo" % total_mal)
        return 1
    print("banco del ciclo: VERDE — (A) %d/%d · (B) %d/%d · (C) %d/%d"
          % (len(A), len(A), len(B), len(B), len(C), len(C)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
