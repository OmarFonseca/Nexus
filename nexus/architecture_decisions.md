# NEXUS — Architecture Decision Record

```yaml
doc: architecture_decisions
nexus_core_version: 1.25.0
```

> Registro de las decisiones arquitectónicas del framework NEXUS. Cada ADR documenta
> el *porqué* de una decisión — para que su evolución futura no la deshaga sin entender
> qué resolvía. Formato: contexto · decisión · razón · consecuencias.

---

## ADR-001 — NEXUS es un reset conceptual de AEGIS, no una v4

**Contexto.** AEGIS v3.1.0 funcionaba, pero su modo de fallo de fondo era epistemológico:
permitía comprender flujos aislados en profundidad antes de tener el mapa global del
sistema. El conocimiento crecía más rápido que la comprensión real → falsa sensación de
comprensión.

**Decisión.** NEXUS no es AEGIS pulido. Es un reset del center-of-gravity: el mapa
operacional global es el artefacto primario; la comprensión profunda se prioriza con el
mapa, no antes.

**Razón.** Pulir AEGIS habría heredado el orden de pipeline defectuoso. El problema no
era la calidad del análisis — era el orden.

**Consecuencias.** AEGIS se archiva. NEXUS hereda los principios validados (HVP,
evidence-as-impact-graph, ledger, anti-acreción) pero reordena el pipeline.

---

## ADR-002 — Capa MAP nueva, entre Inventario y Extracción

**Contexto.** AEGIS tenía INVENTORY (qué existe) y EXTRACT (cómo funciona un flujo),
pero ninguna skill construía la topología operacional global.

**Decisión.** `nexus-map` — skill nueva que construye el esqueleto operacional
(comandos, caminos, plugins, handlers, validators, loops, orphans, criticidad) ANTES de
cualquier extracción profunda.

**Razón.** Es la respuesta estructural directa al modo de fallo de ADR-001.

**Consecuencias.** Dimensión nueva `operational_skeleton` en el coverage. EXTRACT
bloqueado hasta `operational_skeleton ≥ 0.85` (NEXUS-INV-002).

---

## ADR-003 — Fusión doctor + probe en nexus-health

**Contexto.** AEGIS tenía 2 skills meta: doctor (salud del framework) y probe
(universalidad cross-stack). Ambas read-only, ambas validan el framework.

**Decisión.** Una sola skill `nexus-health` con 2 modos: `local` y `cross_project`.

**Razón.** Test de irreducibilidad — eran la misma función con distinto target. La
única diferencia era qué inspeccionan, no qué hacen.

**Consecuencias.** −1 skill sin pérdida funcional.

---

## ADR-004 — Reducción de 13 skills (AEGIS) a 10 (NEXUS)

**Contexto.** AEGIS llegó a 13 skills incluyendo un alias y un stub deprecado.

**Decisión.** NEXUS = 10 skills. `bootstrap` absorbido en `inventory`; `doctor`+`probe`
fusionados (ADR-003); alias y stub eliminados; `map` agregada (ADR-002).

**Razón.** Cada skill existe solo si responde una pregunta irreducible que ninguna otra
responde. Bootstrap (un `mkdir`) no calificaba.

**Consecuencias.** Menos superficie operacional, sin pérdida de función.

---

## ADR-005 — REGISTRY dormant por default

**Contexto.** AEGIS tenía REGISTRY activa por default; congelaba reglas como parte del
flujo normal.

**Decisión.** `nexus-registry` nace `dormant`. Solo corre con `--activate` explícito,
y antes ejecuta un readiness check.

**Razón.** Congelar reglas antes de comprender el sistema es la abstracción prematura
que contribuyó al modo de fallo de ADR-001. El dormant default es un invariante
doctrinario: solo el architect que dice `--activate` afirma tener comprensión suficiente.

**Consecuencias.** NEXUS v1.0.0 puede operar con REGISTRY apagada sin código muerto.

---

## ADR-006 — Los 5 mecanismos de Chain Integrity

**Contexto.** En AEGIS, una skill se reportaba `done` a sí misma; la siguiente skill
confiaba. Un bug en una skill se propagaba silencioso.

**Decisión.** 5 mecanismos (CORE §11): handoff verification (PREPARE re-verifica el
output), objective_check (verificación independiente del objetivo), estado `incomplete`
(parcial no es `done`), halt recovery formalizado, retry policy acotada.

**Razón.** "Una skill cumplió" no puede ser auto-reportado. La integridad de la cadena
requiere verificación por un tercero (PREPARE).

**Consecuencias.** 4 estados de pipeline nuevos (`incomplete`, `done_corrupted`,
`skipped`, `permanently_blocked`). Cada SKILL.md declara `objective_check`.

---

## ADR-007 — Comprensión Exhaustiva (NEXUS-PRINCIPLE-001)

**Contexto.** AEGIS aceptaba terminación con cobertura parcial como resultado final
(`coverage: 0.78 → done`).

