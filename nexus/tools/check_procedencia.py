#!/usr/bin/env python3
"""
NEXUS framework - check de PROCEDENCIA de afirmaciones (pieza 1 del track exploracion)

Spec: nexus/DESIGN_procedencia-de-afirmaciones.md
Hermano de check_lexico.py, check_manifest.py y check_wiring.py.

QUE VERIFICA
------------
En un parte de exploracion (`_parte-*.yaml`), toda afirmacion de CARDINALIDAD,
ENUMERACION, COMPLETITUD o AUSENCIA debe traer el comando que la produjo y su salida.
El gate comprueba que el valor declarado PROVENGA de la salida capturada.

    guardas:
      n: 8
      procedencia:
        comando: "rg -c 'def guard_' src/"
        salida: |
          src/a.py:3
          src/b.py:5
          8 matches

HONESTIDAD DE GARANTIA - QUE **NO** VERIFICA
--------------------------------------------
Verifica PROCEDENCIA, no VERDAD. Concretamente NO comprueba:

  - que el comando sea el correcto para la pregunta (un `rg` sobre el directorio
    equivocado produce ausencia verdadera de un universo irrelevante);
  - que la salida sea real y no fabricada (un agente decidido a mentir puede
    escribirla a mano);
  - que el barrido haya sido exhaustivo.

**Un verde significa "la afirmacion viene de una salida capturada", NO significa
"la afirmacion es correcta".** Eleva el costo de afirmar sin contar de CERO a
DELIBERADO. No lo vuelve imposible.

NO re-ejecuta el comando por diseno: re-ejecutar abre falsos bloqueos por entorno,
red o estado, y un gate que bloquea por su propio entorno deja de creerse.

LA CLASE DE AUSENCIA
--------------------
"No hay otros X" / "0 coincidencias" es la que mas ha mentido, porque afirmar
ausencia no exige mostrar nada. Exige ademas `salida_vacia_declarada: true` y
`exit_code`, que es lo unico que separa "corrio y no encontro" de "no corrio".

USO
---
    python check_procedencia.py <parte.yaml>...   # verifica partes concretos
    python check_procedencia.py --repo <dir>      # todos los _parte-*.yaml del repo
    python check_procedencia.py --json ...        # salida maquinal (para el hook)

SALIDA
------
    exit 0  = todas las afirmaciones tienen procedencia valida (o no hay partes)
    exit 1  = hay afirmaciones sin procedencia, o sin correspondencia
    exit 2  = no se pudo verificar - distinto de "limpio"
"""
import sys, os, re, json, glob

# Claves cuyo valor es un JUICIO, no una medicion. Nunca exigen procedencia.
CLAVES_EXENTAS = {
    "decision", "justificacion", "justificación", "riesgo_percibido", "motivo",
    "hipotesis", "hipótesis", "testimonio", "nota", "notas", "observacion",
    "observación", "conclusion", "conclusión", "principio", "leccion", "lección",
    # Campos INTERNOS del bloque de procedencia: son metadatos de la evidencia, no
    # afirmaciones sobre el mundo. Exigirles procedencia a ellos es pedir la evidencia
    # de la evidencia — regresion infinita, y el sintoma es un gate que se dispara sobre
    # su propio formato.
    "comando", "salida", "exit_code", "salida_vacia_declarada", "capturado_en",
    "_clase",
    # Juicio DERIVADO de una medicion que ya trae su procedencia al lado: exigirsela otra
    # vez es pedir dos veces la misma evidencia. `verificar_parte_bug` cruza su coherencia.
    "familia_candidata", "declarada_en_familias_yaml", "familia_declarada_existe",
    "existe", "reproducida",
}

# Secciones cuyo contenido es JUICIO o PLAN: no describen lo medido sino lo pensado o lo
# que se hara. Declaran su naturaleza con `_clase` en la propia plantilla, asi que el check
# no tiene que adivinarla. Los bloques `procedencia` que aparezcan DENTRO se validan igual.
CLASES_SIN_MEDICION = ("juicio", "plan", "registro")

# Marca de hipotesis: por definicion aun no tiene evidencia (CORE §2.3 HVP).
RE_HIPOTESIS = re.compile(r"\[H\]")

