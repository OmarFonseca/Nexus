# NEXUS_ARCHITECT_REVIEW_REPORT

```yaml
review_type: meta_review_adversarial
target: NEXUS framework (no un proyecto cliente)
nexus_core_version_reviewed: 1.17.0
date: 2026-05-29
reviewer_stance: arquitecto escéptico hostil — la misión es refutar, no defender
evidence_base:
  framework_docs: [CORE.md (1657 líneas), architecture_decisions.md (19 ADRs), framework_invariants.yaml, health_reports/ (46), probe_history/ (2)]
  real_projects:
    - adv (asistente-voz, python-fastapi): pipeline completo + Capa K (fix/correct/validate/capture/code-review)
    - cogniqa_clean (node-express): inventory→extract solamente; usado como blanco de probe read-only
```

> **Regla de este reporte (la del brief):** no evaluar si NEXUS *parece* correcto. Evaluar
> si existe **evidencia suficiente** para creer que avanza en la dirección correcta. Cada
> afirmación lleva grado [O]=Observación / [I]=Inferencia y un `confidence_level`, aplicando
> a NEXUS la misma disciplina de §2.5 que NEXUS se exige a sí mismo. Es justo: un framework
> cuyo principio central es el escepticismo permanente debe sobrevivir a su propio escepticismo.

---

## Executive Summary

NEXUS es un framework **conceptualmente sólido y genuinamente original** que resuelve un
problema real (la falsa sensación de comprensión), con evidencia concreta de haber
producido valor: en el proyecto piloto corrigió un bug con ciclo cerrado validado contra
5454 tests de regresión (FIX-20260522-002 → BR-185), mantiene 236 BRs congeladas con
evidencia file:line, y detecta drift de forma incremental real.

Pero el hallazgo central de esta auditoría es un **desbalance crítico entre construcción y
validación**:

- **17 versiones MINOR + 19 ADRs + 46 corridas de health en ~10 días** (activado 2026-05-19).
- **Base empírica real: n=1 profundo** (ADV) **+ n=1 superficial** (CogniQA, solo inventario).
- **3 de las capacidades más nuevas no tienen NI UN solo artefacto de campo:** `nexus-testing`
  (v1.14.0), `nexus-rpe` (v1.16.0) y el protocolo Permanent Skepticism (v1.17.0).
- **CORE.md creció de 53KB a 95KB (+79%) en 5 días.**

NEXUS está **construyéndose más rápido de lo que se valida**. La maquinaria epistemológica
diseñada para combatir la abstracción prematura está, ella misma, abstrayéndose
prematuramente. El riesgo existencial no es que NEXUS esté equivocado en su diseño — es que
nadie lo sabe todavía, porque el framework genera teoría (ADRs, secciones de CORE, skills)
mucho más rápido de lo que genera evidencia (proyectos modelados, fixes aplicados).

**Veredicto honesto (sin formulación absoluta, §2.5):** no se encontró evidencia de que el
diseño *conceptual* esté equivocado. Sí se encontró evidencia fuerte de que el **proceso de
evolución** del framework viola el principio que el framework predica, y de que **una porción
material de su superficie no tiene consumidor demostrado**.

---

## Pregunta Principal — Si NEXUS desapareciera hoy

**¿Qué valor real perderíamos?** (evidencia, no hipótesis)
- El `fix_log.yaml` (91KB, 16 fixes con 15 verified) + `validation.yaml` (63KB) + `registry`
  (236 BRs con evidencia) + `flows.yaml` (409KB). Esto es conocimiento arquitectónico
  trazable que NO existe en el código y NO es trivialmente reconstruible. **[O] valor real, confidence HIGH.**
- El loop incremental de SENTINEL: detección de drift por content_hash con derivación de
  impacto. Esto funciona y se usó decenas de veces. **[O] confidence HIGH.**
- El ciclo cerrado FIX→DEBUG→CORRECT validado contra tests. **[O] confidence HIGH.**

