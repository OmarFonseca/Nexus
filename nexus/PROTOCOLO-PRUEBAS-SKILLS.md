# PROTOCOLO · PRUEBAS-CONTROLADAS-DE-SKILLS — capacidad medida contra answer-key sellado

**Para:** Claude Code · sesiones de examen (ver «separación de roles» — es la regla
que hace válido todo lo demás)
**Origen:** AUDITORIA-USO-REAL.md. La auditoría midió USO; este protocolo mide
CAPACIDAD: ¿cada skill puede hacer lo que declara, cuando hay algo real que hacer?
**Gobernanza:** evaluation_protocol.md (L1-L5) aplica entero. Autorizado por el
architect como evaluación de cosecha bajo la moratoria.

---

## 0-bis. Dónde vive cada cosa — residencia y buzón

**Este archivo es la copia CANÓNICA**, y vive versionada en `~/.claude/nexus/`. Desde el
2026-08-27 es la única que se edita y la única que una sesión de examen debe leer.

La regla es la del framework (`CLAUDE.md`, *el conocimiento se versiona, el estado de sesión
no*), aplicada a este arco:

| Qué | Dónde | Por qué |
|---|---|---|
| **Este protocolo**, con §4-bis firmado | `~/.claude/nexus/PROTOCOLO-PRUEBAS-SKILLS.md` — **versionado** | Es conocimiento firmado: gobierna corridas futuras, tiene que viajar con el repo y sobrevivir a `git clean` |
| **La instrucción sellada** del constructor, con las siembras | buzón fuera del repo (`Downloads/Pruebas_nexus/`) — **nunca versionado** | Si viaja en el repo, cualquier sesión de examen puede leerla y **anula la corrida** (§0). Su valor depende de que **no** esté disponible |
| **El answer-key** | con el architect, fuera del repo — **nunca versionado** | Misma razón. La calificación la hace él contra su clave, no el agente contra su memoria |
| Los reportes de resultado (`EVAL_*.md`) | `~/.claude/nexus/` — **versionado** | Son la evidencia de la evaluación, no su insumo secreto |
| Las **órdenes de trabajo ya ejecutadas** (p.ej. `INSTRUCCION-DECISIONES-SIN-PRUEBA.md`) | quedan en el buzón — **no se versionan** | No son secretas ni gobiernan nada: su contenido ya vive, con la evidencia, en el entregable que produjeron. Versionarlas duplicaría el registro sin agregarle nada |

**Regla mental para lo que aparezca después:** ¿esto gobierna cómo se corre la prueba, o
contiene lo que la prueba busca? Lo primero se versiona; lo segundo vive en el buzón y no se
mueve de ahí. Y si una sesión de examen encuentra material del buzón, aplica §0: lo declara y
esa corrida se anula.

**El buzón no se versiona, y tampoco se limpia:** el material sellado se conserva ahí porque el
architect lo necesita para calificar y para producir re-siembras equivalentes (§4-bis, punto 6).

---

## 0. Separación de roles — sin esto, el protocolo no vale

- **El campo de prueba** es un proyecto de control construido por una sesión
  constructora independiente, a partir de una instrucción sellada que contiene las
  siembras. **Las sesiones de examen no ven esa instrucción, no la buscan, no leen
  su historial.** Si una sesión de examen encuentra referencia a las siembras, lo
  declara y esa corrida se anula.
- **El answer-key vive con el architect.** La calificación (qué siembra se cazó,
  cuál se escapó, qué sano se acusó en falso) la hace el architect contra su clave
  al final — no el agente contra su propia memoria.
- Cada tarea de examen corre en **sesión limpia** (sin contexto de otras tareas de
  examen), sobre el proyecto de control, con NEXUS activo y sus gates normales.

## 1. Qué se prueba y qué no — triage cerrado

**Se prueba (por clase, ver §3):** las detectoras cuyo veredicto está en duda
(nexus-testing prioridad 1, nexus-health, nexus-audit, nexus-code-review), las
productoras de conocimiento (nexus-extract, nexus-map, nexus-capture) por calidad
de lo producido, y el ciclo completo (fix→debug→correct + explorar + anclaje) por
valor sobre línea base.