**Decisión.** Las skills de análisis cubren el 100% de su scope o terminan `incomplete`
con gap declarado. Exhaustivo en cobertura, no en confianza.

**Razón.** La cobertura parcial silenciosa es indistinguible de la comprensión completa
a los ojos del architect — reintroduce la falsa sensación de comprensión.

**Consecuencias.** Cada skill declara `exhaustiveness_threshold`. `pending_completion`
hace visible todo gap.

---

## ADR-008 — Los 6 gaps operacionales (concurrencia, secrets, recovery, polyglot, migración, logging)

**Contexto.** Revisión crítica pre-implementación detectó 6 modos de fallo operacionales
no cubiertos.

**Decisión.** Integrar los 6: lock de concurrencia (§13), NEXUS-INV-005 confidencialidad
(§14), `_state.yaml.backup` recovery (§17), polyglot policy (§20), migration protocol
(§19), `invocations.log` (§5).

**Razón.** Ninguno agrega capacidad cognitiva — todos cierran modos de fallo que harían
a NEXUS fallar mal en casos edge. Sin ellos NEXUS funciona la mayor parte del tiempo y
falla catastróficamente en los bordes.

**Consecuencias.** NEXUS-INV-005 agregado (5 invariantes en total).

---

## ADR-009 — FORGE diferida

**Contexto.** AEGIS tenía FORGE (propuestas de refactor) como contrato no construido.

**Decisión.** NEXUS no incluye FORGE en v1.x. Diferida hasta que MAP esté validado en
múltiples proyectos.

**Razón.** La directiva del proyecto prohíbe FORGE hasta tener el mapa operacional
estable. Proponer refactors sin mapa global repite el error de actuar antes de comprender.

**Consecuencias.** AUDIT detecta problemas pero no propone soluciones en v1.0.0.

---

## ADR-010 — ENTRYPOINT map-centric, no menú de skills

**Contexto.** AEGIS ENTRYPOINT mostraba un menú de 10 skills. El sistema se sentía como
una colección de herramientas.

**Decisión.** `nexus-entrypoint` muestra un dashboard map-centric: el conocimiento
(mapa, coverage, estado) es la cara; las acciones son contextuales al estado.

**Razón.** El vision document pide que NEXUS se sienta como "un sistema vivo de
conocimiento", no como una colección de skills. La cara del sistema define la cultura
de uso.

**Consecuencias.** ROUTE deriva acciones del estado, no de un menú fijo.

---

## ADR-011 — Universalidad: el Modelo Operacional Universal + Stack Profiles (v1.1.0)

**Contexto.** NEXUS v1.0.0 declaraba scope "Python + FastAPI/Flask" en cada skill. La
validación `cross_project` contra CogniQA (Node/Express) y la validación conceptual
contra Go/Java/C# revelaron que la *arquitectura* de NEXUS era universal, pero la *capa
de detección* de `inventory` y `discover` estaba acoplada al stack piloto: reglas como
`@app.get(` o `__init__.py` son invisibles ante otro lenguaje. La directiva del architect
fue explícita: NEXUS debe trabajar sobre cualquier lenguaje/framework.

**Decisión.** v1.1.0 introduce dos piezas. (1) El **Modelo Operacional Universal** (CORE
§1.1): el vocabulario cerrado de conceptos — punto de entrada, handler, validación,
estado, salida, flujo — sobre el que NEXUS razona; el núcleo nunca razona en términos de
"Python". (2) Los **Stack Profiles** (CORE §20): adaptadores declarativos que traducen la
sintaxis de un stack hacia el UOM. `NEXUS-INV-006` sella la regla: ninguna skill
hardcodea patrones de detección de un lenguaje. `inventory`/`discover` pasan a
profile-driven; un stack sin perfil degrada a comprensión cognitiva (CORE §20.5), no
hace `halt`.

**Razón.** Construir "lógica para Python, después para Java, después para Node" escala
O(stacks) y es el modo de fallo de la acreción (ADR-001) un nivel más arriba —
exactamente lo que NEXUS combate. Un vocabulario conceptual cerrado + adaptadores
delgados mantiene el núcleo constante: agregar un stack es agregar un archivo de perfil,
nunca tocar el núcleo. Esa es la condición de victoria, falsable.

**Consecuencias.** CORE gana §1.1 (UOM) y §1.2 (frontera núcleo/adaptador); §20 se
reescribe de "Polyglot Policy" a "Stack Profiles & Polyglot Policy". `NEXUS-INV-006`
agregado (6 invariantes en total). Contrato nuevo `stack_profile.contract.md` + registry
`stack_profiles/` (perfiles `python-fastapi`, `python-flask`, `node-express`).
`error_raise`→`error_signal` y `command_kind` gana `ui_interaction` (hallazgos de la
validación conceptual). Bump MINOR a v1.1.0 — aditivo, backward-compatible.

---

## ADR-013 — Ciclo cerrado de corrección: la Capa K que actúa (v1.3.0)