**¿Qué conocimiento único aporta?** El grafo evidencia→impacto (cada regla cita file:line, y
el impact_set se deriva de esas citas). Es la pieza más valiosa y la menos replicable por un
LLM genérico. **[I] confidence HIGH.**

**¿Qué errores evita?** Empíricamente demostrado: evita afirmar comprensión sin cobertura
(EXTRACT terminó `accept_partial`, declarado, no oculto). Evita corregir a ciegas. **[I] confidence MEDIUM** — demostrado en n=1.

**¿Qué capacidades agrega que se perderían SIN costo?** `nexus-testing`, `nexus-rpe` y el
protocolo PS: **ninguna pérdida medible** — nunca produjeron artefacto. **[O] confidence HIGH.**

---

## Critical Risks

### CR-1 — Construcción muy por delante de la validación (riesgo existencial)
**[O+I], confidence HIGH.** 17 MINOR + 19 ADR + 46 health en 10 días contra n=1 proyecto
profundo. Las 3 capacidades más nuevas (testing, rpe, PS) tienen 0 artefactos de campo
(`find` no encuentra `testing_reports/` ni `remediation_plans/` en ningún proyecto). El
framework está validando su **coherencia interna** (¿están las 18 skills? ¿menciona CORE
§2.5?) en lugar de su **eficacia externa** (¿produjo comprensión correcta en un proyecto
nuevo?). Esto es exactamente el modo de fallo que ADR-001 dice combatir, un nivel más arriba:
el conocimiento *sobre el framework* crece más rápido que la comprensión *de si el framework
funciona*.

### CR-2 — Sobreajuste a un único proyecto atípico
**[I], confidence MEDIUM-HIGH.** El piloto ADV es un backend conversacional orquestado: **1
endpoint, 13 plugins, 30 módulos, patrón command/dispatch**. No es una API web típica. Buena
parte del vocabulario de NEXUS (`conversational_turn`, `turn_subkind`, `command_path`,
plugin chains) está modelada alrededor de esta forma. La probe contra CogniQA fue read-only y
solo llegó a `extract` — **nunca se ejerció registry/audit/Capa K sobre un segundo stack**. La
universalidad está **declarada y parcialmente probada en inventario**, no demostrada
end-to-end. El veredicto `UNIVERSAL` del probe-20260529-001 mide acoplamiento de *detección*,
no eficacia de *comprensión profunda* cross-stack.

