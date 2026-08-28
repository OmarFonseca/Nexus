# SPEC — regla de anclaje de citas de conocimiento

**Estado:** BORRADOR para aprobación del architect. Nada implementado.
**Autorizado:** 2026-08-26 — «primero la regla en el generador, después regenerar».
**Origen:** `nexus/EVAL_prueba-A-reporte.md` §4 · ledger `ANCLAR-A-SIMBOLOS-NO-A-LINEAS-INTERIORES`.
**Orden de ejecución, ya decidido:** esta spec se aprueba **antes** de tocar `nexus-extract`, y
el re-extract de `adv` corre **después**. Al revés se paga dos veces.

---

## 1. El problema, medido

`[D]` De 536 citas `file:line` en el conocimiento de `adv`, **el 58% está roto**, y el patrón
dominante **no es borrado sino desplazamiento**. El auditor independiente, tras verificar 48
citas una por una por comando:

> *«Corrimientos de +100 a +800 líneas — el símbolo o la condición siguen existiendo, pero el
> ancla ya no apunta ahí. `Pipeline.py` (3623 líneas) y `main.py` (1660) concentran casi todas
> las roturas.»*

Un número de línea en un archivo que crece es una referencia con fecha de caducidad. **No es
descuido de nadie: es la consecuencia previsible del formato.**

## 2. La evidencia a favor de la regla — y su límite, declarado antes de la regla

**A favor, fuerte:** el contraste entre artefactos. `familias.yaml` —que cita definiciones de
símbolo— dio **100% vigente** sobre 19 citas; `flows.yaml` —que cita líneas interiores de
`Pipeline.py`— dio **23%** sobre 303.

**A favor, cualitativo:** la observación del auditor sobre qué sobrevive: definiciones de
símbolo (`_RELIABLE_PATTERNS:38`, `_backend_pending:471`) y literales distintivos
(`"input_grounding_shadow"`, `limit=10000`).

**El límite, y no se omite:** intenté confirmar la regla mecánicamente con **dos clasificadores
distintos** sobre las dos muestras auditadas, y **ninguno la reprodujo con claridad**:

| Corte | Muestra post-corrección | Muestra línea base |
|---|---|---|
| la cita nombra un literal | 50% vigente | 50% vigente |
| la cita nombra un identificador | 30% | 41% |
| la cita solo describe | 0% (n=3) | 67% (n=6) |

La dirección «literal mejor que identificador» se repite en ambas, pero las celdas son chicas y
el corte «solo describe» se contradice. **Un primer clasificador fue directamente circular**
—medía qué hay *hoy* en la línea de destino, no qué *afirma* la cita— y hubo que descartarlo.

**Y el contraste `familias` vs `flows` tiene su propio confound:** `familias.yaml` es más
reciente, mucho más chico y más cuidado. Su 100% puede deberse a la forma del ancla, a la edad
o a las tres cosas.

> **Consecuencia para esta spec:** la regla se propone sobre evidencia cualitativa fuerte y
> evidencia cuantitativa **débil**. Por eso el paso E4 (§6) es **validarla antes de
> generalizarla**, y no un trámite de cierre.

## 3. Qué cuenta como ancla válida

En orden de preferencia. El generador usa el primero que aplique:

| # | Forma | Ejemplo | Por qué sobrevive |
|---|---|---|---|
| **A1** | **definición de símbolo** | `src/Utils/config.py#get_config_value` | el símbolo se mueve con su definición; el nombre no cambia con un `insert` arriba |
| **A2** | **símbolo calificado** | `src/Utils/last_executed_tracker.py#LastExecutedTracker.apply` | resuelve homónimos: `apply` desnudo da 11 archivos, calificado da 2 |
| **A3** | **literal distintivo** | `src/Telemetry/grounding_telemetry.py#"input_grounding_shadow"` | un literal es su propia ancla: existe o no existe |
| **A4** | **símbolo + desplazamiento relativo** | `Pipeline.py#_should_bypass_dispatcher_hotpath+12` | para un sitio interior: el offset se mide **desde la definición**, no desde el inicio del archivo |