**Contexto.** La Capa K razonaba sobre la correctitud del conocimiento pero se detenía
en un *prompt*: CORRECT generaba instrucciones que el architect aplicaba en otra
herramienta. El conocimiento arquitectónico de NEXUS no se usaba para *actuar* — se
entregaba a un agente genérico que llega al repo a ciegas. El architect pidió cerrar el
ciclo: petición en lenguaje natural → trazado → corrección aplicada y validada, por NEXUS.

**Decisión.** v1.3.0 introduce el **ciclo cerrado para `defecto`**. (1) Un flujo nuevo,
`MODO RESOLUCIÓN`, ejecutado por FIX y definido en su SKILL.md (como MODO CADENA vive en
PREPARE): intake conversacional → clasificación binaria `defecto`/`cambio` → trazado →
confirmación → acción. (2) CORRECT gana el modo `apply`: además del `prompt`, escribe el
cambio él mismo — gate `[p]/[a]`, preview del diff antes de escribir, solo working tree
sin commit ni push, validación P.3, revert en fallo. (3) Sin skill nueva — se adecúan
FIX y CORRECT. Validada por los 4 métodos; detalle completo en
`ADR-013_ciclo_cerrado_correccion.md`.

**Razón.** El que mejor entiende el sistema debe ser el que lo modifica; entregar un
prompt a un agente genérico tira a la basura el conocimiento arquitectónico. El rigor no
se pierde — se vuelve la baranda: doble consentimiento (canal + preview), working-tree
only, gate de validación, revert limpio por git. Sin skill #15 — `MODO RESOLUCIÓN` como
flujo de un ejecutor existente es el patrón ya probado de PREPARE/CADENA.

**Consecuencias.** CORE: §6.4 gana `resolution`; §7.1 gana `executes` y la forma
`code_modification`; §11 revisado (la Capa K puede recorrer `MODO RESOLUCIÓN` — opt-in,
fuera de la cadena PREPARE); §16.2 actualizado; §21.2 gana `request_kind` y
`delivery_mode`. `error_templates.yaml` gana 3 halts. Bump MINOR a v1.3.0 — aditivo,
backward-compatible. Faseado: el ciclo para `cambio`/mejora → **implementado en ADR-014
(v1.20.0)**; la inferencia de `project_conventions` por DISCOVER; la vista Mermaid de ENTRYPOINT.

---

## ADR-014 — Ciclo de `cambio`: MODO CONSTRUCCIÓN (design → build) (v1.20.0)

**Contexto.** ADR-013 cerró el ciclo para `defecto` (reparar lo que existe y está mal), pero
dejó explícitamente **fuera de alcance el `cambio`** (construir lo que no existe). FIX clasifica
el intake en `defecto`/`cambio` y ante un `cambio` hacía halt `out_of_scope_cambio` — un callejón
sin salida. El conocimiento curado de NEXUS (flows, BRs, audit) no se usaba para diseñar ni
construir funciones nuevas; el architect salía del framework para eso.

**Decisión.** v1.20.0 introduce **MODO CONSTRUCCIÓN** con dos skills nuevas de la Capa K:
- **`nexus-design`** (planner) — planea/verifica una función nueva **anclada en el modelo**:
  construye un andamiaje desde flows + BR/AC/TC/INV reales del registry + findings de audit
  ANTES de leer código crudo; expresa reuso/conflicto por flow-slug e ID real (regla
  anti-fabricación: ningún ID inventado); las BRs son hipótesis a confrontar contra el código
  (M2). Produce un **DESIGN** (documento `.md` aprobable). NO escribe código.
- **`nexus-build`** (executor) — construye la función (`cambio`) **desde un DESIGN aprobado**,
  working-tree only. Re-verifica el plan campo-por-campo contra el código (B2/M3) antes de
  construir; halt si el código refuta el plan. Es la contraparte de FIX: FIX repara `defecto`,
  BUILD construye `cambio`. Segundo escritor de código productivo junto a CORRECT (apply),
  bajo las mismas barandas (§11).

FIX rutea: `defecto` → MODO RESOLUCIÓN (ADR-013); `cambio` → MODO CONSTRUCCIÓN (design→build).

**Razón.** El que mejor entiende el sistema debe diseñar y construir lo nuevo dentro de él —
no en un vacío. El valor de design sobre un proyecto preparado es ANCLAR en el conocimiento
curado (defecto empírico observado: una corrida citó 0/236 BRs y fabricó IDs); por eso el
andamiaje es obligatorio y hay self-check de anclaje (§2.6). El rigor de ADR-013 se hereda:
working-tree only, gate del architect, dentro del scope sellado, revert limpio.