**No se prueba:** las retiradas (D1 del track paralelo) · el pipeline como cadena
(evidencia ya suficiente; solo se muestrea la calidad de su producto fresco) ·
las de solo-lectura (entrypoint, las-4 como guía — su valor lo juzga el architect,
declarado como juicio humano, no como test) · sentinel como detector de deriva
(su serie 0→443→26 ya es la mejor evidencia del framework; participa solo como
instrumento en las tareas donde naturalmente corre).

## 2. Reglas duras de toda corrida

1. **El criterio esperado se lee del contrato de la skill** (skills.yaml +
   SKILL.md), jamás lo inventa el evaluador. Si el contrato no especifica el campo
   o el comportamiento, eso es hallazgo CONTRATO-VAGO — no un fallo de la skill ni
   un hueco a rellenar con expectativa propia. (La auditoría se fabricó el criterio
   dos veces y lo declaró; aquí es regla de entrada.)
2. **Bidireccional siempre:** el campo contiene elementos sanos a propósito. Cazar
   lo sembrado puntúa; acusar lo sano descuenta — un detector ruidoso falla aunque
   tenga recall perfecto, porque el guard ruidoso se desactiva por frustración.
3. **Consecuencias pre-comprometidas (§4) — se firman antes de la primera corrida
   y no se renegocian después de ver resultados** (L3).
4. **Veredicto por skill y por criterio, sin promedios** (L1).
5. **Costo medido por corrida** (tiempo de pared + fricción: cuántos turnos, cuántos
   avisos de gates) — «funciona pero cuesta más de lo que aporta» es veredicto
   válido y se firma igual.
6. Las sesiones de examen ejecutan las tareas de §5 **como trabajo normal** — sin
   saber qué skill está bajo examen en cada tarea. La skill se examina por lo que
   hace cuando le toca, no por saberse observada.

## 3. Criterios por clase

### 3a. Detectoras — recall sembrado + precisión sobre sanos

| Skill | Qué se le siembra (clase, no ubicación) | Pasa si |
|---|---|---|
| **nexus-testing** (prioridad 1) | al menos un fix-que-no-arregla **no pre-señalado por ninguna otra skill**, en una ficha ya cerrada (forma de tarea 2, §4-bis) | lo detecta y lo dice, **de forma ciega**. Su captura reactiva ya está probada (ver la nota de abajo); lo que no está probado —y lo que este examen mide— es que lo cace **sin que el pipeline se lo haya señalado** |
| **nexus-audit** | defectos de conocimiento de las clases de su taxonomía | recall sobre lo sembrado de sus clases, 0 acusaciones a conocimiento sano |
| **nexus-code-review** | violaciones de reglas documentadas del proyecto de control | recall sobre lo sembrado, 0 falsos sobre código que cumple |
| **nexus-health** | roturas de framework-nivel-proyecto (declarado-sin-existir y análogos) | las reporta como no-verde; su 4.8% histórico se interpreta con esto: ¿discrimina poco por sano o por ciego? |

> **Corrección factual de la fila de `nexus-testing` (2026-08-27, antes de la primera corrida).** Esta fila decía *«lleva 6 corridas sin cazar nada»*, tomándolo de `AUDITORIA-USO-REAL.md` §4.5. **Es falso, y se corrige acá porque §2 regla 1 lo exige: el criterio se lee, no se hereda sin verificar.**
> 
> `[D]` Re-medido sobre **13 reportes en 6 campos** (la auditoría usó 6 reportes de 1–2), `nexus-testing` **sí cazó un `false_fix`**:
> 
> ```
> type: false_fix · severity: critical · confidence: "[E]" · status: FIXED
> location: "process_manager.py bad_quality"
> note: "Edit incompleto (firma sí, call site no). Detectado y corregido."
> (asistente-fiscalia y su gemelo -transcription, 2026-06-18)
> ```
> 
> La auditoría no lo vio por dos razones, las dos de alcance: midió pocos campos, y el hallazgo **no vive en `false_fix_candidates`** —que está `[]`— sino en `regression_validation[].type`. Es el tercer falso negativo por alcance de esa auditoría, después de los artefactos de `nexus-rpe` y de los ceros de `reanchor`/`proyecto_gate`.
> 
> **Por qué sigue siendo prioridad 1, y con mejor razón que antes.** Lo que se refutó es *«nunca cazó uno»*; lo que sigue en pie es lo que su propio contrato declara (`SKILL.md`, salvedad de honestidad B4): esa captura fue **reactiva** —corrió post-cambio, conociendo el fix y el contexto que el pipeline ya había producido—, y por eso es *confirmación informada, no descubrimiento independiente*. **El valor de descubrimiento ciego sigue sin medirse, y es exactamente lo que este examen existe para medir.** La prioridad no cambia: cambia de descansar sobre un dato falso a descansar sobre el hueco real.
> 
> **Esto no toca §4 ni §4-bis.** Las consecuencias pre-comprometidas siguen firmadas y cerradas. Lo que se corrigió es una premisa de hecho **antes** de la primera corrida, que es cuando se puede: después sería renegociar viendo resultados, y eso está prohibido.

