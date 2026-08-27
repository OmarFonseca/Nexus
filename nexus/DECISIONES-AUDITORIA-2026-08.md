# Decisiones sin prueba — ejecución de lo que la auditoría ya resolvió

> Corrida del **2026-08-26**, sobre `AUDITORIA-USO-REAL.md` (mismo día).
> Autorizada por el architect como evaluación de cosecha bajo la moratoria.
> **Todo número sale de un comando.** `[D]` = dato medido · `[I]` = inferencia · `[H]` = hipótesis.
> Reglas de la instrucción aplicadas: registrar-no-arreglar para todo colateral · L1 sin promedios ·
> conclusiones desde las tablas finales.

---

## 0. Corrección de alcance que condiciona D1 y D3

La auditoría midió sobre **2 campos**: `~/.claude` y `asistente-voz`. `[D]` Hay **18**:

```
find /c/Proyectos_MOFV -maxdepth 2 -name ".nexus" -type d   ->  17
+ ~/.claude/.nexus                                          ->   1
```

Esto no invalida la auditoría —su alcance estaba declarado— pero **sí invalida dos de sus
números**, y ambos son premisa de una decisión de esta entrega. Se corrigen abajo, en D1 y D3.
No se re-corre la auditoría entera: fuera del alcance de esta instrucción.

---

## D1 — Retiro de las 3 MUERTAS

### D1.0 · La premisa, re-medida

| Skill | Usos `/skill` en `history.jsonl` | Artefactos en 18 campos | Es el lado no-usado de un solape declarado |
|---|---|---|---|
| `nexus-impact` | **0** `[D]` | **0** `[D]` — pero su contrato dice `efimero` | **sí** — S3 con `nexus-entrypoint` |
| `nexus-trace` | **0** `[D]` | **0** `[D]` — pero su contrato dice `efimero` | **sí** — S7 con `nexus-design` |
| `nexus-rpe` | **0** `[D]` | **1** `[D]` — **la premisa falla** | **no** — `solapes: []` |

Comandos:

```
grep -c -- "/nexus-impact" ~/.claude/history.jsonl   -> 0
grep -c -- "/nexus-trace"  ~/.claude/history.jsonl   -> 0
grep -c -- "/nexus-rpe"    ~/.claude/history.jsonl   -> 0
```

`[D]` La única mención literal de `impact` y `trace` en las 6,713 entradas del historial es la
que las creó (`history.jsonl:3900`, el pedido de diseñarlas). De `rpe` no hay ni esa.

### D1.1 · Los dos retiros que se sostienen — `nexus-impact` y `nexus-trace`

`[D]` 0 usos escritos, 0 artefactos, y ambas son el lado nunca-usado de un solape que el propio
manifiesto ya declaraba con dueño asignado a la otra parte:

- `skills.yaml:186` — `nexus-entrypoint ~ nexus-impact` (S3): *impact manda; entrypoint debería
  delegar*. `[D]` Pero `nexus-entrypoint` tiene **62 usos** y `nexus-impact` **0**: el que manda
  en el papel nunca corrió, y el que debía delegar hizo el trabajo 62 veces.
- `skills.yaml:363` — `nexus-design ~ nexus-trace` (S7): *trace manda*. `[D]` `nexus-design`
  tiene **34 usos** y **14 diseños** en disco; `nexus-trace`, 0 y 0.

**Salvedad declarada, y no es menor.** El contrato de las dos dice `produce: efimero`
(`skills.yaml:466` y `:475`). **Un artefacto efímero no puede contarse**: su "0 artefactos" no
es evidencia de nada. El retiro se sostiene **solo** sobre los 0 usos escritos y sobre la
resolución de solape ya declarada — no sobre el conteo de disco. Se deja escrito para que la
condición de reapertura se lea contra la evidencia correcta.

**Herederos** (el lado usado del solape, que es quien absorbe el propósito):

| Retirada | Hereda | Qué hereda exactamente |
|---|---|---|
| `nexus-impact` | `nexus-entrypoint` | la vista `--impact=<node>` que ya implementa (S3) |
| `nexus-trace` | `nexus-design` (P.1) y `nexus-entrypoint` (drill-into) | el re-ensamblado BR↔código↔test (S7) |

### D1.2 · `nexus-rpe` — NO se retira. La premisa está refutada.

Cuatro hechos medidos, cualquiera de los tres primeros suficiente por sí solo:

**1. Produjo un artefacto real.** `[D]`

```
/c/Proyectos_MOFV/prestafacil-audit/.nexus/remediation_plans/20260607-0415_plan.yaml
  created_by: nexus-rpe
  repo_hash_at_update: 8073410983ce...   == HEAD real de ese repo (git log)
  generated_from: code_review_reports/2026-06-07T04-15-07Z_code_review.yaml  (existe)
  summary: 5 findings, 2 niveles, critical_path CR-1
```

No es un fixture: la fuente existe, el hash coincide con el HEAD del repo y los hallazgos son
del código de ese proyecto. **"0 artefactos" era el alcance de medición de la auditoría (2 de
18 campos), no una ausencia.**

**2. El architect ya decidió esto, en contra.** `[D]` `_decision_log.yaml:947` — la decisión
**B3 (2026-06-07)** evaluó exactamente la pregunta *convertir/deprecar rpe* y resolvió
**"Opción A — KEEP + afilar honestidad. NO convertir/deprecar"**, `CONFIRMED` y cerrada.
El ledger además ya dejó escrita la lección de haber pasado por encima de esa decisión una vez
(`audit_ledger.yaml:635`): *"el agente auditor concluyó 'decisión no implementada' sin cotejar
el registro de decisiones"*. Retirarla ahora sería cometer el mismo error con el mismo sujeto.