**Consecuencias.** CORE: §1 (Capa K = 10 skills); §3 + §11 (BUILD autorizada a escribir
working-tree + MODO CONSTRUCCIÓN); §5 (`designs/` + `builds/`, 20 SKILL.md); §16.1/§16.2 (filas
design/build); §24.1/§24.3 (routing función nueva); §2.5 (Phase C condicional en design/build).
FIX R.1b rutea `cambio` → design→build. HEALTH gana el check `core_skills_inventory_consistent`
(CORE §5/§16.2 ↔ skills instaladas — cierra el blind spot que dejó instalar 2 skills sin que
CORE lo supiera). Bump MINOR a v1.20.0 — aditivo, backward-compatible. Detalle empírico del
anclaje y el formato `.md` en `_decision_log.yaml` (DESIGN-ANCHORING-AND-MD).

---

## ADR-015 — Política de acciones destructivas: propose-only y commit gated (v1.4.0)

**Contexto.** NEXUS podía ejecutar acciones destructivas o de git de forma autónoma.
ADR-013 ya estableció el principio correcto en CORRECT (`no_commit`/`no_push`, preview
antes de escribir), pero ese principio vivía en una sola skill. Tras dos episodios de
pérdida de datos durante el desarrollo del framework, el architect pidió elevarlo a
política de todo NEXUS.

**Decisión.** Dos reglas, elevadas a política framework-wide y verificadas por
`NEXUS-INV-007`. Regla 1 — borrado propose-only: NEXUS no borra nada por cuenta
propia; cuando concluye que algo debe eliminarse, emite una propuesta
`{objetivo, tipo, razón, consecuencia_si_se_conserva}` y espera autorización. Regla 2 —
commit gated, push prohibido: antes de cualquier commit NEXUS abre el gate
`[n] NEXUS commitea / [y] el architect lo hace`; push es prohibición absoluta, sin gate.
Se crea además `RULES.md` como documento normativo de primer nivel donde viven las
reglas operativas que todas las skills cumplen.

**Razón.** No es desconfianza en ninguna skill: es cerrar, de raíz, una clase entera
de fallos. La historia del framework valida la necesidad. ADR-013 ya probó el patrón
en CORRECT — ADR-015 generaliza lo validado. El gate de commit informa sin bloquear
(commitear es reversible); la prohibición de push protege el historial compartido.

**Consecuencias.** CORE §18.1 nuevo (contrato); `NEXUS-INV-007` nuevo; `RULES.md`
nuevo (R-10 · R-11); `error_templates.yaml` gana `deletion_without_authorization`;
`_state.yaml` gana sección `deletion_proposals`; §7/§7.1 `scope_limits` gana campos
obligatorios `deletion` y `git_actions`; §21.2 gana enums `commit_actor` y
`deletion_proposal_status`; las 14 SKILL.md declaran los nuevos `scope_limits`. Bump
MINOR 1.3.0 → 1.4.0 — aditivo, backward-compatible, sin migración. Documento completo:
`ADR-015_acciones_destructivas.md` (en directorio de proyecto, fuente normativa).

---

## ADR-016 — Vista de grafo del operational_map: Mermaid inline vía nexus-entrypoint (v1.5.0)

**Problema.** El `operational_map` existe como YAML con flows, handlers, plugins y
criticality_ranking. La única vista disponible era un snapshot ASCII de top críticos en
la Tarjeta de ENTRYPOINT. No había forma de ver dependencias entre componentes ni de
responder proactivamente "¿qué se rompe si toco X?" antes de un cambio.

**Decisión.** Extender `nexus-entrypoint` (no crear skill nueva) con `view=graph`:
genera un grafo Mermaid `flowchart TD` filtrado por criticality {critical, high}, emitido
inline en el output. Tanda 2: `--impact=<node_id>` expone el `impact_set` como texto +
subgraph de 1 nivel (máx 10 nodos). Archivo `.nexus/operational_map.mmd` es Tanda 3+
con contrato-change explícito. Cinco decisiones de diseño pasadas por los 4 métodos
(divide y vencerás · abogado del diablo · seis sombreros · teoría de la hipótesis).

El abogado del diablo atacó: (a) ¿el grafo añade valor real sobre el ASCII? — Sí:
dependencias entre flows no visibles en lista; (b) ¿la vista interactiva justifica
complejidad? — No se implementa interactivo; Mermaid estático cubre el 80% del valor;
(c) ¿escala a 100+ flows? — filtro de criticality mantiene ~20-30 nodos siempre legibles.

**Razón.** NEXUS ya tenía los datos; le faltaba la forma. Extensión de ENTRYPOINT es
la opción modesta: 196 → 223 líneas (< umbral de 400). Crear `nexus-graph` hubiera
requerido ~150 líneas de overhead de contrato para ~80 de lógica. El inline-only de
Tanda 1 preserva el invariant `no_writes_except_tracking_metadata` sin contrato-change
prematuro.

**Consecuencias.** `nexus-entrypoint` gana 3 inputs (`impact`, `threshold`, `all_flows`),
1 exit_gate, 1 objective_check rule, Fases 2.5 y 2.6. Contrato de `--impact` declarado
en Fase 1, implementado en Tanda 2. Archivo `.mmd` diferido a Tanda 3+ con contrato-change.
Bump MINOR 1.4.0 → 1.5.0 al completar Tanda 1 + Tanda 2.