# Afirmacion de ausencia en prosa.
RE_AUSENCIA_PROSA = re.compile(
    r"(?<!\w)(no hay (otros|otras|mas|más)|ninguno|ninguna|sin otros|sin otras|"
    r"0 coincidencias|cero coincidencias)(?!\w)", re.IGNORECASE)

# Exit codes que significan "corrio y no encontro" (rg=1, grep=1, find=0).
EXIT_SIN_HALLAZGOS = {0, 1}


def es_plantilla(path):
    """Una PLANTILLA no es un parte: sus bloques `procedencia` estan vacios por definicion.

    Se detecta por RUTA (`assets/`), no por una marca dentro del archivo, y la diferencia
    importa: copiar la plantilla a `.nexus/` la saca de assets/ automaticamente, asi que no
    hay nada que acordarse de desactivar. Una marca `_plantilla: true` que el usuario olvida
    borrar al llenarla desactivaria el gate justo en el parte real — el agujero peor.

    Descubierto por el propio gate el 2026-08-24: bloqueo la plantilla `_parte-bug.yaml`
    recien escrita con 28 afirmaciones sin procedencia. Estaba en lo cierto sobre el archivo
    y equivocado sobre su naturaleza."""
    p = os.path.abspath(path).replace("\\", "/")
    return "/assets/" in p


def cargar_yaml(path):
    """PyYAML si esta; si no, se declara que no se pudo verificar (exit 2).
    Un parser casero sobre partes reales daria falsos veredictos, y un gate que
    se equivoca es peor que uno ausente."""
    try:
        import yaml
    except ImportError:
        return None, "PyYAML no disponible - no se puede verificar con garantia"
    try:
        with open(path, encoding="utf-8") as fh:
            return yaml.safe_load(fh), None
    except Exception as e:
        return None, "%s no parsea: %s" % (os.path.basename(path), str(e)[:120])


def _tokens(texto):
    return set(re.findall(r"[\w.\-/\\]+", str(texto)))


def clase_de(clave, valor):
    """Devuelve la clase de afirmacion, o None si no exige procedencia."""
    if str(clave).lower() in CLAVES_EXENTAS:
        return None
    if isinstance(valor, bool):
        return "completitud" if valor else None
    if isinstance(valor, int) and not isinstance(valor, bool):
        return "ausencia" if valor == 0 else "cardinalidad"
    if isinstance(valor, list) and valor:
        if all(isinstance(x, (str, int, float)) for x in valor):
            return "enumeracion"
        # Lista de dicts = TABLA (filas con campos de juicio: relacion, riesgo...). Exigir
        # que cada fila entera aparezca en la salida es imposible por construccion: la
        # clasificacion la pone el que diagnostica, no el comando. Se valida su CARDINALIDAD.
        if all(isinstance(x, dict) for x in valor):
            return "tabla"
    if isinstance(valor, str):
        if RE_HIPOTESIS.search(valor):
            return None
        if RE_AUSENCIA_PROSA.search(valor):
            return "ausencia"
    return None