Toda ancla lleva **ruta resoluble a archivo único desde la raíz del repo** — la regla de
procedencia ya vigente (`nexus/tools/check_procedencia_citas.py`).

## 4. Qué queda prohibido

| Prohibido | Por qué |
|---|---|
| **`archivo.py:NNN` apuntando dentro de una función** | es el caso medido con 58% de rotura. Muere con el primer `insert` que ocurra arriba |
| **ruta no resoluble** (`Agent.py:229`, 9 candidatos) | ya prohibido por procedencia; se re-enuncia porque es la misma familia |
| **rango absoluto largo** (`Pipeline.py:2183-2303`) | el ancho no salva: el rango entero se desplaza junto |

**No prohibido:** `archivo.py:NNN` a **nivel de módulo** (una constante, un decorador de ruta,
un import). Ahí el desplazamiento es raro y el formato sigue siendo el más legible. La
prohibición es **posicional**, no del formato.

## 5. Cómo se cita lo que solo puede señalarse por línea interior

La pregunta difícil, porque **existe** ese caso: «la condición de la línea 2605 dentro de una
función de 400 líneas».

**Respuesta: A4, offset relativo a la definición.** `archivo.py#funcion+N` — el desplazamiento
se mide desde el `def`, que es el punto estable. Un `insert` **arriba de la función** no la
rompe; solo la rompe un cambio **dentro** de la función, que es exactamente cuando la cita
*debe* romperse porque su contenido cambió.

**Y una segunda salida, que es la honesta cuando A4 tampoco alcanza:** si el sitio no se puede
anclar de forma estable, **la cita se degrada a prosa sin ancla, nombrando el símbolo
contenedor**. «En `_should_bypass_dispatcher_hotpath`, la guarda que compara el turno previo»
es **menos preciso y más duradero** que un número que va a mentir en tres meses.

> Una cita que no puede sostenerse **no se deja disfrazada de `[D]`**. Preferir menos precisión
> a precisión falsa es la misma regla que gobernó la corrección quirúrgica de la PRUEBA-A.

## 6. Pasos

- [ ] **E1 — Aprobación de esta spec** por el architect. Bloquea todo lo demás.
- [ ] **E2 — Extender `check_procedencia_citas.py`** para verificar la regla **en escritura**:
      resolver `#simbolo` a su ubicación real, y **rechazar** `:NNN` interior a función. El
      check ya tiene el resolvedor de rutas y el índice AST; es extensión, no reescritura.
      Criterio duro heredado: **cero falsos positivos** sobre las citas legítimas actuales.
- [ ] **E3 — Regla en el generador** (`nexus-extract`): emitir A1-A4 en orden de preferencia,
      nunca `:NNN` interior. Consultar `nexus/framework_coupling.md` antes de tocar la skill.
- [ ] **E4 — VALIDAR la regla antes de generalizarla.** Es el paso que el §2 exige y **no es
      trámite**: tomar las citas que ya están en forma A1/A3 y medir su supervivencia contra un
      commit futuro, o contra el histórico. **Si la regla no se sostiene con datos, E5 no
      corre** y la spec se revisa.
- [ ] **E5 — Re-extract de `adv`** con el generador nuevo. 30 flujos, uno por invocación, más
      `nexus-map` como precondición. **Solo después de E4.**
- [ ] **E6 — Re-medir** con el instrumento constante o re-auditando la línea base (**L5**).

## 7. Fuera de alcance

- **La prosa sin anclar**, que sigue siendo la mayoría del conocimiento. Esta spec gobierna
  cómo se ancla lo que se ancla; no convierte prosa en evidencia.
- **Reparar las citas existentes a mano.** Las repara E5 al regenerar, o quedan reactivas.
- **Cablear el check como hook** — el criterio de `hooks/PROMOTION.md` sigue sin satisfacerse.