---

## ADR-017 — nexus-code-review: revisión técnica adversarial como Capa K (v1.15.0)

**Problema.** NEXUS tenía cobertura de seguridad post-cambio (nexus-testing) y de
coherencia del modelo de conocimiento (nexus-audit), pero ninguna skill respondía
"¿está bien escrito este código?" — calidad estructural, deuda técnica, SOLID, OOP
risks, código muerto, duplicación, complejidad. Código que funciona no implica código
correcto; código correcto no implica código mantenible.

**Decisión.** Nueva skill `nexus-code-review` en Capa K con 12 fases de análisis
adversarial. Cuatro decisiones de diseño validadas por los 4 métodos:

1. **Capa K, no pipeline.** El análisis de 12 fases sobre un codebase completo es
   costoso para correr en cada ciclo PREPARE. El enforcement es via §24, igual que
   nexus-testing. El architect lo dispara cuando lo necesita.

2. **Distinción explícita con nexus-testing.** nexus-testing Fase 6 analiza archivos
   *modificados en el diff* para detectar regresiones arquitectónicas reactivas. Code-review
   analiza el scope configurado proactivamente. Los tipos de hallazgo se solapan; el
   scope y el timing no. Ambas son necesarias: testing dice "¿rompió algo?";
   code-review dice "¿está bien escrito?". No hay overlap funcional.

3. **OOP como risk detector, no compliance checker.** La regla no es "siempre usar
   clases". Es: cuando existe estado mutable o comportamiento relacionado sin proteger,
   hay un riesgo concreto. La Fase 4 detecta: estado mutable expuesto, modelo anémico,
   polimorfismo faltante (switch en tipo), constructores God, herencia >3 niveles.
   No genera falsos positivos en código funcional o utilidades sin estado.

4. **Output prioritization anti-ruido.** Un codebase real puede generar 50+ hallazgos.
   `max_findings` (default 15 en full, 5 en quick) + ordenamiento por
   `severity_weight × confidence_weight` emite los más críticos al architect.
   El reporte completo vive en `.nexus/code_review_reports/`. CRITICAL nunca se silencia.

**Razón.** La pregunta es irreducible: nexus-audit revisa el *modelo* (BRs, flows),
nexus-testing revisa *seguridad post-cambio*. Ninguna responde "¿tiene deuda técnica
este código?". Los `fix_packages` con `before/after` y `target_skill` cierran el ciclo:
code-review encuentra, fix/correct corrige, testing verifica. Sin code-review ese ciclo
no tiene punto de entrada.

**Consecuencias.** `nexus-code-review` suma como skill 17 (7 de Capa K). CORE §5 gana
`code_review_reports/` y `quality_history/`. §6.4 `_state.yaml` gana `code_quality`.
§16.2 actualizado. §24.1/§24.2/§24.3 actualizados. `quality_history/<YYYY-MM-DD>_quality.yaml`
es el análogo de `drift_history/<YYYY-MM-DD>_debt.yaml` para deuda técnica de código.
ENTRYPOINT muestra `code_quality_score` + trend + stale detection. Bump MINOR 1.14.0 → 1.15.0.

---

## ADR-018 — nexus-rpe: planificación de remediación via Fix Dependency Graph (v1.16.0)

**Problema.** Con 8+ hallazgos (code review + reconciliaciones), la ordenación por
severidad genera retrabajo: aplicar un fix CRITICAL puede invalidar 3 fixes HIGH
ejecutados en paralelo; refactorizar antes de resolver un security issue embebido duplica
el trabajo. Ninguna skill NEXUS respondía "¿en qué orden ejecutar los fixes para que
ninguno invalide el trabajo del otro?".

**Decisión.** Nueva skill `nexus-rpe` en Capa K. Construye un Fix Dependency Graph (FDG)
— DAG donde los nodos son fixes y las aristas representan precedencias — y produce un
plan topológicamente ordenado con Critical Path explícito. Cuatro decisiones de diseño
validadas por los 4 métodos (divide y vencerás · abogado del diablo · seis sombreros ·
teoría de la hipótesis), score inicial 7/10, mejoras aplicadas en 5 gaps hasta 8.5/10:

1. **Fuentes v1: code_review + reconciliation (obligatorias), testing (opcional).**
   testing_reports/ se consume si existe para detectar impacto de test (H6 [H]), pero
   nunca es obligatoria — el plan es válido sin ella. Elimina la completitud falsa de
   "solo code_review".

2. **Heurísticas H1-H4 [I] + H5-H6 [H].** Seis heurísticas ordenadas por grado
   epistémico explícito: H1 (referencia explícita [E]), H2 (contención estructural [I]),
   H3 (raíz→síntoma [I]), H4 (cadenas de categoría [I]), H5 (reconciliación [H]), H6
   (impacto en test [H]). Las aristas [H] se presentan al architect antes de
   materializarse — nunca se propagan solas.