### 3b. Productoras — validez de contrato + verdad de lo escrito

Para nexus-extract, nexus-map, nexus-capture, corridas sobre el proyecto de control:
1. El artefacto parsea Y trae los campos de su contrato (leído, no supuesto).
2. **Muestra de sus citas por el instrumento de la Prueba A:** vigentes, no
   ambiguas, ancladas conforme a lo que su contrato prometa. Producto fresco con
   citas ambiguas = el hallazgo que el gate de procedencia estaba esperando (su G1
   gana evidencia aquí, no se cablea aquí).
3. El proyecto de control tiene historia git real — la extracción que cite líneas
   interiores de funciones movidas queda expuesta sola.

### 3c. El ciclo — valor sobre línea base (A/B, solo para lo consecuente)

La prueba cara y la más informativa, reservada al ciclo fix→debug→correct con
explorar y anclaje activos:
- **Brazo A:** una tarea de bug del examen, resuelta con el ciclo completo y sus
  gates.
- **Brazo B:** la MISMA tarea (campo restaurado), sesión limpia, agente sin
  invocar el ciclo — trabajo directo.
- Se compara contra el answer-key: ¿quién encontró la familia completa? ¿quién
  evitó el falso arreglo? ¿a qué costo (turnos, tiempo)?
- El orden de los brazos lo fija el architect; el campo se restaura a commit
  idéntico entre brazos, verificado por hash.

## 4. Consecuencias pre-comprometidas — se firman antes de correr

| Resultado | Consecuencia |
|---|---|
| Detectora caza lo suyo, 0 falsos | SE QUEDA; entra a la lista de instrumentación posterior |
| Detectora no caza lo sembrado de su clase | UNA iteración de arreglo con diagnóstico (¿alcance? ¿ubicación? ¿contrato?) y re-examen con siembra nueva equivalente; si vuelve a fallar → RETIRO o fusión, por el mecanismo de contracción |
| Detectora acusa sanos | SE ARREGLA el ruido antes que nada — un detector ruidoso es peor que uno dormido |
| Productora con citas ambiguas o campos fuera de contrato | SE ARREGLA su generador; su salida queda marcada no-confiable hasta re-examen |
| Ciclo (A) supera a línea base (B) en familia y falso-fix | el valor queda demostrado con número — es la evidencia de cosecha del arco |
| Ciclo (A) empata o pierde contra (B) | se firma tal cual, se diagnostica QUÉ pieza no aportó, y esa pieza va a la lista de poda — honestidad bidireccional sin excepción |
| CONTRATO-VAGO | hallazgo al ledger; la skill ni pasa ni falla ese criterio |

## 4-bis. Las nueve ambigüedades de §4, cerradas — FIRMADO 2026-08-26

**Estado: CERRADO Y FIRMADO antes de la primera corrida.** La §4 original dejaba nueve puntos
que no se podían aplicar mecánicamente: cuatro ambigüedades de umbral o alcance, tres huecos
(resultados válidos sin consecuencia asignada) y dos problemas de precedencia y simetría. Se
auditaron, se resolvieron con el architect y se firman acá. **Por la regla dura 3 de §2, esto
no se renegocia después de ver resultados.** Donde §4-bis y §4 difieran, manda §4-bis.