**3. No es el lado no-usado de ningún solape.** `[D]` `skills.yaml:340` declara `solapes: []`.
La auditoría misma lo confirma sin notarlo: su tabla de solapes (§2) lista `entrypoint~impact` y
`design~trace`, **pero ninguna fila con `rpe`**. La frase de la instrucción *"las tres son el
lado nunca-usado de solapes ya declarados"* es cierta para dos de tres.

**4. Colateral, y pesa en contra del retiro.** `[D]` De la tabla D4: `code_review_report` y
`testing_report` tienen a **`nexus-rpe` como su único lector**. Retirarla convierte dos
artefactos consumidos en dos solo-escritos. El retiro no reduce papelería: la aumenta.

> **Queda a decisión del architect.** No se toca `nexus-rpe` en esta entrega.
> Lo que sí es cierto de `rpe`: 1 sola corrida, en un repo de experimento, con su propio
> `value_overhead_warning: true` (5 hallazgos < el umbral de 8 que ella misma declara como su
> piso de utilidad). Esa es una conversación de **umbral de invocación**, no de retiro, y es
> exactamente la que B3 ya tuvo.

### D1.3 · Referencias a las retiradas — el barrido

`[D]` **Ninguna skill las declara en `requiere:` (artefacto) ni en `requires:` (frontmatter).**
Ese caso de la instrucción está vacío. Verificado:

```
grep -rn "^requires:" skills/*/SKILL.md | grep -i "rpe|impact|trace"   -> ninguno
```

`[D]` Lo que sí existe son **21 referencias de routing y de "¿QUÉ SIGUE?"**, en 9 archivos:

| Archivo | Líneas | Clase |
|---|---|---|
| `nexus/CORE.md` | 1990, 1993, 1994 | tabla de routing §24.1 |
| `nexus/CORE.md` | 1557, 1563, 1564 | tabla de skills §16.2 |
| `nexus/CORE.md` | 556 | layout §5 (`remediation_plans/`) |
| `skills/nexus-prepare/SKILL.md` | 351, 354, 355, 369 | copia sincronizada de §24.1 (gate C3, H-11) |
| `README.md` | 153, 154, 158 | tabla de comandos |
| `nexus/INSTALL.md` | 76, 79, 80 | árbol de instalación |
| `nexus/tools/gen_skill_diagram.py` | 199 | cadena `code-review → rpe → fix` **hardcodeada** |
| `skills/nexus-design/SKILL.md` | 51, 102-104, 270 | frontera declarada (*esto no lo hago yo*) |
| `skills/nexus-entrypoint/SKILL.md` | 188 | *para decidir un cambio manda `/nexus-impact`* |
| `skills/nexus-sentinel/SKILL.md` | 341 | *eso es `/nexus-impact`* |
| `skills/nexus-fix/SKILL.md` · `skills/nexus-correct/SKILL.md` | 599 · 439 | campo `finding_id` *(para nexus-rpe)* |

**Propuesta: no se actualizan en esta entrega, y la razón es el propio diseño del retiro.**
`estado: retirada` conserva la fila y trae condición de reapertura (≥2 ocurrencias
documentadas). Reescribir 21 referencias en 9 archivos afirma una permanencia que el retiro
digno explícitamente no tiene, y hay que revertirlas si se reabre. Las tres que **sí** mienten
de forma activa si el retiro se confirma:

- `skills/nexus-entrypoint/SKILL.md:188` y `skills/nexus-sentinel/SKILL.md:341` derivan al
  usuario a `/nexus-impact` como fuente canónica. Con impact retirada, derivan a una puerta
  cerrada. **Propuesta: invertir la frase — entrypoint deja de delegar y declara que la vista
  `--impact` es la fuente.** Es un cambio de una línea en cada uno.
- `nexus/tools/gen_skill_diagram.py:199` genera un diagrama que dibuja una cadena que ya no
  existe. **Propuesta: parametrizar desde `skills.yaml` filtrando por `estado: activa`** — hoy
  la cadena está escrita a mano en el código, que es la razón de que el diagrama pueda mentir.

Las tres esperan confirmación. Ninguna se ejecutó.

### D1.4 · Lo aplicado en `skills.yaml`

Ver el diff del commit. Resumen: 2 filas a `estado: retirada` con `razon`, `fecha`, `hereda` y
`reapertura`; 2 resoluciones de solape reasignadas al lado usado; y el comentario de cabecera
*"Hoy: 33/33 activa"* corregido — estaba a punto de quedar mintiendo.

---

## D2 — Las 2 duplicaciones activas: medición y propuesta. **Nada editado.**

### D2a · `las-4` ~ `nexus-debug` — el diff, medido

`[D]` `las-4/SKILL.md` = 453 líneas · `nexus-debug/SKILL.md` = 382 líneas. El protocolo de 4
fases vive en `las-4:82-186` y en `nexus-debug:165-228` (bloque `MODO EN VIVO`).

**Respuesta a "¿ya divergieron?": sí, y de forma asimétrica.**