3. **Re-ejecución siempre fresca (sin flag --update).** En lugar de un flag separado,
   RPE lee fix_log.yaml al arrancar y calcula el estado actual del plan. El plan nuevo
   (con timestamp) reemplaza la iteración anterior. Más simple y más honesto.

4. **Scope formal out-of-scope: no emergencias operacionales.** Documenta explícitamente
   que RPE es planificación técnica — incidentes de producción activos, alertas de
   performance en vivo, y hallazgos sin artefacto materializado están fuera de scope.
   Routing en §24.1.

5. **Gates de valor activos: WARN_TRIVIAL (<3 findings) + WARN_LOW_VALUE_OVERHEAD
   (<8 findings).** El threshold no es solo documentación — RPE halt en <3 y advierte
   en <8. Esto hace explícito cuándo usar nexus-fix directamente.

**D9 — gap conocido, gestionado.** La reconciliación de grado [E/I] con fix_log.yaml
requiere que nexus-fix y nexus-correct graben `finding_id: CR-N` cuando aplican un fix
desde un fix_package de code_review. Sin ese campo, la reconciliación usa match fuzzy
[H]. D9 no bloquea v1 — degrada el grado epistémico de la reconciliación, documentado.

**Razón.** La pregunta es irreducible respecto de nexus-fix (que aplica un fix individual)
y nexus-code-review (que encuentra los hallazgos). RPE cierra el gap entre "encontré los
problemas" y "los voy a corregir ordenadamente". Sin RPE, el architect ordena
manualmente por severidad y reescribe trabajo.

**Consecuencias.** `nexus-rpe` suma como skill 18 (8 de Capa K). CORE §5 gana
`remediation_plans/`. §16.2 actualizado. §24.1 fila de routing nueva. Bump MINOR
1.15.0 → 1.16.0. nexus-fix y nexus-correct añaden campo opcional `finding_id` en
fix_log schema para cerrar D9 en el futuro.

---

## ADR-019 — Permanent Skepticism: extensión operacional del HVP (v1.17.0)

**Problema.** NEXUS tenía HVP (§2.3) que exige tratar toda afirmación como hipótesis,
pero carecía de un mecanismo explícito para operacionalizar el escepticismo. El gap
concreto: las skills producían análisis correctamente estructurados pero sin exigencia
de buscar activamente evidencia contraria, sin distinguir entre hechos directamente
observables y conclusiones derivadas, y sin una prohibición lingüística de veredictos
absolutos. El resultado posible: ilusión de certeza bien estructurada.

**Decisión.** PS no es una skill ni un invariante nuevo — es la extensión operacional
del HVP que especifica *cómo* operacionalizarlo. Cuatro decisiones de diseño validadas
por los 4 métodos (score 6.5/10 → 8.8/10 tras 6 gaps resueltos):

1. **PS extiende HVP, no lo reemplaza.** Q1-Q5 del protocolo PS son idénticos al gate
   HVP existente. Las adiciones netas son Q6 (explicación alternativa — buscar hipótesis
   competidoras) y Q7 (zonas ciegas — búsqueda activa, no solo declaración pasiva).

2. **Dos modos de activación: Observación vs. Inferencia.** El protocolo completo solo
   aplica a outputs de tipo Inferencia (conclusiones derivadas). Observaciones directas
   (file existe, línea N dice Y) solo necesitan Q1. Esto previene sobreingeniería en
   outputs mecánicos y enfoca el escepticismo donde tiene valor real.

3. **Phase C adversarial — no una declaración, un mecanismo.** El anti-sesgo de
   confirmación se implementa como Phase C obligatoria en Capa K (fix, validate, debug,
   code-review) para findings ≥ HIGH: C.1 buscar evidencia contraria, C.2 documentar
   alternativa, C.3 revisar o bajar confidence_level si se encuentra contraejemplo,
   C.4 registrar explícitamente que el check se ejecutó. El LLM no puede garantizar
   independencia real — puede garantizar adversarialismo.

4. **`confidence_level` como dimensión ortogonal a §4.** §4 mide tipo de evidencia
   (HIPOTESIS · CONDICIONAL · INFERIDA · EXPLICITA). `confidence_level` (UNKNOWN · LOW ·
   MEDIUM · HIGH) mide certeza en la conclusión dado el contexto completo. Son ejes
   diferentes: una finding puede ser INFERIDA (dos puntos de evidencia) pero LOW
   confidence (cadena de inferencia débil). Coexisten sin conflicto.

**Razón.** La ilusión de rigor — responder formalmente Q1-Q5 sin buscar contraejemplos
— es más peligrosa que la ausencia de protocolo porque genera falsa seguridad. PS rompe
esa ilusión con tres mecanismos concretos: Q6+Q7 en el gate HVP, Phase C adversarial,
y formulación lingüística que obliga a declarar scope. El Cognitive Risk Indicator list
provee señales de "el análisis actual puede ser prematuro" sin ser prescriptivo.