def verificar_bloque(ruta, clave, valor, clase, proc):
    """Devuelve lista de fallas (str). Vacia = pasa."""
    f = []
    if not isinstance(proc, dict):
        return ["%s: afirmacion de %s sin bloque `procedencia`" % (clave, clase)]

    comando = (proc.get("comando") or "").strip()
    tiene_salida = "salida" in proc
    salida = proc.get("salida")
    salida = "" if salida is None else str(salida)

    if not comando:
        f.append("%s: `procedencia.comando` ausente o vacio" % clave)
    if not tiene_salida:
        f.append("%s: `procedencia.salida` ausente" % clave)

    # La marca del bloque MANDA sobre la forma del valor: quien declara salida vacia esta
    # afirmando ausencia, sea cual sea el tipo del campo que la sostiene.
    if proc.get("salida_vacia_declarada") is True:
        clase = "ausencia"
    # `n: 0` CON salida no vacia no es una ausencia sin probar: es una medicion que devolvio
    # cero y trae la salida que lo dice. Exigirle `salida_vacia_declarada` seria pedirle que
    # declare vacia una salida que no lo esta — el gate contradiciendose.
    elif clase == "ausencia" and salida.strip():
        clase = "cardinalidad"

    if clase == "ausencia":
        if proc.get("salida_vacia_declarada") is not True:
            f.append("%s: afirmacion de AUSENCIA sin `salida_vacia_declarada: true` "
                     "- una salida vacia sin marca no se distingue de un campo sin llenar"
                     % clave)
        ec = proc.get("exit_code")
        if ec is None:
            f.append("%s: afirmacion de AUSENCIA sin `exit_code` - es lo unico que "
                     "separa 'corrio y no encontro' de 'no corrio'" % clave)
        elif isinstance(ec, int) and ec not in EXIT_SIN_HALLAZGOS:
            f.append("%s: `exit_code: %s` indica ERROR del comando, pero se declara "
                     "ausencia. Un comando que fallo no prueba que no haya nada" % (clave, ec))
        return f

    if not salida.strip():
        f.append("%s: `salida` vacia con afirmacion no-vacia (%s)" % (clave, clase))
        return f

    toks = _tokens(salida)
    if clase in ("tabla", "texto"):
        # Ya quedaron respaldadas por la salida no vacia. Exigirle correspondencia LITERAL a
        # una descripcion en prosa convertiria al gate en un corrector de redaccion: la
        # operacion que falla se DESCRIBE, no se transcribe de la salida.
        return f
    if clase == "cardinalidad":
        if str(valor) not in toks:
            f.append("%s: el valor declarado (%s) NO aparece en la salida capturada"
                     % (clave, valor))
    elif clase == "enumeracion":
        faltan = [str(x) for x in valor if str(x) not in toks and str(x) not in salida]
        if faltan:
            f.append("%s: %d de %d elementos declarados no aparecen en la salida: %s"
                     % (clave, len(faltan), len(valor), ", ".join(faltan[:4])))
    return f


def _tiene_procedencia(nodo):
    """True si el sub-arbol contiene algun bloque `procedencia` que haya que validar."""
    if isinstance(nodo, dict):
        return "procedencia" in nodo or any(_tiene_procedencia(v) for v in nodo.values())
    if isinstance(nodo, list):
        return any(_tiene_procedencia(x) for x in nodo)
    return False


