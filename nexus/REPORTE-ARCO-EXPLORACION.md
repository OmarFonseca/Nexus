# REPORTE INTEGRAL — el arco de exploración, medido de punta a punta

> **Qué cierra.** El arco que empezó con una pregunta del architect —*«los agentes trabajan
> sobre lo que se les dijo, no sobre lo que existe»*— y terminó con un formato corrido sobre
> tres bugs reales en dos repos. Este documento **mide**; no describe lo construido.
> Fecha de cierre: 2026-08-24 · Convención: `[D]` medido · `[I]` inferido · `[H]` hipótesis

---

## 1. Las métricas de la spec contra sus líneas base

| Métrica declarada en `SPEC-PARTE-BUG` §6 | Línea base | Medido | Lectura |
|---|---|---|---|
| **Miembros de familia que §6 encuentra y el testimonio no nombraba** | 0 — sin formato no se pregunta | piloto 1: **2 de 3** · piloto 2: **+3 formas** · piloto 3: **0** | El valor central se cobró en 2 de 3 |
| **Celdas rechazadas por el gate** | — | **3 bloqueos reales**, 2 de ellos sobre mí | El anti-teatro trabajando, incluso contra su autor |
| **Veces que el aviso disparó, y qué se hizo** | 0 — no existía | **5 `fired`**; en los 5 se escribió el parte | Cero ignorados ⇒ **0 de las ≥2** violaciones que promueven a bloqueo |
| **Costo de llenado por nivel** | presupuesto L3 para todo | L2 dentro de la tabla · L3 razonable | **No se recalibra** §3 |
| **Fixes cuyo §10 encontró miembros vivos post-fix** | — | **0** | Los §10 cerraron limpios porque §6 ya había barrido |
| **Falsos positivos de la ronda de ajuste** | *presupuestados* | **3**, uno por piloto | Presupuestarlos los volvió pasos, no sorpresas |

### El número que justifica el formato

| Piloto | El testimonio decía | El barrido devolvió |
|---|---|---|
| **1** — `puerta` sin validar | 1 campo | **3** campos, con **modos de fallo distintos entre sí** |
| **2** — `bash_write_policy` | «un typo» — *y ya era un hallazgo escrito en el ledger* | **4 formas** de apagar el bloqueo; la peor, `BLOCK_IN_SCOPED` |
| **3** — bug de prompt en `adv` | bug abierto en `fix_log` | **el bug no existe**: arreglado meses atrás fuera del pipeline |

**El piloto 2 es el caso más fuerte:** su testimonio no era memoria sino **un hallazgo ya
registrado con evidencia**, y el barrido igual lo superó. El formato no solo gana contra el
recuerdo — gana contra el registro previo.

**El piloto 3 es el más barato:** el costo del diagnóstico completo se evitó con **un comando**,
porque §1 exige reproducir antes de teorizar.

## 2. Estado de la terna del lazo cerrado — ¿qué falta para que mute veredicto?

Aplicando al parte-bug la definición de `framework_coupling.md`:

| Propiedad | Estado | Evidencia |
|---|---|---|
| **1 · Corre sin humano** | **SÍ** | `parte_bug_guard` en `PreToolUse`; 5 `fired` con estímulo real |
| **2 · Su hallazgo muta el veredicto o bloquea** | **NO — por diseño** | avisa y deja pasar; el bloqueo espera sus ≥2 violaciones |
| **3 · Deja rastro** | **SÍ** | `actor=parte_bug_guard`, los 4 outcomes, `atado` en el detalle |

**Peldaño real: `instrumentado`, no `auto-diagnosticado`** — por la propiedad 2, exactamente como
manda la escalera cuando una de las tres falla.

**Qué falta, en concreto: 2 violaciones documentadas de aviso ignorado.** Hoy hay **0 de 5**: en
los cinco disparos se escribió el parte. Y ese cero **no es un dato malo, es el dato**:

> El instrumento mide, y **todavía no hay evidencia que justifique bloquear**. Promover ahora
> sería el error que `PROMOTION.md` existe para impedir — y este mismo arco produjo el
> contraejemplo de por qué importa: `check_wiring` W4 acusó en falso durante semanas, y un guard
> acusado en falso se desactiva.