**Consecuencias.** §2.3 HVP extendido. §2.5 nuevo. §21.1 fila confidence_level. §18
prohibición de veredictos absolutos. §24.2/§24.3 actualizados. Phase C en 4 skills Capa
K. Bump MINOR 1.16.0 → 1.17.0.

---

## ADR-020 — Principio de Garantía Honesta (v1.18.0)

**Contexto.** La auditoría de construcción 4-métodos de las 18 skills detectó seis gaps
(G3.3 MAP, G4.3 EXTRACT, G6.4 AUDIT, G7.5 SENTINEL, G8.3 PREPARE, G10.3 HEALTH) que
resultaron ser **una sola verdad**: NEXUS proyectaba más garantía de la que su sustrato
cognitivo (un LLM razonando) puede dar — y la proyectaba más fuerte en el pipeline
read-only que en la Capa K que modifica código. Era la falsa comprensión (ADR-001)
reintroducida en el vocabulario de garantía del framework: gates con lenguaje mecánico
("AST", "0 faltantes", "branch 1.00") sobre procesos cognitivos; el reviewer_pass
presentado como independencia siendo LLM-sobre-LLM; clasificación que puede sub-invalidar
en silencio; HEALTH midiendo coherencia y no eficacia.

**Decisión.** Se agrega CORE §2.6: tres grados de garantía (mecánica · cognitiva ·
externa) que nunca se confunden, con vocabulario restringido por grado, sesgo fail-safe
de la incertidumbre, y deuda externa visible. Validada por los 4 métodos sobre el diseño
mismo (riesgo único: "teatro de hedging", mitigado porque el grado mecánico preserva el
lenguaje firme donde corresponde). Cinco sub-decisiones adoptadas: **D1(c)** honestidad de
completitud (MAP/EXTRACT cross-chequea branches vs código); **D2(b)** reviewer_pass =
pasada adversarial, no independencia; **D3(b)** clasificación fail-safe (A-05 a principio);
**D4(b)** check ligero post-apply para la Capa K que escribe código; **D5-b1** modo
ground-truth probe en HEALTH. Diferida D5-b2 (mínimo architect_verified para READY).
Detalle de opciones: `ADR-020_DRAFT_garantia_honesta.md`.

**Razón.** NEXUS nació para matar la falsa sensación de comprensión; la había
reintroducido un nivel más arriba. El principio es NEXUS aplicándose a sí mismo su propia
doctrina. Adopción incremental (5 sub-decisiones independientes) → bajo riesgo. La
honestidad cognitiva es menos cómoda pero verdadera — el propósito del framework.

**Consecuencias.** CORE gana §2.6. Autoriza ediciones de skill: G3.3 (MAP F2+gates),
G4.3 (EXTRACT F5), G6.4 (AUDIT §9+reviewer), G7.5 (SENTINEL F2), G8.3+G15.1
(PREPARE/CORRECT check post-apply) + familia autoridad (G14.1 debug test-auth, G15.3,
G16.5), G10.3 (HEALTH fase de eficacia — cierra coherencia≠eficacia). Bump MINOR 1.17.0 →
1.18.0 (re-estampado en pasada final tras aplicar todas las ediciones de ADR-020). Orden
de adopción: D2 → D3 → D5-b1 → D1 → D4.

---

## Regla de evolución

Toda decisión arquitectónica nueva o revertida se documenta como ADR. Un ADR no se
borra: si una decisión se revierte, se agrega un ADR nuevo que lo supersede, citando el
anterior (Regla 7 aplicada al propio framework).


---

## ADR-020 — Anexo R5: "Desanclaje propio no es valor" (texto completo, movido de CORE §2.6.5 en v1.21.0)

Revisar una conclusion que NEXUS mismo genero (desanclar una hipotesis propia) es
*correccion interna*, no evidencia de valor ni de rigor. El valor del adversarialismo
(Phase C §2.5, reviewer_pa§ §9) solo se acredita contra un baseline **independiente**
(sin metodo), nunca contra la primera hipotesis de NEXUS. Prohibido presentar la revision
de una conclusion auto-generada como "valor unico". Corolario: si el pipeline puede
inducir el anclaje que luego desancla, el metodo estaria resolviendo un problema que el
mismo introduce. Medir contra el baseline, no contra la opcion-A propia.

(CORE §2.6 regla 5 conserva el enunciado de una linea y referencia este anexo.)

---

## ADR-021 — Eje B: modo bootstrap greenfield (refine-hu + rule-validator + bootstrap) (v1.22.0)