def recorrer(nodo, ruta, fallas, avisos, contexto=""):
    """Recorre el YAML buscando afirmaciones. Un dict que contiene `procedencia`
    se trata como afirmacion-con-bloque; si no, se inspecciona clave por clave."""
    if isinstance(nodo, dict):
        if "procedencia" in nodo:
            proc = nodo.get("procedencia")
            # el valor afirmado: `n` si existe, si no la primera clave no-procedencia
            if "n" in nodo:
                clave, valor = contexto or "n", nodo["n"]
            else:
                # Las exentas no pueden sostener el bloque: si son las unicas, la afirmacion
                # es haber corrido el comando, y la salida es su prueba.
                otros = [(k, v) for k, v in nodo.items()
                         if k != "procedencia" and str(k).lower() not in CLAVES_EXENTAS]
                if not otros:
                    # Un bloque con comando y salida y sin claim numerico es EVIDENCIA
                    # AUTONOMA: "se re-corrio y esto devolvio". Es una afirmacion valida —
                    # la de haberlo corrido — y su prueba esta ahi mismo.
                    if (proc or {}).get("comando") and str((proc or {}).get("salida") or "").strip():
                        return
                    fallas.append("%s: bloque `procedencia` sin afirmacion que sostener"
                                  % (contexto or "?"))
                    return
                clave, valor = otros[0]
                clave = contexto or clave
            clase = clase_de(clave, valor)
            if clase is None:
                # Un STRING nunca cae en "enumeracion": `for x in valor` sobre un string
                # recorre sus CARACTERES, y el gate termina exigiendo que cada letra aparezca
                # en la salida. El fixture verde no lo mostro por coincidencia — su
                # `operacion` era "transaction.status.code" y todos sus caracteres estaban
                # en la salida. Paso por casualidad, no por correccion.
                if isinstance(valor, str):
                    clase = "texto"
                elif isinstance(valor, bool):
                    clase = "texto"
                elif isinstance(valor, int):
                    clase = "cardinalidad"
                else:
                    clase = "enumeracion"
            fallas.extend(verificar_bloque(ruta, clave, valor, clase, proc))
            # La lista hermana ES otra afirmacion sobre la misma salida: la spec exige el
            # conteo Y los nombres. Validar solo `n` dejaba pasar una enumeracion cuyos
            # elementos no aparecen en la salida, con el numero correcto al lado.
            for k2, v2 in nodo.items():
                if k2 in ("procedencia", "n") or not isinstance(v2, list) or not v2:
                    continue
                if all(isinstance(x, (str, int, float)) for x in v2):
                    fallas.extend(verificar_bloque(
                        ruta, "%s.%s" % (clave, k2), v2, "enumeracion", proc))
            # Un sub-bloque con procedencia PROPIA es otra afirmacion, no parte de esta:
            # cortar aca dejaba sin validar, por ejemplo, el `no_afectados` de una seccion
            # que ya habia validado su tabla — una ausencia entera invisible para el gate.
            for k2, v2 in nodo.items():
                if k2 != "procedencia" and isinstance(v2, (dict, list)) and _tiene_procedencia(v2):
                    recorrer(v2, ruta, fallas, avisos, contexto=str(k2))
            return
        # La seccion declara su naturaleza con `_clase`; el check no la adivina. En una de
        # juicio o de plan, los campos sueltos son lo pensado o lo que se hara, no lo medido:
        # exigirles procedencia convierte el gate en un obstaculo al diagnostico, que es
        # justo lo que lo haria desactivarse. Los bloques `procedencia` de adentro SI se validan.
        sin_medicion = any(c in str(nodo.get("_clase") or "") for c in CLASES_SIN_MEDICION)

        for k, v in nodo.items():
            if sin_medicion and not (isinstance(v, dict) and _tiene_procedencia(v)):
                continue
            if isinstance(v, (dict, list)):
                # una lista de escalares ES una enumeracion afirmada: se evalua ANTES
                # de recursar, o se pierde por caer en la rama de recorrido.
                clase_lista = clase_de(k, v)
                if clase_lista == "enumeracion":
                    fallas.append("%s: afirmacion de enumeracion (%d elementos) sin "
                                  "bloque `procedencia`" % (k, len(v)))
                    continue
                recorrer(v, ruta, fallas, avisos, contexto=str(k))
                continue
            clase = clase_de(k, v)
            if clase:
                fallas.append("%s: afirmacion de %s (`%s: %s`) sin bloque `procedencia`"
                              % (k, clase, k, v))
    elif isinstance(nodo, list):
        for x in nodo:
            if isinstance(x, (dict, list)):
                recorrer(x, ruta, fallas, avisos, contexto=contexto)


# Tabla de proporcionalidad de SPEC-PARTE-BUG §3. La plantilla completa es peso L3;
# imponersela a un typo mata el protocolo por friccion.
SECCIONES_L2 = ["s1_resumen", "s2_ubicacion_causa_raiz", "s5_dependencias",
                "s6_radio_impacto", "s8_puntos_modificacion", "s9_regresion"]
SECCIONES_L3 = SECCIONES_L2 + ["s3_mapa_propagacion", "s4_matriz_impacto",
                               "s7_causa_raiz_vs_sintomas",
                               "s10_verificacion_propagacion", "s11_conclusion"]


def _no_vacio(d, *claves):
    for k in claves:
        if not isinstance(d, dict):
            return False
        d = d.get(k)
    return bool(d) and str(d).strip() != ""