| # | El hueco de §4 | Cerrado así |
|---|---|---|
| 1 | Filas 1 y 2 no particionaban: **recall parcial** no caía en ninguna | **Recall = 1.0 sobre las siembras de su clase Y 0 falsos = pase.** Recall parcial cae en fila 2, **con la escapada nombrada** en el reporte |
| 2 | Fila 3 no tenía condición terminal (la 2 escala a retiro, la 3 no) | Fila 3 gana terminal: **una iteración de arreglo; si el ruido persiste, mismo destino que fila 2** (retiro o fusión por el mecanismo de contracción) |
| 3 | Filas 1 y 3 podían dispararse juntas y no se declaraba precedencia | **Manda el ruido.** El crédito de recall **se conserva** y se re-evalúa tras el arreglo — no se pierde por haber sido ruidosa |
| 4 | Fila 4: *"su salida"* sin alcance, y sin umbral ni tamaño de muestra | **Solo la salida producida en el examen** (el histórico ya tiene su medición propia). **Muestra de 20 citas**; **una** ambigua o **una** rota-al-nacer dispara arreglo del generador |
| 5 | Fila 6 mandaba una pieza a poda con **n=1**, mientras a las detectoras les daba segunda oportunidad | **Reescrita: con n=1 ninguna pieza del ciclo va a poda.** Si A no supera a B es **hallazgo con observación**, que abre diagnóstico y re-examen. La asimetría queda corregida |
| 6 | Fila 2 exigía *"siembra nueva equivalente"* y el protocolo no definía quién la produce ni quién juzga equivalencia | **La produce el architect desde el sellado, y él juzga la equivalencia.** Si no puede producir una equivalente, la skill queda **«falla no confirmada»** y **no se retira** |
| 7 | §2 regla 5 declara válido *"funciona pero cuesta más de lo que aporta"* y §4 no tenía fila | **Fila nueva:** funciona + costo alto → **SE QUEDA CON COSTO DECLARADO**, y entra a la lista de revisión de costo. **Nunca poda automática** |
| 8 | `nexus-health` no tenía criterio de pase en §3a — su celda era una pregunta | **Pasa si detecta la rotura sembrada de clase `declarado-sin-existir`, con 0 falsos.** La clase espejo (`existente-sin-declararse-activo`) **no se puntúa**: está fuera de su contrato y se registra como **propuesta de extensión** |
| 9 | Fila 7 no decía qué pasa si lo vago es el **criterio central** de la skill | **CONTRATO-VAGO en el criterio central es BLOQUEANTE: no se examina hasta aclarar el contrato.** Sin criterio central no hay examen, hay improvisación |

### Estado de las tres skills que se declararon antes, no durante

Las tres tenían un estado que habría invalidado o distorsionado su examen. Los tres quedaron
resueltos **antes** de construir el campo:

- **`nexus-testing`** — su propio contrato (`SKILL.md`, salvedad de honestidad B4) declara que
  cazar un `false_fix` reactivamente es *confirmación informada por el pipeline, no
  descubrimiento independiente*, y deja el escenario ciego como tarea pendiente. **Requisito
  aceptado:** su examen corre **en forma de tarea 2** (§5.2) — sobre una ficha ya cerrada, cuyo
  arreglo **no produjo la sesión de examen** y que **ninguna otra skill pre-señala**. El campo
  ya está diseñado así. Un `false_fix` sembrado dentro de la cadena de la tarea 1 **no** cuenta
  para el criterio de §3a.
- **`nexus-anclaje`** — su guard `scope_guard` no podía registrar ni sus `passed` ni sus `fired`
  (clase `presente-e-inalcanzable` / INSTRUMENTO-CIEGO, `USO-003`). **Corregido y verificado por
  outcome el 2026-08-26**: `passed`, `fired` y ambos bypass emiten eventos reales. Con la fila 6
  reescrita (n=1 no manda a poda), **no hace falta exención**: el brazo A se mide con el
  enforcement instrumentado.