**Contexto.** NEXUS deriva conocimiento *del código* (mantenimiento: código→conocimiento,
evidencia `file:line`, confianza `EXPLICITA`). En un proyecto greenfield **no hay código del
cual derivar** — y NEXUS no tenía puerta de entrada para la dirección inversa
(reglas de negocio→arquitectura→código). `nexus-design`/`nexus-build` (ADR-014) construyen una
función nueva sobre un sistema **ya modelado**, no sirven para genesis sin sistema.

**Decisión.** Agregar el **eje B (modo bootstrap)** como 3 skills de Capa K interactivas,
encadenadas, fuera del pipeline orquestado (§11):

```
HU → nexus-refine-hu → reglas candidatas (HIPOTESIS, BR-cand-NNN)
        → nexus-rule-validator → verdicto six-hats (pass/reject/needs_architect)
        → (architect aprueba) → nexus-bootstrap → SEED en .nexus_preview/ → PREPARE promueve → .nexus/
```

Incluye: `_state.yaml#project_mode: bootstrap | maintenance` (§6.4/§21.1); una segunda excepción
a §8 para **intent-BRs** (`source: validated_rule` + `origin: bootstrap_intent`, `CONDICIONAL` +
`verification_status: pending`); y la promoción del SEED a la raíz `.nexus/` por PREPARE (§9).

**Razón — test de irreducibilidad (criterio de ADR-004).** Cada skill responde una pregunta que
ninguna otra responde:
- **refine-hu** — "¿qué reglas candidatas salen de esta HU y qué le falta?" EXTRACT saca reglas
  *del código*; CAPTURE persiste conocimiento tácito *tal cual*. Ninguna extrae+desambigua una HU.
- **rule-validator** — "¿estas reglas candidatas merecen ser contrato?" VALIDATE juzga BRs *ya
  congeladas* (post-canónico); AUDIT revisa la *comprensión de un sistema existente*. Ninguna juzga
  candidatos pre-canónico. Es el hogar concreto del aparato adversarial siempre-activo del bootstrap
  (§2.5: sin código-verdad, el escepticismo no se gatea — está siempre activo).
- **bootstrap** — "¿cómo siembro el `.nexus/` inicial desde reglas, sin código?" REGISTRY congela BRs
  *derivadas de código*. Ninguna hace genesis greenfield.

**Distinción con ADR-004 (el `bootstrap` retirado).** ADR-004 absorbió en `inventory` un `bootstrap`
que era *un `mkdir`* (crear el directorio `.nexus/`) y lo declaró no-irreducible. **`nexus-bootstrap`
es otra cosa:** genesis *semántico* (sembrar registry-intención, glosario, ADRs, arquitectura
propuesta), no la creación del directorio. La creación del **directorio** sigue siendo de `inventory`
(CORE §16.1 reformulado: "crea el *directorio* `.nexus/`"). Dos responsabilidades distintas; sin
colisión funcional, solo de nombre — resuelta por esta distinción explícita.

**Honestidad (§2.6) — la inversión no disfraza intención de verdad.** Las reglas sembradas por
bootstrap son **intención de diseño, no verdad**: `CONDICIONAL` + `pending` + `origin:
bootstrap_intent`, deuda visible. El loop de mantenimiento (inventory→extract→SENTINEL §10) las
reconcilia contra el código cuando exista (→ `EXPLICITA`, o → drift). El HVP cierra el círculo:
intención = hipótesis hasta que el código la confirme. `inventory` dispara la transición
`project_mode: bootstrap → maintenance` al detectar código real.

**Consecuencias.** +3 skills Capa K (10→13). NEXUS gana el modo greenfield sin tocar el núcleo de
mantenimiento. El aparato adversarial de §2.5 ("Fase C mal archivada") encuentra su hogar mecánico:
modo bootstrap → validación adversarial siempre-activa.

**Preguntas abiertas — RESUELTAS en v1.24.0** (Intent Reconciliation Pass; CORE §10.7 step
`reconcile_intent_brs` + changelog `minor_1_24_0` "cierre de ADR-021 R5/R6"). Se conservan
abajo (R-07) con su resolución anotada.
- **R5 — ciclo de vida del ID de intent-BR.** bootstrap asigna `BR-NNN` canónicos a reglas-intención;
  cuando EXTRACT corra sobre el código, debe **reconciliar con esos IDs** (no crear duplicados). El
  protocolo de reconciliación de IDs intent↔code-derived queda por definir (SENTINEL/EXTRACT).
  → **RESUELTO (1.24.0):** el step `reconcile_intent_brs` (CORE §10.7, `reconciliation.contract.md`)
  reconcilia los IDs intent-BR contra los code-derived sin duplicar.
- **R6 — schema-compatibilidad del SEED.** `flows.yaml`/`architecture.yaml` sembrados como "intención"
  deben ser schema-compatibles con lo que extract/discover producen, para que el pipeline los
  reconcilie y no los rechace. La compatibilidad de schema del seed queda por especificar.
  → **RESUELTO (1.24.0):** formalizado por el Intent Reconciliation Pass (`minor_1_24_0`), que el
  pipeline reconcilia en vez de rechazar.