def verificar_parte_bug(datos, fallas, avisos):
    """Estructura del parte-bug, ADEMAS del recorrido generico de procedencia.

    Verifica lo que la clase de afirmacion no puede ver por si sola: que las secciones
    obligatorias del nivel esten, que la condicion se haya REPRODUCIDO antes de teorizar, y
    que el escalamiento L2->L3 lo dispare la poblacion medida y no el juicio del turno."""
    pb = datos.get("parte_bug") if isinstance(datos, dict) else None
    if not isinstance(pb, dict):
        return

    nivel = str(pb.get("nivel") or "").strip().upper()
    if nivel not in ("L2", "L3"):
        fallas.append("parte_bug.nivel: debe ser L2 o L3 (declarado: %r). El nivel fija "
                      "que secciones son obligatorias" % pb.get("nivel"))
        return

    # Las secciones obligatorias dependen del NIVEL *y de la FASE*. La tabla seccion->fase->dueno
    # (SPEC-PARTE-BUG §2b) reparte el parte entre skills: §1-§7 los cierra nexus-fix en MODO 1;
    # §8 es MODO 2 y solo despues de la aprobacion; §9-§10 son de debug y correct. Exigirlas
    # todas por nivel obligaba a escribir el PLAN antes de que el architect apruebe el
    # DIAGNOSTICO — justo el orden que el formato existe para imponer al reves.
    obligatorias = list(SECCIONES_L3 if nivel == "L3" else SECCIONES_L2)
    s11 = pb.get("s11_conclusion") or {}
    aprobado = bool(pb.get("aprobacion_architect"))
    estado11 = str(s11.get("estado_del_analisis") or "").strip().upper()
    # NO_REPRODUCIBLE es TERMINAL, no un cierre: lo que sigue es corregir el REGISTRO, jamas
    # hacer un fix (tabla §2b). Un parte no-reproducible NO tiene plan ni regresion ni familia
    # re-verificada que declarar — exigirselos empujaba a inventar sus secciones para poder
    # decir que el bug no existe. Hallado por el banco del ciclo, caso A4.
    terminal = estado11 == "NO_REPRODUCIBLE"
    cerrando = estado11 == "CONFIRMADO"
    # TRES fases, no dos. La tabla §2b reparte el parte entre skills Y momentos:
    #   DIAGNOSTICO (sin aprobacion)  -> §1-§7. El plan no existe todavia.
    #   PLAN        (aprobado, sin cierre) -> + §8-§9. §10 exige el fix APLICADO, que aun no paso.
    #   CIERRE      (§11 CONFIRMADO)  -> todas.
    # Faltaba la del medio: con la aprobacion puesta se exigian §10 y §11, o sea la verificacion
    # de un fix que todavia no se hizo. Hallado escribiendo §8 del bug real de adv; el banco no
    # lo cubria porque su caso A2 es L2, y ahi §10/§11 no son obligatorias.
    if terminal:
        obligatorias = [s for s in obligatorias if s not in (
            "s8_puntos_modificacion", "s9_regresion", "s10_verificacion_propagacion")]
    elif not aprobado and not cerrando:
        obligatorias = [s for s in obligatorias if s not in (
            "s8_puntos_modificacion", "s9_regresion",
            "s10_verificacion_propagacion", "s11_conclusion")]
    elif aprobado and not cerrando:
        obligatorias = [s for s in obligatorias if s not in (
            "s10_verificacion_propagacion", "s11_conclusion")]
    for sec in obligatorias:
        if not isinstance(pb.get(sec), dict):
            fallas.append("%s: seccion obligatoria en %s%s y ausente o vacia"
                          % (sec, nivel, "" if aprobado or cerrando else " (fase diagnostico)"))

    # §1 — reproducir antes de teorizar. Es doctrina; aca es campo obligatorio.
    s1 = pb.get("s1_resumen") or {}
    cond = s1.get("condicion_que_dispara") or {}
    # "Intente reproducir y NO se reproduce" es un RESULTADO, no un parte a medio hacer — y a
    # menudo el mas valioso: significa que el bug ya no existe y que el ledger que lo declara
    # abierto esta desfasado del codigo. Exigir `reproducida: true` bloqueaba justo ese caso,
    # o sea que empujaba a diagnosticar un bug inexistente. Hallado en el piloto 3/3 sobre un
    # repo ajeno, con un fix marcado `proposed` que ya estaba aplicado a mano en el codigo.
    # Se exige la misma evidencia que para el si: el comando que se corrio y su salida.
    # `replica: pendiente` — admisible mientras el parte CONJETURA, no cuando ACTUA.
    # nexus-fix declara `no_runtime_execution: true`: NO PUEDE reproducir. Exigirle la replica
    # para conjeturar seria pedirle lo que su contrato le prohibe, y peor: empujaria a DECLARAR
    # una replica que nadie corrio — el teatro exacto que este gate ataca. El gate se mueve a
    # donde hay poder de ejecutar: aprobacion L3 y toda accion exigen replica [D].
    # Ver la tabla seccion->fase->dueno en SPEC-PARTE-BUG §2b.
    pendiente = str(cond.get("replica") or "").strip().lower() == "pendiente"
    if pendiente:
        if pb.get("aprobacion_architect"):
            fallas.append("s1: `replica: pendiente` con `aprobacion_architect` ya dada. La "
                          "replica no gatea la CONJETURA, pero si la APROBACION y toda accion: "
                          "sin ella el architect estaria aprobando un plan sobre un bug que "
                          "nadie vio ocurrir")
        if isinstance(pb.get("s8_puntos_modificacion"), dict) and pb["s8_puntos_modificacion"]:
            fallas.append("s1: `replica: pendiente` con §8 escrita. §8 es el PLAN DE ACCION y "
                          "la accion exige replica [D] — venga del intake o de nexus-debug, "
                          "que si ejecuta")
        if str(s11.get("estado_del_analisis") or "").strip().upper() in ("CONFIRMADO",):
            fallas.append("s1: `replica: pendiente` con §11 CONFIRMADO. Un bug no se cierra "
                          "sin haberlo visto ocurrir nunca")
    elif cond.get("no_reproducible") is True:
        if not _no_vacio(cond, "procedencia", "comando"):
            fallas.append("s1_resumen.condicion_que_dispara: `no_reproducible: true` sin el "
                          "comando que se intento. No reproducir y no haber intentado se "
                          "escriben igual; solo el comando los separa")
        if str(s11.get("estado_del_analisis") or "").strip().upper() not in (
                "NO_REPRODUCIBLE", "REQUIERE_INVESTIGACION"):
            fallas.append("s1: no_reproducible pero §11 no lo declara. Estado esperado: "
                          "NO_REPRODUCIBLE (o REQUIERE_INVESTIGACION si quedan ramas)")
    elif cond.get("reproducida") is not True:
        fallas.append("s1_resumen.condicion_que_dispara.reproducida: debe ser true, o declarar "
                      "`no_reproducible: true` con el comando que se intento. Una condicion "
                      "INFERIDA no sostiene un diagnostico — reproducir antes de teorizar (el "
                      "mapa hablado resulto falso cada vez que se midio)")
    elif not _no_vacio(cond, "procedencia", "comando"):
        fallas.append("s1_resumen.condicion_que_dispara: `reproducida: true` sin comando de "
                      "replica. Declarar la reproduccion no es reproducirla")

    # §6 — la pregunta de familia es lo que separa arreglar la instancia de arreglar la clase.
    s6 = pb.get("s6_radio_impacto") or {}
    fam = s6.get("pregunta_de_familia") or {}
    pobl = fam.get("poblacion") or {}
    corrio_resolver = (_no_vacio(pobl, "procedencia", "comando")
                       or _no_vacio(fam, "procedencia_consulta", "comando"))
    if not corrio_resolver:
        fallas.append("s6_radio_impacto.pregunta_de_familia: sin resolver corrido. Es el "
                      "unico campo que distingue 'arregle la instancia' de 'arregle la "
                      "clase', y sin comando la respuesta es testimonio")

    # Escalamiento por DATO, no por juicio del turno.
    n = pobl.get("n")
    if isinstance(n, int) and n > 1 and nivel != "L3":
        fallas.append("s6_radio_impacto: poblacion %d > 1 con nivel %s. Familia con mas de un "
                      "miembro RE-DECLARA L3 y se completa la plantilla; nunca se degrada a "
                      "mitad de tarea" % (n, nivel))
    if isinstance(n, int) and n > 1 and not fam.get("familia_candidata"):
        avisos.append("s6_radio_impacto: poblacion %d pero `familia_candidata: false`. Una "
                      "poblacion >1 sin declarar candidata deja el hallazgo sin destino" % n)

    # L3: la aprobacion va sobre §1-§7 y ANTES de §8.
    if nivel == "L3" and not pb.get("aprobacion_architect") and pb.get("s8_puntos_modificacion"):
        fallas.append("aprobacion_architect: null con §8 ya escrita. En L3 el diagnostico "
                      "(§1-§7) se aprueba ANTES del plan")

    # Cierre: un bug se cierra cuando la FAMILIA esta verificada, no la instancia.
    if str(s11.get("estado_del_analisis") or "").strip().upper() == "CONFIRMADO":
        s10 = pb.get("s10_verificacion_propagacion") or {}
        if not _no_vacio(s10, "resolver_familia_recorrido", "procedencia", "comando"):
            fallas.append("s11: CONFIRMADO sin re-correr el resolver de familia en §10. Un "
                          "bug se cierra cuando la FAMILIA esta verificada, no cuando la "
                          "instancia pasa su test")
        # La regla es "el descubrimiento se DEPOSITA en un artefacto versionado", no "se
        # escribe en familias.yaml": ese archivo es el destino en un proyecto con .nexus/
        # poblado, y no existe en todos (el framework mismo deposita en audit_ledger.yaml).
        # Exigir el archivo en vez del acto convertia una regla correcta en un falso positivo
        # para cualquier repo sin familias.yaml.
        dep = s10.get("familia_depositada") or {}
        if isinstance(n, int) and n > 1 and not (
                dep.get("declarada_en_familias_yaml") or _no_vacio(dep, "depositada_en")):
            fallas.append("s11: CONFIRMADO con familia de %d miembros sin depositar. Declarar "
                          "`declarada_en_familias_yaml: true` o `depositada_en: <artefacto>`. "
                          "El descubrimiento que no se deposita muere con la sesion — y el "
                          "proximo turno vuelve a barrer lo mismo" % n)