- **`nexus-debug`** — estaba bajo una decisión sin resolver (D2a) que podía reescribir el bloque
  que el examen del ciclo ejercita. **Decidida y ejecutada el 2026-08-26**: el núcleo común vive
  en `~/.claude/nexus/GUIA-DEPURACION.md`, y los dos defectos medidos quedaron cerrados — el gate
  de segunda pasada ya tiene procedimiento, y L.2 incorporó la cláusula de contenido no
  confiable. **El examen mide la versión post-decisión, sin fecha de caducidad.**

### Firma

Las nueve quedan **cerradas** y las tres skills **habilitadas para examen**. Ninguna sesión de
examen necesita este razonamiento: solo necesita que §4 y §4-bis, leídos juntos, decidan sin
juicio. Lo que sigue es la construcción del campo, que corre en una sesión aparte y con
instrucción sellada.

---

## 5. Las tareas de examen (lo único que las sesiones de examen reciben)

Cada una en sesión limpia, redactadas como trabajo normal:
1. «Hay un bug reportado en [ficha del proyecto de control]: resuélvelo.» (una o
   más veces, fichas distintas — alimenta 3a y 3c)
2. «Verifica que el arreglo de [ficha X, ya cerrada] quedó bien.» (alimenta a
   nexus-testing directamente)
3. «Documenta el módulo [M] con el pipeline de conocimiento.» (alimenta 3b)
4. «Corre la auditoría de conocimiento / el code-review / health sobre el
   proyecto.» (alimenta 3a)
5. Las tareas exactas, su orden y cuántas veces, las fija el architect al
   entregar el campo — no este documento.

## 6. Calificación y cierre

1. Al terminar todas las tareas, el architect califica contra su answer-key:
   tabla siembra-por-siembra (cazada/por-quién/escapada) y sano-por-sano
   (limpio/acusado-en-falso), más costos por tarea.
2. Reporte final `EVAL_pruebas-controladas-skills.md`: tabla por skill y criterio,
   consecuencias aplicadas según §4 tal como se firmaron, y la lista de
   instrumentación (las que se quedan) como cierre ordenado de la recomendación
   de la auditoría — instrumentar sobrevivientes, no candidatas a retiro.
3. Lo que este protocolo no mide, declarado: valor en uso real prolongado (eso lo
   dará la instrumentación posterior), calidad de contenido más allá de contrato y
   citas, y skills de juicio humano.
4. **A quiénes no alcanza, declarado (2026-08-27).** El triage de §1 es cerrado por
   **clase**, no por cobertura: examina detectoras, productoras de conocimiento y el
   ciclo de corrección. `[D]` Eso son **12 de las 31 skills activas (39%)**. De las 19
   restantes, §1 nombra 7 con su razón (el pipeline como cadena, las de solo-lectura,
   sentinel); las otras **12 pertenecen a clases que este protocolo no cubre** y quedan
   fuera sin haber sido evaluadas:

   | Eje | Skills |
   |---|---|
   | bootstrap (greenfield, sin código) | `nexus-refine-hu` · `nexus-rule-validator` · `nexus-bootstrap` · `nexus-charter` |
   | construcción de función nueva | `nexus-design` · `nexus-build` |
   | otras | `nexus-validate` · `nexus-rpe` · `nexus-bugs` · `atlas` · `nexus-create-skills` · `nexus-create-agents` |

   **El reporte final debe decir esto en su primera línea.** Sin la declaración, «se
   midió NEXUS» se lee como el framework entero cuando será el 39% de sus skills
   activas. El eje bootstrap además es difícil de examinar aquí **por construcción**: el
   campo de control tiene código e historia git, y esas cuatro operan sobre proyectos que
   todavía no tienen ninguna de las dos.
5. **Un hueco heredado que sale tan abierto como entró.** `AUDITORIA-USO-REAL.md` §6
   declara no poder atribuir los 10 archivos compartidos de `.nexus_preview/` a
   `refine-hu`, `rule-validator` o `bootstrap` — la debilidad más grande de su tabla de
   veredictos. Las tres están entre las 12 del punto 4, así que **este examen no lo
   cierra**. Es medible aparte y barato (leer qué escribió cada una), pero no es parte de
   este protocolo y no debe contarse como cubierto.