### CR-3 — Dependencia total del architect humano sin redundancia
**[O], confidence HIGH.** Todo el valor pasa por un solo humano (`architect_verified` es "el
único bit que rompe la auto-certificación del LLM", §4.2). En el piloto, ¿cuántos BRs tienen
`architect_verified: true`? El sistema admite estar `READY` con 0. Sin verificación humana
sistemática, la cadena EXTRACT→AUDIT→REGISTRY es **LLM produciendo y LLM revisando** — y
NEXUS lo sabe (§4.2 lo dice explícitamente). El riesgo: confianza estructural que descansa
en una verificación humana que en la práctica puede no ocurrir a escala.

---

## Architectural Risks

### AR-1 — El "centro de gravedad" no carga peso
**[O], confidence HIGH; [I] sobre la causa, confidence MEDIUM.** ADR-001 y ADR-002 fundan
NEXUS sobre la tesis: *"el mapa operacional global es el artefacto primario."* En el único
proyecto real, `operational_map.yaml` pesa **6.9KB, congelado el 2026-05-20 (día 1)**,
mientras `inventory.yaml` (246KB), `flows.yaml` (409KB) y `registry/business_rules.yaml`
(235KB) crecieron y se actualizaron al 2026-05-29. El mapa carga **<1% de la masa de
conocimiento**. Peor: el conocimiento de topología/comandos que debería vivir en el mapa
migró a **6 archivos `command_contracts_*.yaml` (85KB) + un capture `command_taxonomy_adv.yaml`
(28KB)** — artefactos externos y captures que rodean al mapa porque el mapa no alcanzó.
Interpretación benigna: la topología fue estable y el incremental correctamente no re-corrió
MAP. Interpretación hostil: el artefacto primario es inerte y su función real la absorbieron
workarounds. **Ambas interpretaciones coinciden en que la centralidad declarada del mapa no
se sostiene empíricamente.**

### AR-2 — Infraestructura para una escala que no existe
**[O], confidence HIGH.** NEXUS tiene: locks de concurrencia con `pid`/`host`/`parent_run_id`,
scripts de migración entre MAJORs, `registry_of_projects.yaml`, rotación de `invocations.log`,
probes cross-project. Esto es arquitectura para **equipos, CI, multi-host, longevidad**.
La realidad: una máquina Windows personal, 1 humano, 1-2 proyectos. La probabilidad de
`concurrent_invocation_detected` real con un solo operador es ≈0. Mucha de esta maquinaria es
construcción anticipada de robustez que aún no tiene fuente de fallo.

### AR-3 — La regla anti-acreción se cumple en la letra, se viola en el espíritu
**[O], confidence HIGH.** La política (§ política anti-acreción) prohíbe apilar "Fix N" y
manda consolidar. `phase_5_anti_acretion: fix_n_pattern_count: 0` → pasa. Pero CORE pasó de
**~53KB (2026-05-24) a 95KB (2026-05-29)**, +79% en 5 días, sumando §2.5, §10.6, §10.7,
§10.8, §15.1–15.4, §24… El check de anti-acreción mide un *patrón de nombres*, no el
*crecimiento de complejidad*. NEXUS evita la palabra "Fix" mientras duplica el tamaño de su
constitución. El health verde sobre anti-acreción es **un falso negativo estructural**.

---

## Cognitive Risks

### CG-1 — Contaminación cognitiva por orden de pipeline rígido sobre base débil
**[I], confidence MEDIUM.** El orden enforced (inventory→skeleton→modeling→registry→audit, §15)
hace que un error temprano se propague. MAP congelado (AR-1) significa que todo EXTRACT
descansa sobre un skeleton de día 1. Si el skeleton tiene un gap, los flows lo heredan. El
gate `operational_skeleton ≥ 0.85` (NEXUS-INV-002) protege el umbral pero no la *frescura* del
skeleton una vez superado.

### CG-2 — Las skills de Capa K más pesadas son las más recientes y menos probadas
**[O], confidence HIGH.** Líneas: validate 624, fix 620, code-review 604. Las 3 más grandes
concentran la lógica adversarial más elaborada (Phase C, 12 fases, sombreros). `nexus-code-review`
tiene solo 3 reportes de campo; su diseño de 12 fases es una hipótesis de valor, no un
patrón validado. A más complejidad por skill, más superficie de fallo cognitivo y menos
verificabilidad por el architect.

### CG-3 — Ceremonia que se saltea
**[O], confidence HIGH.** En el piloto: EXTRACT cerró con `override: accept_partial`; REGISTRY
corrió con `--activate --bypass-readiness`. Los dos gates doctrinarios más fuertes (exhaustividad
ADR-007, readiness ADR-005) **fueron overridados por el propio autor del framework**. Un gate
que su diseñador rutinariamente saltea es señal de que el gate o bien estorba, o bien no
captura lo que importa. No es necesariamente malo (son escape hatches por diseño) — pero es
evidencia de fricción entre la doctrina y la práctica.

---

## Epistemic Risks

### EP-1 — HEALTH valida coherencia, no eficacia (punto ciego epistémico mayor)
**[O+I], confidence HIGH.** Las 7 fases de health-046 verifican: archivos presentes, 18 skills,
versiones alineadas, enums consistentes, isolation, no "Fix N", invariantes declarados. **Ninguna
fase verifica que NEXUS haya comprendido correctamente algo.** HEALTH puede dar `HEALTHY` con
un framework que produce análisis sistemáticamente equivocados, siempre que sus archivos sean
internamente consistentes. 46 corridas de un check tautológico ("¿el documento que dice que
debe existir §2.5 contiene §2.5?") no es validación — es verificación de integridad referencial.
health-046 fue disparado por *"recuperación tras cierre accidental"*: el framework se
auto-tranquiliza tras un susto operativo, no tras un fallo de comprensión.

### EP-2 — `architect_verified` como única tierra firme, posiblemente vacío
**[I], confidence MEDIUM.** §4.2 es honesto y brillante: reconoce que toda la cadena es
LLM-sobre-LLM y que el único anclaje externo es la verificación humana. Pero ese anclaje es
opcional, no-gate, y no hay evidencia en este review de cuántos BRs lo tienen. Si el conteo
es bajo, la "confianza estructural" del §22 es, en el fondo, confianza en el LLM.

### EP-3 — Contradicción spec/artefacto en el knowledge_debt_score
**[O], confidence HIGH.** `drift_history/2026-05-29_debt.yaml` reporta `knowledge_debt_score: 12,
classification: healthy`. CORE §15.3 dice textualmente: **`0–10 = healthy · 11–30 = elevated`**.
**12 debería clasificar `elevated`, no `healthy`.** O la fórmula de CORE o la implementación de
SENTINEL están equivocadas. Es un caso concreto de la "falsa comprensión" que NEXUS combate,
ocurriendo dentro de NEXUS: el sistema reporta salud que su propia especificación contradice.
(Verificable de inmediato; debería ser un finding `critical` de un HEALTH que midiera eficacia.)

---

## Skill Assessment

Clasificación con base en: razón de existencia (ADR), producción real de artefactos, consumidor
identificado, y costo de desaparición. `field_use` = evidencia de artefactos en proyectos reales.

| Skill | Líneas | field_use | Veredicto | Razón |
|---|---|---|---|---|
| nexus-prepare | 323 | activo | **KEEP** | orquestador; cierra reconciliaciones; sin sustituto |
| nexus-inventory | 331 | activo (618 files) | **KEEP** | base mecánica determinista; barato; correcto |
| nexus-discover | 331 | activo | **KEEP** | identidad/arquitectura; 1 vez por proyecto |
| nexus-map | 282 | **inerte** (6.9KB, día 1) | **REDESIGN** | el "centro de gravedad" no carga peso (AR-1); o se vuelve el artefacto vivo que ADR-002 promete, o se le quita la centralidad declarada |
| nexus-extract | 352 | activo (409KB) | **KEEP** | aquí vive la masa real de conocimiento |
| nexus-registry | 348 | activo (236 BR) | **KEEP** | con nota: readiness gate se saltea (CG-3) |
| nexus-audit | 329 | activo (3 audits) | **KEEP** | reviewer pass; coherencia |
| nexus-sentinel | 292 | muy activo | **KEEP** | corazón del loop vivo; el mejor valor probado |
| nexus-entrypoint | 305 | activo | **KEEP** | con duda sobre ADR-016 (vista grafo/impact): ¿consumidor? |
| nexus-health | 290 | 46 corridas | **REDESIGN** | mide coherencia no eficacia (EP-1); 46 corridas es exceso de auto-chequeo tautológico |
| nexus-validate | 624 | activo (63KB) | **KEEP** | produce `architect_verified`; única tierra firme |
| nexus-fix | 620 | muy activo (91KB) | **KEEP** | núcleo de valor de la Capa K |
| nexus-debug | 358 | bajo (2 debug_done) | **MERGE?** | fix→debug→fix --confirm está tan acoplado que el split puede ser artificial; evaluar fusionar en fix como sub-modo |
| nexus-correct | 473 | activo (applied, 5454 tests) | **KEEP** | cierra el ciclo; valor demostrado |
| nexus-capture | 210 | activo (4 captures) | **KEEP** | pero los captures de comando solapan con MAP (ver AR-1, Knowledge REDUNDANT) |
| nexus-testing | 350 | **0 artefactos** | **REMOVE/DEFER** | nunca produjo `testing_reports/`; hipótesis de valor sin evidencia |
| nexus-code-review | 604 | bajo (3 reportes) | **KEEP-PROBATION** | diseño de 12 fases caro; valor real modesto y no validado a fondo |
| nexus-rpe | 382 | **0 artefactos** | **REMOVE/DEFER** | construido para "≥8 hallazgos"; ese escenario no ocurrió (debt=healthy, fixes resueltos de a uno) |
| nexus (alias) | 14 | — | **KEEP** | trivial |

**Resumen:** 12 KEEP · 1 KEEP-probation · 1 MERGE-candidate · 2 REDESIGN · 2 REMOVE/DEFER.
La sociedad de 18 skills tiene **2 skills sin un solo uso de campo** y **2 con uso marginal**.
~20% de la superficie no tiene eficacia demostrada.

---

## Knowledge Assessment

| Clase | Artefactos | Nota |
|---|---|---|
| **ACTIVE** (modifican decisiones) | `flows.yaml`, `registry/*`, `fix_log.yaml`, `validation.yaml`, `audit.yaml`, `drift.yaml`, `coverage_ledger.yaml`, `_state.yaml`, `inventory.yaml` | el núcleo de valor; consumidos por skills y por el architect |
| **PASSIVE** (se leen poco, no deciden) | `operational_map.yaml` (inerte), `operational_map_summary.md`, `quality_history/*` (2 archivos de <1KB), `code_review_reports/*` | existen, casi nadie los consume para decidir |
| **ORPHAN** (sin consumidor claro) | `command_contracts_*.yaml` (85KB, 6 archivos), vista Mermaid de ADR-016, `build_inventory.py` (script dentro del KB) | producidos una vez; ninguna skill los consume en su flujo normal |
| **REDUNDANT** (misma verdad, 3 formas) | `operational_map.yaml` ∩ `command_contracts_*.yaml` ∩ `captures/command_taxonomy_adv.yaml` | tres representaciones del conocimiento de comandos — viola Regla 2 "nunca duplicar" |

**Hallazgo:** la Regla 2 de NEXUS ("una sola fuente de verdad, lo derivable no se almacena")
está **violada dentro del propio knowledge base del piloto**: el conocimiento de comandos
existe en el mapa, en los command_contracts y en un capture, simultáneamente. **[O], confidence HIGH.**

---

## Contradictions

1. **Anti-acreción vs. crecimiento de CORE** (AR-3): el principio prohíbe la complejidad
   acumulativa; CORE creció +79% en 5 días. La letra se cumple, el espíritu no.
2. **"Centro de gravedad = mapa" vs. mapa inerte** (AR-1): la tesis fundacional contradice
   el comportamiento observado del único proyecto real.
3. **debt_score 12 = healthy vs. CORE §15.3 (11–30 = elevated)** (EP-3): el artefacto
   contradice la especificación.
4. **§24.2 "prohibido analizar archivos de código directamente" vs. el propósito de comprender
   código**: NEXUS prohíbe leer `flows.yaml`/`registry` directamente y obliga a invocar la skill,
   asumiendo que la skill siempre supera a la lectura directa. Esa superioridad no está
   demostrada y la prohibición agrega ceremonia que en sesiones frías es costosa. **[I], confidence MEDIUM.**
5. **Exhaustividad obligatoria (ADR-007) vs. `accept_partial` rutinario** (CG-3): el gate
   doctrinario más fuerte fue overridado por el propio autor.
6. **REGISTRY dormant "afirmación de comprensión suficiente" (ADR-005) vs. `--bypass-readiness`**:
   el ritual que afirma comprensión fue salteado.

---

## Blind Spots

- **BS-1 — Eficacia no medida.** No existe ninguna métrica de si NEXUS comprende
  *correctamente*. Todo el aparato (coverage, health, objective_check) mide *cobertura* y
  *coherencia*, nunca *correctitud verificada externamente*. `architect_verified` es el único
  candidato y es opcional.
- **BS-2 — El segundo stack nunca se modeló a fondo.** La universalidad es una creencia bien
  argumentada (UOM, profiles) con evidencia solo a nivel inventario. EXTRACT/REGISTRY/Capa K
  cross-stack = territorio no explorado.
- **BS-3 — Costo de operación no contabilizado.** §24.2 obliga a enrutar todo por skills.
  Nadie midió cuánto context/tiempo cuesta esa ceremonia vs. su beneficio. Para tareas
  triviales, NEXUS puede ser más caro que leer el código.
- **BS-4 — No hay criterio de "suficiente".** No existe definición de cuándo NEXUS está
  *terminado* o *maduro*. La ausencia de ese criterio es la causa raíz de CR-1: sin línea de
  meta, el framework agrega features indefinidamente.

---

## Unnecessary Complexity

1. **2 skills sin uso (testing, rpe) + 1 protocolo sin uso (PS)** — 732+ líneas de skill y
   ~150 líneas de CORE para capacidades de valor no demostrado.
2. **Infraestructura de escala inexistente** (AR-2): locks multi-host, migraciones MAJOR,
   registry de proyectos — para 1 operador.
3. **Triple representación del conocimiento de comandos** (Knowledge REDUNDANT).
4. **12 fases en code-review** sobre 3 corridas de campo — granularidad no validada.
5. **5 mecanismos de Chain Integrity + handoff verification** — robustez de cadena para un
   pipeline que casi siempre corre incremental sobre 1 proyecto.

---

## Missing Capabilities

- **MC-1 — Test de eficacia.** Un modo de HEALTH (o una skill nueva) que tome un flujo con
  comportamiento *conocido* y verifique que el conocimiento de NEXUS lo predice — validación
  contra ground truth, no contra sí mismo. **Es la capacidad más importante que falta.**
- **MC-2 — Métrica de costo/beneficio por skill.** Cuánto cuesta invocar vs. qué decisión mejoró.
- **MC-3 — Segundo proyecto profundo de stack distinto** — no una capacidad, una deuda de
  validación. Sin esto, "universal" es hipótesis.
- **MC-4 — Criterio de madurez / freeze.** Definir cuándo se deja de agregar y se consolida.

---

## Priority Recommendations

### Build Now
1. **MC-1: test de eficacia contra ground truth.** Tomar 1 flujo de ADV con comportamiento
   verificado por el architect y demostrar que NEXUS lo predice. Sin esto, todo lo demás es fe.
2. **Arreglar EP-3** (debt 12/healthy vs spec) — bug concreto, barato, erosiona confianza.
3. **Resolver AR-1: decidir qué es MAP.** O se vuelve vivo (SENTINEL lo re-corre con drift de
   topología) o se le retira la centralidad de ADR-001/002 y se reconoce que EXTRACT+REGISTRY
   son el centro real.
4. **Consolidar la triple representación de comandos** en una sola fuente (Regla 2).

### Build Later
5. **Segundo proyecto profundo cross-stack** (CogniQA completo o un Go/Java) antes de declarar
   universalidad.
6. **Reactivar testing/rpe SOLO cuando aparezca el escenario que los justifica** (un proyecto
   con ≥8 hallazgos reales para rpe; un ciclo de cambio que rompa algo para testing).
7. **Evaluar MERGE de debug en fix.**

### Do Not Build
8. **Nada nuevo de framework hasta cerrar la brecha construcción/validación (CR-1).** Moratoria
   de ADRs y MINORs. FORGE sigue diferida — correctamente.
9. **No agregar más fases/modos a las skills de Capa K** sin uso de campo que lo pida.
10. **No agregar infraestructura de escala** (más concurrencia, multi-host, CI) sin la escala real.

---

## Confidence Assessment

| Hallazgo | Grado | confidence_level | Cómo podría estar equivocado |
|---|---|---|---|
| CR-1 construcción>validación | [O+I] | HIGH | si el architect tuviera más proyectos no registrados |
| CR-2 sobreajuste a ADV | [I] | MEDIUM-HIGH | si el UOM resultara universal al probarse a fondo (no refutado, no confirmado) |
| AR-1 mapa inerte | [O] hechos, [I] causa | HIGH/MEDIUM | la topología pudo ser genuinamente estable (interpretación benigna) |
| AR-3 acreción de CORE | [O] | HIGH | — son tamaños de archivo medidos |
| EP-1 health mide coherencia | [O+I] | HIGH | — verificado contra las 7 fases |
| EP-3 debt 12/healthy | [O] | HIGH | salvo que exista un override de threshold no leído |
| testing/rpe sin uso | [O] | HIGH | `find` confirmó ausencia de directorios |

**Anti-bias check (Phase C, §2.5):** busqué activamente evidencia de que NEXUS *sí* esté
validado y balanceado. La encontré parcialmente: el ciclo cerrado FIX→CORRECT con 5454 tests
es valor real e indiscutible; SENTINEL funciona; el registry tiene evidencia trazable. Esa
contra-evidencia **modera** el veredicto (NEXUS no es humo) pero **no refuta** el hallazgo
central: el valor probado vive en ~6 skills maduras sobre 1 proyecto, mientras el framework
sigue agregando superficie no probada. No se encontró contraejemplo al desbalance
construcción/validación dentro del scope analizado (2 proyectos + docs de framework).

---

## Preguntas Obligatorias

1. **¿Qué asumimos?** Que el mapa global es el artefacto primario (no sostenido por la
   evidencia, AR-1); que las skills superan a la lectura directa (no medido); que la
   universalidad del UOM se traslada a comprensión profunda (no probado).
2. **¿Qué sabemos?** Que el ciclo cerrado, SENTINEL y el registry con evidencia funcionan en
   ADV. Que CORE creció +79% en 5 días. Que testing/rpe/PS no tienen uso de campo.
3. **¿Qué creemos saber?** Que NEXUS es universal cross-stack. Que la complejidad agregada
   tiene valor. Que health = salud.
4. **¿Qué no sabemos?** Si NEXUS comprende *correctamente* (BS-1). Si funciona a fondo en otro
   stack (BS-2). Cuánto cuesta operarlo (BS-3). Cuándo está maduro (BS-4).
5. **¿Qué evidencia falta?** Un test de eficacia contra ground truth; un segundo proyecto
   profundo; conteo de `architect_verified`; métrica de costo.
6. **¿Qué demostraría que estamos equivocados (sobre el desbalance)?** 3+ proyectos profundos
   cross-stack con Capa K ejercida y eficacia verificada; uso de campo de testing/rpe; un
   HEALTH que mida correctitud y dé verde con evidencia externa.
7. **¿Qué construimos demasiado pronto?** testing (v1.14), rpe (v1.16), PS (v1.17), la vista
   grafo (ADR-016), la infraestructura de escala (AR-2).
8. **¿Qué ignoramos?** Que el mapa está inerte; que la Regla 2 está violada en el KB; que el
   gate de exhaustividad y el de readiness se saltean; que health no mide lo que importa.

---

## Regla Final — ¿Hay evidencia suficiente para creer que NEXUS avanza en la dirección correcta?

**Dirección conceptual: sí, con evidencia.** El problema que ataca es real, el diseño
epistemológico es original y honesto, y hay valor demostrado en producción (fixes validados,
drift incremental, registry trazable).

**Proceso de evolución: no.** La evidencia indica que NEXUS está agregando teoría y superficie
más rápido de lo que acumula validación empírica, violando — a nivel meta — el mismo principio
que predica a nivel proyecto. La cura no es más framework. Es una **moratoria de construcción +
una campaña de validación**: probar eficacia contra ground truth, ejercer un segundo stack a
fondo, y dejar que la evidencia, no la teoría, dicte el próximo ADR.

La misión de NEXUS, en sus propias palabras, *"no es tener razón — es reducir sistemáticamente
la probabilidad de estar equivocado."* Aplicada al framework mismo: NEXUS hoy reduce esa
probabilidad **en los proyectos que modela** y la **aumenta en sí mismo**, porque crece sin
medir si lo nuevo funciona. Corregir ese desbalance es la decisión arquitectónica más
importante pendiente.
```