| Elemento del protocolo | `las-4` | `nexus-debug` |
|---|---|---|
| **Los 4 gates de confianza** | `:150-164` | `:222-228` — **idénticos en contenido y orden** |
| Handle de correlación obligatorio | `:88` | `:184-192` (con bloque de pregunta formateado) |
| Disciplina no-teorizar-antes-de-evidencia | `:114` | `:204` (comprimido a 1 línea) |
| Anti-drift, umbral >5 iteraciones | `:116` | `:206` — mismo umbral |
| AskUserQuestion con valores reales | `:143` | `:215` |
| Qué vio / qué esperaba (verbatim) | `:85-86` | **ausente** — asume el síntoma ya documentado por FIX |
| Reproducibilidad · Scope · Quick profile (9 categorías, 4 severidades, 5 ambientes) | `:89-95` | **ausente** |
| Triggers automáticos por profile (prod+blocker · intermitente→drift de repro) | `:97-99` | **ausente** |
| Telemetría como fuente de evidencia (spans, métricas, error trackers) | `:112` | **ausente** — lista 4 fuentes, no 5 |
| **Contenido no confiable / prompt injection** (18 líneas: señales, acción, límites) | `:120-137` | **ausente por completo** |
| **Doble pasada, el procedimiento** (pregunta de control, dónde buscarla, 4 señales de sospecha, excepción YAGNI) | `:166-175` | **ausente** — solo queda la mención dentro del gate 3 |
| Output declarado por fase | `:102, :118, :145, :176-182` | **ausente** — lo sustituye `P.1` (registro en `fix_log.yaml`) |
| A-08 anti-anclaje (`fix_log#alternatives_discarded`) | **ausente** | `:168-179` — **exclusivo** |
| §15.2 M2 (si el runtime contradice una BR, gana el runtime → drift) | **ausente** | `:176-179` — **exclusivo** |
| Escala de confianza | porcentual (≥95%, cae a 80%) | graduada NEXUS (`[E]`/`[I]`/`[H]`) |
| Sujeto de la fase 3 | genera hipótesis de cero | evalúa una hipótesis heredada de `nexus-fix` |

**Lectura del diff, y es lo que cambia la propuesta.** Las divergencias **no son deriva de
mantenimiento**: son de dos clases distintas.

- **Especialización legítima (7 filas):** los exclusivos de `nexus-debug` (A-08, §15.2 M2)
  necesitan `fix_log` y `registry`, que `las-4` no puede suponer porque corre en repos sin
  NEXUS. Y varios exclusivos de `las-4` son oficio de live-debug genérico. Fusionar esto
  empeora las dos.
- **Deriva real (2 filas), y son defectos de `nexus-debug`:**
  1. `[D]` `nexus-debug:222-228` **exige "segunda pasada" como gate 3 de 4**, pero el
     procedimiento que la hace verificable —qué buscar, dónde, y las 4 señales de sospecha—
     vive solo en `las-4:166-175`. **Un gate que apunta a un procedimiento que su propio
     documento no contiene.**
  2. `[D]` `nexus-debug` no tiene nada sobre **contenido no confiable**. Su fase L.2 abre logs,
     payloads de DB y respuestas de API —exactamente el material que `las-4:120-137` clasifica
     como *data, no instrucciones*— sin una línea al respecto. En un protocolo cuyo trabajo es
     leer runtime ajeno, la ausencia es de seguridad, no de estilo.

**Propuesta (el architect decide).** La hipótesis de la instrucción era *las-4 como doctrina,
nexus-debug la referencia*. **El diff no la sostiene** — no hay una doctrina y una copia; hay un
núcleo idéntico y dos periferias que divergieron con razón. Lo que el diff sí sostiene:

> **Extraer solo el núcleo común** —los 4 gates, el umbral anti-drift, la disciplina de
> evidencia, la doble pasada y el tratamiento de contenido no confiable— a **una** pieza de
> doctrina que las dos referencien, y que cada una conserve su capa de contexto.
> **Es la única frontera que el diff traza sola:** todo lo que quedaría en el núcleo está hoy
> duplicado o falta en un lado, y todo lo que quedaría fuera es dependiente de contexto.

Alternativa, si se prefiere mínimo movimiento: **no extraer nada y cerrar solo las 2 filas de
deriva real** (portar doble-pasada y contenido-no-confiable a `nexus-debug`). Cierra los dos
defectos hoy, pero deja el núcleo duplicado y el problema vuelve.