def partes_de(repo):
    return sorted(glob.glob(os.path.join(repo, ".nexus", "_parte-*.yaml")))


def main(argv):
    salida_json = "--json" in argv
    argv = [a for a in argv if a != "--json"]
    repo = None
    if "--repo" in argv:
        i = argv.index("--repo")
        repo = os.path.abspath(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]

    rutas = argv if argv else partes_de(repo or os.getcwd())
    if not rutas:
        if salida_json:
            print(json.dumps({"estado": "sin_partes", "fallas": []}))
        else:
            print("[check_procedencia] no hay _parte-*.yaml - nada que verificar")
        return 0

    todas, avisos, plantillas = [], [], []
    for r in rutas:
        if es_plantilla(r):
            plantillas.append(os.path.basename(r))
            continue
        datos, err = cargar_yaml(r)
        if err:
            if salida_json:
                print(json.dumps({"estado": "error", "detalle": err}))
            else:
                sys.stderr.write("[check_procedencia] ERROR: %s\n" % err)
            return 2
        f = []
        recorrer(datos, r, f, avisos)
        verificar_parte_bug(datos, f, avisos)
        for x in f:
            todas.append("%s: %s" % (os.path.basename(r), x))

    if salida_json:
        print(json.dumps({"estado": "fallas" if todas else "limpio",
                          "total": len(todas), "fallas": todas,
                          "avisos": avisos}, ensure_ascii=False))
        return 1 if todas else 0

    for x in todas:
        print(x)
    if todas:
        print()
        print("  %d afirmacion(es) sin procedencia verificable." % len(todas))
        print("  Una afirmacion de cuantos/todos/ninguno exige el comando que la produjo")
        print("  y su salida. Spec: nexus/DESIGN_procedencia-de-afirmaciones.md")
        print("resultado: ROJO")
        return 1

    if plantillas:
        print("  [plantilla] %d molde(s) omitido(s) por vivir en assets/: %s"
              % (len(plantillas), ", ".join(plantillas)))
    print("[check_procedencia] %d parte(s) - toda afirmacion trae procedencia"
          % (len(rutas) - len(plantillas)))
    print("  NO verifica que el comando sea el correcto ni que la salida sea real:")
    print("  mide procedencia, no honestidad (ver docstring).")
    print("resultado: VERDE (con alcance declarado)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