**Un lazo distinto SÍ cerró entero**, y conviene no confundirlos: §8 → `feed_scope` → contrato →
`scope_guard` **deniega**. Ahí hay mutación de veredicto porque el enforcement **ya existía** y
solo faltaba la entrada. Es la diferencia entre *construir un guard* y *alimentar el que hay*.

## 3. El veredicto de `ast-grep`

| Clase | Recall | Precisión | Veredicto |
|---|---|---|---|
| **(b)** gemelos de forma — 3 casos | **100%** | — | **GANA** |
| **(c)** precisión | — | c1 **100%** · c3 falla (sintético) | pasa lo crítico |
| **(a)** familias de `adv` — 3 casos | a2 100% | **a2 43%** | **PIERDE** |

**No se adopta como formato de `resolver`;** la política de doble formato **no se activa**.

> **La conclusión no es sobre la herramienta:** *la clase de familia decide si un patrón puede
> resolverla, y eso se sabe antes de instalar nada.* Las familias de `adv` se definen por
> **evaluación de datos** —«¿qué regex aceptan el valor de otro slot?»— o por **posición en el
> flujo** —«¿cuáles ocurren antes del dispatcher?»—. Ninguna de las dos es una forma de código.

Queda como **herramienta del architect** para barrer repeticiones de forma. `INSTALL.md` conserva
su promesa: ninguna skill lo declara en `requires`, ningún hook lo necesita.

## 4. Lo que el arco produjo sin que se pidiera

- **La tesis del framework** (`CORE §2`): *quien escribió la regla la incumple igual — por eso se
  mecaniza en vez de confiarse*, con la fila del ledger como fuente citada. El piloto 3 la
  reforzó desde el otro lado: **el gate me bloqueó a mí, escribiendo el parte que mide el gate.**
- **Tres reglas de construcción de un guard**: evento-por-destino-final · enforcement-solo-con-
  daño-documentado · sensor ≠ alarma.
- **Dos clases nombradas**: *detectar existencia no es detectar operación* (2 instancias `[D]`) y
  *campo de dominio restringido sin validar* (familia cerrada 3/3).
- **La taxonomía de 4 estados de instrumentación**, con `presente-y-muerta` y
  `presente-e-inalcanzable` — los dos que se comportan como ausentes y se declaran presentes.

## 5. Lo que queda abierto, declarado

| Qué | Por qué no se cerró |
|---|---|
| **Promoción aviso → bloqueo** | 0 de 2 violaciones. **Esperando evidencia, no pendiente de trabajo** |
| **Anclaje multi-repo** | `scope_guard` compara rutas relativas al root; un patrón absoluto a otro repo no matchea. Hallado en el 3/3, sin arreglar |
| **`W4`: fix AST completo** | el escalón intermedio está aplicado; el AST conserva su gatillo manual |
| **`c3` de `ast-grep`** | el patrón discrimina por nombre, no por forma. Fantasma **sintético**: no existe en el corpus |
| **`fix_log` de `adv` desfasado** | decisión del architect de ese repo, no de esta sesión |

## 6. Honestidad de garantía de este reporte

- **Tres bugs no son una muestra.** Las cifras describen tres casos elegidos por quien construyó
  el formato. Valen como **existencia** —*el formato encontró lo que el testimonio no nombraba*—
  no como frecuencia.
- **Dos de los tres son del propio framework.** Solo el tercero corrió en repo ajeno, y ahí el
  resultado fue `NO_REPRODUCIBLE`: valioso, pero **no ejercitó §8, §9 ni §10**.
- **El gate mide procedencia, no verdad.** Un diagnóstico equivocado con procedencia perfecta
  sigue equivocado. No cambió, y está declarado desde el diseño.
- **El aviso nunca fue ignorado porque el operador era su autor.** Los 5 `fired` los atendió
  quien construyó el guard. La métrica de promoción necesita disparos sobre alguien que no tenga
  interés en que funcione.