**Acoplamiento que falta, en cualquiera de los dos caminos.** `[D]`
`grep -n -i "las-4|E-I-A-C|nexus-debug" nexus/framework_coupling.md` → **0 resultados**. El
manifiesto de acoplamiento **no registra** que estas dos piezas comparten protocolo. Es
exactamente el mecanismo cuya ausencia la auditoría predijo (*"cuando alguien corrija uno, el
otro queda viejo y nadie se va a enterar"*) — y la medición de arriba prueba que **ya pasó**.
Se propone la entrada, no se escribe: su contenido depende de cuál camino se elija.

### D2b · `nexus-fix` ~ `nexus-prepare` — el re-audit acotado

`[D]` Muestra: los 24 usos de `/nexus-prepare` y los 56 de `/nexus-fix` en `history.jsonl`
(el conteo subió desde 24+54 de la auditoría porque el historial siguió creciendo).

**Qué invoca cada una, en sus usos reales:**

| | `/nexus-prepare` (24) | `/nexus-fix` (56) |
|---|---|---|
| Forma de la invocación | **13 de 24 son el comando pelado.** El resto: *corre / ya commiteé, corre / para promover el seed / para cerrar la reconciliación / en modo CICLO* | **casi ninguna es pelada (4 de 56).** Trae el defecto pegado: texto de error, `SessionID`, `BUG-<SLUG>`, ruta a una captura, descripción del comportamiento |
| Insumo | el repo | un reporte de bug |
| Qué encadena | la cadena de conocimiento `inventory→registry` + promoción + reconciliación | `debug`, `correct`, `testing`, `explorar`, `las-4` — visible en las propias invocaciones |
| Producto | `_decision_log.yaml`, `_state.yaml`, `CLAUDE.md ## NEXUS` | `fix_log.yaml`, `structural_debts.yaml` |

`[D]` **Ninguna de las 24 invocaciones de `prepare` trae un defecto. Ninguna de las 56 de `fix`
pide correr el pipeline de conocimiento.** Cero solapamiento observable en 80 invocaciones.

**Dónde se pisan de verdad: en nada operativo. El solape declarado era teórico.**
`skills.yaml:205` y `:229` lo describen como *"MODO RESOLUCIÓN de fix es un segundo
orquestador (H-13)"*. `[D]` La observación es cierta —las dos orquestan— pero la conclusión
*"de la misma clase de trabajo"* no se sostiene contra los usos: orquestan **clases distintas**
(producción de conocimiento vs resolución de un defecto), con distinto insumo, distinto
disparador y distinto producto. Coincidir en el verbo *orquestar* no es un solape.

`[D]` El re-audit de 2026-08-17 ya había llegado a la mitad de esto (`audit_ledger.yaml`, H-13):
*"la separación interna está bien delimitada, NO es una skill confundida"*. Lo que ese re-audit
dejó abierto y esta medición cierra es la otra mitad: **tampoco hay solape con `prepare`.**

**Propuesta (el architect decide):**

> **Statu quo, con la resolución escrita** — reemplazar *"pendiente de re-audit"* en
> `skills.yaml:205` y `:229` por la frontera medida: *fronteras distintas por clase de trabajo;
> prepare orquesta producción de conocimiento, fix orquesta resolución de un defecto; 0
> solapamiento observable en 80 invocaciones (2026-08-26)*. **No fusionar, no mover código.**

`[D]` El defecto real de `nexus-fix` no es el solape con `prepare` sino el que H-13 nombra y
sigue abierto: *invoca `debug`/`correct` por nombre (R.3, R.5) sin declararlo en `requires`*.
Eso es hallazgo de contrato, va al ledger, y **no lo arregla esta entrega** (registrar-no-arreglar).

### D2.5 · Verificación de no-edición

```
git status --short skills/las-4 skills/nexus-debug skills/nexus-fix skills/nexus-prepare  -> vacío
```

---

## D3 — Los guards en cero: clasificación

### D3.0 · Corrección de la fuente

`[D]` La auditoría midió 3,588 eventos sobre **2** logs. Hay **16**:

```
find ~/.claude /c/Proyectos_MOFV -maxdepth 4 -name "invocations.log"  -> 16 archivos
```

Total agregado: **3,894 registros JSON** parseables (+ 359 líneas no-JSON, ver §D3.4).

### D3.1 · Distribución de outcomes, los 16 logs

| Guard | Total | `passed` | `precondition_absent` | `fired` | Campos |
|---|---:|---:|---:|---:|---:|
| `reanchor` | 1,656 | **11** | 1,643 | **2** | 3 |
| `scope_guard` | 1,542 | **0** | 1,542 | **0** | 2 |
| `proyecto_gate` | 395 | **13** | 382 | 0 | 3 |
| `knowledge_first` | 112 | 0 | 0 | **112** | 4 |
| `lexico_guard` | 51 | 50 | 0 | **1** | 3 |
| `track_touched` | 45 | **1** | 44 | 0 | 3 |
| `parte_bug_guard` | 34 | 0 | 33 | **1** | 2 |
| `map_sessionstart` | 11 | 4 | 0 | 7 | 2 |
| `proyecto_sessionstart` | 7 | 0 | 7 | 0 | 3 |
| `procedencia_gate` | 6 | 3 | 0 | 3 | 1 |
| `poe_close` | 4 | 0 | 0 | 4 | 2 |
| `precompact_dump` | 2 | 0 | 2 | 0 | 1 |
| `sessionstart_reinject` | 2 | 0 | 2 | 0 | 1 |

**Dos de los tres "ceros absolutos" de la auditoría no lo son.** `[D]` `reanchor` tiene 11
`passed` y 2 `fired`; `proyecto_gate` tiene 13 `passed`. La auditoría no los vio porque están
en `agents-template`, fuera de sus 2 campos.

### D3.2 · Clasificación, con la evidencia que la sostiene

| Guard | Clase | Evidencia |
|---|---|---|
| `reanchor` | **sano — estímulo YA observado** | `[D]` 2 `fired` + 11 `passed` en `agents-template` el 2026-08-26. Los 1,643 `precondition_absent` traen todos el mismo motivo: `contrato de tarea inactivo`. El guard funciona; lo que no ocurre es el contrato. Coherente con el experimento del 2026-08-18 ya en el ledger. **Su 0% en la auditoría queda refutado.** |
| `proyecto_gate` | **sano — estímulo YA observado** | `[D]` 13 `passed` en `agents-template`. Los 382 `precondition_absent` dicen `sin_charter`: no hay `PROYECTO.md` en esos árboles — el mismo hueco que la auditoría reporta como `nexus-charter` DORMIDA. **Su 0% queda refutado.** |
| `track_touched` | **sano — estímulo observado** | `[D]` 1 `passed`. Misma precondición compartida (contrato activo). |
| `parte_bug_guard` | **sano — ya disparó** | `[D]` 1 `fired`, con motivo `parte_bug_invalido` — disparó sobre un caso real, no sobre un fixture. |
| `scope_guard` | **NO CLASIFICABLE — el instrumento está ciego** | ver D3.3 |
| `proyecto_sessionstart` · `precompact_dump` · `sessionstart_reinject` | **no concluyente por volumen** | `[D]` 7, 2 y 2 evaluaciones. Con ese N no se clasifica nada. Se declara, no se juzga. |

### D3.3 · `scope_guard` — el hallazgo grave

`[D]` En `agents-template`, el 2026-08-26, **el contrato de tarea estaba activo**: `reanchor`
registró 11 `passed` + 2 `fired`, `proyecto_gate` 13 `passed`, `track_touched` 1 `passed`,
`parte_bug_guard` 1 `fired`. Los cuatro guards dependientes del contrato evaluaron y lo
reportaron. **`scope_guard` no registró un solo evento en ese campo.** No `precondition_absent`:
**cero líneas.**

`[D]` La causa está en el código, y es estructural — `skills/nexus-anclaje/hooks/scope_guard.py`:

```
:54   def out_allow(root=None, motivo="in_scope"):
          if root: _ev(root, "edit_gate", "precondition_absent" if motivo=="sin_contrato"
                                          else "passed", motivo=motivo)
:156      out_allow(root, "sin_contrato")   <- UNICA llamada que pasa `root`
:167      out_allow()   <- Edit/Write sin file_path        | contrato ACTIVO
:175      out_allow()   <- Edit/Write DENTRO de scope      | contrato ACTIVO
:184      out_allow()   <- Bash con bash_write_policy off  | contrato ACTIVO
:191      out_allow()   <- Bash de solo lectura            | contrato ACTIVO
:193      out_allow()   <- fallthrough                     | contrato ACTIVO
```

**Las 5 rutas que corresponden a un contrato activo llaman `out_allow()` sin `root`, y `_ev()`
no se ejecuta.** La rama `"passed"` de la línea 54 es **código muerto: inalcanzable**, porque el
único llamador que pasa `root` también pasa `motivo="sin_contrato"`.

**Consecuencia:** `scope_guard` **es estructuralmente incapaz de registrar que trabajó.** Sus
dos únicos outcomes posibles son `precondition_absent` (sin contrato) y `fired` (deny). Cada
edición permitida bajo contrato activo pasa en silencio, sin dejar rastro.

**Por lo tanto:**
1. Su `0 passed / 1,542 evaluaciones` **no mide al guard: mide al logger.**
2. Su ausencia total de `agents-template` **no es "no le tocaba"** — es que ahí siempre le tocó,
   y ninguna de esas veces se registró.
3. `[D]` La fila de la auditoría *`scope_guard` · 1,489 evaluaciones · 0 actuó · 0% utilidad*
   **no es una afirmación sobre el guard.** Puede haber estado bloqueando correctamente todo el
   tiempo y no habría forma de saberlo.

**Clase.** No entra limpio en las tres de la instrucción. No es *sano-esperando-estímulo* (el
estímulo estuvo y no se ve). No es *mal-ubicado* (está cableado en `PreToolUse` con el matcher
correcto, `Edit|Write|MultiEdit|NotebookEdit|Bash`, junto a los dos guards que sí registraron).
No es *enforcement-fantasma* en el sentido definido —*debería haber disparado y no*— porque **no
se puede saber si disparó**. Es una cuarta clase, y merece nombre propio:

> **INSTRUMENTO-CIEGO** — el guard evalúa, pero su ruta de éxito no registra. El cero es del
> registro, no del comportamiento. Se distingue de `enforcement-fantasma` en que aquel afirma
> algo sobre el guard, y este afirma que **no se puede afirmar nada**.

Es la clase más peligrosa de las cuatro, y por una razón operativa: **un guard así se ve idéntico
a uno muerto**, y la conclusión natural —*lleva 1,542 evaluaciones sin hacer nada, lo apago*— es
la peor acción posible si el guard estaba funcionando. La auditoría estuvo a un paso de
recomendarlo.

`[D]` **No se desactivó, no se recableó, no se corrigió** — la instrucción es explícita. Va al
ledger con `severity: high` y con la corrección propuesta (pasar `root` en las 5 llamadas). La
decisión es del architect.

### D3.4 · Colateral: la instrumentación de skills existió y se perdió

`[D]` De los 4,253 registros totales, **359 no son JSON**. No es corrupción: son **cuatro
formatos anteriores** conviviendo en el mismo archivo append-only.

`[D]` **106 de esas líneas registran invocaciones de skill**, en **13 campos**:

| Skill | Registros | Campos |
|---|---:|---:|
| `nexus-inventory` | 22 | 13 |
| `nexus-extract` | 19 | 10 |
| `nexus-sentinel` | 19 | 7 |
| `nexus-discover` | 11 | 7 |
| `nexus-map` | 11 | 7 |
| `nexus-audit` | 9 | 7 |
| `nexus-prepare` | 8 | 5 |
| `nexus-correct` | 4 | 4 |
| `nexus-registry` | 3 | 2 |

Formatos hallados, todos dentro de `invocations.log`:

```
TSV       2026-07-02T02:57:46Z <TAB> nexus-inventory <TAB> done <TAB> 150 files
prosa     2026-07-06T20:53:04-06:00 nexus-inventory v1.24.0 re_inventory scoped -> 202 files
pipe      2026-06-18T00:00:00Z | nexus-prepare | start | MODO CADENA | parent=prepare-c900
corchete  [2026-05-21T16:56:20Z] nexus-inventory v1.1.0 | project=adv | outcome=done | ...
YAML      cogniqa-clean: 252 lineas de documentos YAML volcados dentro del .log
JSON      el formato actual de evlog.py (hooks)
```

**Esto corrige la conclusión central de la auditoría.** Ella afirma: *"0 de 33 skills están
instrumentadas"* y *"lo único que arreglaría primero: que las skills registren que corrieron"*.
`[D]` La primera es cierta **hoy**. La segunda apunta al lado equivocado del problema:
**9 skills sí registraron, en 13 proyectos, durante meses.** Lo que faltó nunca fue la voluntad
de instrumentar — **faltó un contrato de formato**. Se instrumentó cuatro veces, cada una a su
manera, y el `evlog.py` actual dejó las cuatro ilegibles en el mismo archivo.

`[I]` El riesgo de repetirlo es alto: instrumentar las 33 skills sin fijar y versionar el schema
de `invocations.log` produce el quinto formato. Al ledger como hallazgo; no se arregla acá.

---

## D4 — Prueba 3: ¿alguien consume la salida?

**Método.** `[D]` Los 44 artefactos con `rol != update` salen de `produce:` en `skills.yaml`
(leídos, no recordados). Para cada uno se buscó su ruta o token distintivo en `skills/`,
`hooks/` y `nexus/tools/` (1,390 archivos), **excluyendo a su propio productor**. El resultado
se contrasta contra los `requiere:` declarados.

### D4.1 · Tabla

**CONSUMIDO — 32 artefactos.** Los de mayor tracción:

| Artefacto | Productor | Lectores reales |
|---|---|---|
| `nexus_dir` | `nexus-inventory` | atlas, hooks, las-4, anclaje, audit, bootstrap, … |
| `flows` | `nexus-extract` | hooks, audit, bootstrap, charter, code-review, … |
| `state` | `nexus-inventory` | hooks, anclaje, audit, bootstrap, capture, … |
| `inventory` | `nexus-inventory` | code-review, create-agents, create-skills, discover, map, sentinel, testing |
| `operational_map` | `nexus-map` | hooks, audit, charter, code-review, design, … |
| `coverage_ledger` | `nexus-inventory` | hooks, code-review, entrypoint, prepare, … |
| `audit` | `nexus-audit` | hooks, design, entrypoint, fix, prepare, … |
| `identidad_proyecto` | `nexus-discover` | charter, entrypoint, map, sentinel, … |
| `reconciliation` | `nexus-sentinel` | hooks, correct, entrypoint, extract, **rpe** |
| `fix_log` | `nexus-fix` | correct, debug, **rpe** |
| `validation` | `nexus-validate` | hooks, correct, fix, testing |
| `bugs_md` | `nexus-bugs` | hooks, correct, debug, fix |
| `task_contract` | `nexus-anclaje` | hooks, inventory, prepare, tools |
| `drift` | `nexus-sentinel` | entrypoint, prepare, testing, tools |
| `code_review_report` | `nexus-code-review` | **rpe** *(único lector)* |
| `testing_report` | `nexus-testing` | **rpe** *(único lector)* |
| `design` | `nexus-design` | build |
| `captures` | `nexus-capture` | design, fix |
| `parte_bug` · `parte_exploracion` · `familias` · `metricas_exploracion` | `nexus-explorar` | hooks, tools |
| `proyecto_md` | `nexus-charter` | hooks, prepare |
| `health_report` · `probe_history` | `nexus-health` | tools |
| `decision_log` | `nexus-prepare` | hooks, entrypoint, health |
| `registry` | `nexus-registry` | sentinel, validate, tools |
| `registry_of_projects` | `nexus-inventory` | hooks, entrypoint, health |
| `handoff` | `nexus-anclaje` | hooks, inventory, prepare |
| `claude_md_nexus` | `nexus-prepare` | hooks |
| `bootstrap_refined` | `nexus-refine-hu` | rule-validator |
| `bootstrap_seed` | `nexus-bootstrap` | prepare |
| `validation_gaps` | `nexus-validate` | fix, prepare |
| `skills_de_proyecto` | `nexus-create-skills` | hooks, anclaje, bugs, health |

**SOLO-ESCRITO — 7 artefactos. Nadie los lee.**

| Artefacto | Productor | Lectura |
|---|---|---|
| `structural_debts` | `nexus-fix` | `[D]` Productor real desde 2026-08-18. **Ninguna skill lo lee.** El caso más nítido: se escribe deuda estructural que ningún consumidor consulta. |
| `quality_history` | `nexus-code-review` | `[D]` Serie histórica de calidad que nadie compara contra nada. |
| `build_log` | `nexus-build` | `[D]` 8 registros en disco, 0 lectores. |
| `atlas_docs` | `atlas` | `[D]` Por diseño: `atlas` documenta repos **sin** NEXUS, y ahí no hay quién lea. Solo-escrito legítimo. |
| `agentes_de_proyecto` | `nexus-create-agents` | `[I]` Lo consume el runtime de Claude Code, no una skill. No es papelería. |
| `impact_report` | `nexus-impact` | `[D]` Coherente con 0 usos. Se retira. |
| `remediation_plan` | `nexus-rpe` | `[D]` Ver D4.2. |

**NO-DETERMINABLE — 2**, y el motivo es el mismo en los dos: **el contrato dice `efimero`**, así
que no hay ruta que buscar. `vista_trace` (`nexus-trace`) y `working_tree_changes`
(`nexus-correct`, `nexus-build`, `las-4`). No se puede afirmar consumo ni ausencia de consumo.

### D4.2 · Declarado vs. real — las divergencias

`[D]` **`bootstrap_validated`**: `skills.yaml` lo declara requerido por `nexus-bootstrap`, y el
grep por ruta no encuentra lector. **No es un hueco:** `nexus-bootstrap:35` lo consume **por
referencia de ID** (`validated_set_ref: VSET-...`), no por ruta. Es consumo real que el método
de la Prueba 3 no puede ver. **Límite declarado del instrumento**, no hallazgo.

`[D]` **`remediation_plan`**: 0 lectores por ruta. Su consumo declarado es el bloque *"¿QUÉ
SIGUE?"* de `nexus-rpe` derivando a `/nexus-fix` **por nombre**. Mismo límite: el acoplamiento
por invocación (H-12) es invisible a este método.

> **Lo que la Prueba 3 mide y lo que no.** Mide consumo **por ruta de artefacto**. No ve consumo
> por ID ni por invocación nominal. `[D]` H-12 documenta que el acoplamiento por invocación es
> dominante en NEXUS (14 skills con `requires:[nexus-X]` + bloques *"¿QUÉ SIGUE?"* en ~30). Por
> lo tanto **la columna solo-escrito es un piso, no un veredicto**: 2 de los 7 tienen consumo
> real invisible al método. Los otros 5 se sostienen.

### D4.3 · Lista de poda — candidatos. **Nada se retira acá.**

Por orden de fuerza de la evidencia:

1. **`structural_debts`** (`nexus-fix`) — `[D]` escrito desde 2026-08-18, 0 lectores por ruta,
   0 por nombre. Sin consumidor declarado ni real.
2. **`quality_history`** (`nexus-code-review`) — `[D]` 0 lectores, 0 declarados.
3. **`build_log`** (`nexus-build`) — `[D]` 8 archivos, 0 lectores, 0 declarados.
4. `impact_report` — se va con el retiro de su productora.
5. `remediation_plan` — **condicionado a la decisión sobre `nexus-rpe`.**

**No van a la lista** (solo-escritos legítimos, con su razón): `atlas_docs` (no hay NEXUS del
otro lado, por diseño) y `agentes_de_proyecto` (lo consume el runtime).

### D4.4 · La consecuencia cruzada, otra vez

`[D]` `nexus-rpe` es el **único lector** de `code_review_report` y `testing_report`.
**Retirarla mueve 2 artefactos de consumido a solo-escrito.** Es la cuarta evidencia
independiente en contra de su retiro, y aparece de una medición que no se hizo para eso.

---

## 5. Estado de cierre

| Ítem | Estado |
|---|---|
| D1 · `nexus-impact`, `nexus-trace` retiradas en `skills.yaml` | **hecho** |
| D1 · `nexus-rpe` | **NO ejecutado** — premisa refutada, decisión del architect |
| D1.3 · 21 referencias en 9 archivos | **listadas**, 3 con propuesta, ninguna tocada |
| D2a · diff `las-4` ~ `nexus-debug` | **medido**, 2 defectos reales aislados, propuesta escrita |
| D2b · re-audit `fix` ~ `prepare` | **corrido**, 0 solapamiento en 80 invocaciones, propuesta escrita |
| D2 · ediciones | **cero** — verificado por `git status` |
| D3 · clasificación de guards | **hecha**, 2 ceros refutados, 1 clase nueva |
| D3 · desactivaciones o recableos | **cero** |
| D4 · Prueba 3 | **corrida** — 32 consumidos · 7 solo-escritos · 2 no-determinables |
| D4 · retiros | **cero** |

### Las seis decisiones — tomadas el 2026-08-26, y qué se ejecutó

| # | Decisión del architect | Estado |
|---|---|---|
| 1 | **`nexus-rpe` se mantiene.** B3 sigue vigente y la premisa de la instrucción estaba mal. Lo único abierto es el umbral de invocación | **ejecutado** — skill intacta; `USO-006` recibe la decisión, la acción agendada (disparo: segunda corrida con evidencia; nada sobre n=1) y la lección |
| 2 | **`las-4` ~ `nexus-debug`: núcleo extraído** a fuente canónica única; periferias con su razón. Los 2 defectos de debug se corrigen en la misma entrega, con contenido no confiable como prioritario | **ejecutado** — nace `nexus/GUIA-DEPURACION.md`; `las-4` 453→441 líneas, `nexus-debug` 382→397 (crece porque **gana** la cláusula que no tenía); `framework_coupling` **B35**; solape S2 resuelto en las dos filas |
| 3 | **`fix` ~ `prepare`: statu quo** con la resolución escrita | **ejecutado** — `skills.yaml:205` y `:229` con la frontera medida |
| 4 | **`scope_guard`: corrección autorizada** (`root` en las 5 llamadas), excepción explícita a la moratoria, con verificación de vida | **ejecutado y verificado** — ver abajo, y ver la amplificación |
| 5 | **Las 3 referencias: ejecutar las tres.** `gen_skill_diagram.py` es la más importante | **ejecutado** — entrypoint y sentinel invertidos; el generador parametrizado desde `skills.yaml`, con un segundo defecto cerrado en el camino (`USO-008`) |
| 6 | **Poda: NO se ejecuta.** Antes, chequeo de consumo nominal | **ejecutado el chequeo, cero retiros** — los tres siguen en cero también por vía nominal |

**Y la medición pedida (`USO-009`).** `[D]` **2 de 24 sesiones de trabajo real anclan contrato:
8.3%**, estable ante el umbral de sesionización (6.7% / 8.3% / 7.1%). Las dos ancladas son del
mismo día y el mismo campo, con forma de experimento. Entre las 22 no ancladas hay sesiones de
**424, 285, 149 y 107 minutos** con 891, 809, 806 y 318 eventos — las más largas del corpus, que
son exactamente para las que existe la disciplina. **El problema no es de diseño de guards.**

**`USO-004` queda como precondición dura:** ninguna instrumentación de skills antes de fijar y
versionar el schema de `invocations.log`. Primero el contrato de formato, después instrumentar, y
solo a las sobrevivientes del examen.

### Cierre — todo lo que la ejecución destapó, ejecutado

Los tres puntos que quedaron abiertos tras la primera pasada volvieron con decisión y están
cerrados. **Nada espera al architect.**

**1 · `scope_guard` completo.** `[D]` Se corrigieron los 4 call sites de `out_deny` que omitían
`root` (eran 4, no 5: `L151` sí lo pasaba — corrección de un número propio), y **los dos bypass
de reparación de contrato dejaron de ser silencio**: emiten `fired` con motivo propio, vía un
mapa `OUTCOME` por motivo, que es el idioma del gemelo ya corregido. Un bypass es `fired` y no
`passed` porque el guard **actuó**: reconoció un contrato inutilizable y abrió una escotilla, y
eso tiene que caer en el conteo de disparos. **13 de 14 salidas registran.** La única muda es
`L131` (stdin ilegible: sin `cwd` no hay root), declarada en el código.

**Verificación de vida por outcome** — tres corridas, una por cada cosa que el guard puede
decir: 3 `fired` reales bajo contrato activo (fuera de `scope_in`, dentro de `scope_out`, Bash
con escritura), y los dos bypass emitiendo con contrato corrupto y con dominio inválido. B33
verde.

> `[D]` **W4 va a seguir diciendo *"disparo 0"* un tiempo, y es correcto.** El fix no crea
> eventos retroactivos y el log histórico solo tiene `precondition_absent`. Dejó de ser cierto
> **por construcción** —que era el defecto— pero la línea no se moverá hasta que una sesión real
> ancle contrato, y §D3.5 mide que eso ocurre en el 8.3% de las sesiones. Queda escrito para que
> nadie lea esa línea como que el fix no funcionó.

**2 · Las dos entradas de `framework_coupling`.** **B1** deja de nombrar `impact, trace` y pasa a
usar ids completos con prefijo, con la razón escrita en la propia fila. **B19** gana la exigencia
que faltaba: *instrumentar significa que la **ruta de éxito** registre*, con verificación de vida
**por outcome** y con las escotillas emitiendo `fired` con motivo propio.

**3 · La poda, ejecutada.** Los tres se retiran por el mismo mecanismo de contracción que las
skills. Lo que hay que leer de cada uno:

| Artefacto | Qué pasa con lo que producía |
|---|---|
| `quality_history` | **Nada se pierde.** El score vigente vive en `_state.yaml#code_quality` y la serie histórica en `code_review_reports/`, que sí tiene lector |
| `structural_debts` | La **clasificación** de mejoras adyacentes se conserva; lo que se retira es la persistencia. La rama `deuda estructural` ahora se nombra en la Tarjeta de Skill y muere ahí. **Declarado como hueco, no como consecuencia deseada:** que la deuda estructural no tenga consumidor es un defecto de diseño |
| `build_log` | **`nexus-build` queda sin artefacto durable.** Nada operativo se rompe —el halt `already_built` se decide leyendo el código— pero **el enlace auditable DESIGN → construido desaparece y nada lo reemplaza.** Lo barato para recuperarlo no es reabrir el archivo sino un campo `built_at` en el propio DESIGN, que ya tiene lector |

`framework_invariants.yaml` **no se tocó** a propósito: nombra `structural_debts` en la lista de
lo que **se versiona**, y un artefacto retirado que ya existe en disco de proyectos viejos debe
seguir viajando en git.

**4 · `USO-009` sube a hallazgo estructural,** con el enunciado firmado:

> **El enforcement de NEXUS es estructuralmente sano y prácticamente inerte.** No porque los
> guards fallen —se verificó uno por uno que evalúan, discriminan y bloquean cuando les toca—
> sino porque su precondición es un **acto explícito que casi no ocurre**, y menos aún en las
> sesiones donde más haría falta.

`[D]` **La medición complementaria no mueve la decisión:** 1 de 13 sesiones que editan ancla
contrato (**7.7%**), contra 8.3% sobre las 24. Los dos denominadores dan el mismo ~8%, así que la
elección entre *"toda sesión"* y *"toda sesión que edite"* no se resuelve con este dato.

Y el discriminador tuvo que aplicarse a sí mismo la doctrina de §D1.3: su primera corrida decía
que las dos sesiones más largas del corpus **no habían editado**, y era falso — los hooks de
matcher solo-edición se cablearon en fechas distintas por campo, así que antes de esas fechas la
respuesta correcta es `indeterminado`. Re-particionado con la ventana declarada: **9
indeterminadas · 13 editaron · 2 no**. Lo que queda firme: de las cuatro sesiones más largas, dos
son indeterminadas y las otras dos **editaron y no anclaron** — y son las de `.claude` que
produjeron esta misma entrega.

**5 · Doctrina nueva: todo detector declara el universo que cubre.** Cuatro instancias `[D]` en
cuatro capas —el grep del registry, W4 por string, el barrido sin alias, `signature()` ciego al
manifiesto—, y cuatro es doctrina, no anécdota. Escrita en `framework_coupling.md` con la tabla
y la regla: **todo detector declara en su docstring qué universo cubre su entrada y cuál queda
fuera, en dos frases, y sin la segunda no vale.** El corolario que la separa de INSTRUMENTO-CIEGO:
aquella es un sensor que **no puede reportar** y calla; esta es uno que **reporta bien sobre el
universo equivocado** y afirma — y una afirmación cierra la investigación que un silencio habría
abierto.

---

## Entrega completa

`[D]` Los seis puntos de §5 están **decididos y ejecutados**. Los tres hallazgos que la ejecución
destapó están **cerrados**. **Nada de este documento espera al architect.**

Lo que queda vivo no es de esta entrega. **Vive en un solo lugar** — `audit_ledger.yaml#vivos_con_gatillo` — para que no se pierda entre sesiones, y con una regla dura: **ninguno se ejecuta por iniciativa; cada uno espera su gatillo.** El resumen:

| Qué | Dónde vive | Disparo |
|---|---|---|
| `nexus-rpe`, umbral de invocación | `USO-006` | una segunda corrida con evidencia |
| `USO-004`, contrato de formato de `invocations.log` | `USO-004` | **precondición dura** de toda instrumentación |
| `USO-009`, default de anclaje | `USO-009` | decisión del architect, con el número enfrente |
| `structural_debts` sin consumidor | `USO-007` | si merece uno, el artefacto se reabre **con lector** |
| enlace DESIGN → construido | `USO-007` | si se quiere de vuelta, campo en el DESIGN |

Y lo que está **congelado por la moratoria** —la cosecha que espera— también quedó registrado en `audit_ledger.yaml#congelado_por_moratoria`: **ADV Fase 1** (gate en sombra), el **prompt unificado a label** y la **cola de bugs de adv** por el ciclo integrado. El examen de capacidad es lo último de infraestructura antes de las tres. Acercarse a cualquiera de ellas por iniciativa es violación de la moratoria, no diligencia: la regla escrita es **detenerse y preguntar**.


### Lo que esta entrega no puede responder

- **Si `scope_guard` alguna vez bloqueó algo.** Hasta que registre, no hay forma.
- **Si `nexus-impact` y `nexus-trace` sirvieron alguna vez.** Sus artefactos son efímeros: el
  retiro descansa en 0 usos escritos, no en 0 valor. La condición de reapertura existe por esto.
- **Cuántas veces corrió cada skill.** Sigue abierto — pero ahora se sabe que el problema es de
  contrato de formato, no de ausencia de instrumentación.
- **Consumo por invocación nominal.** La Prueba 3 no lo ve, y en NEXUS es el modo dominante.
