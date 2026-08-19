# MANIFIESTO F-M0 — inventario del barrido del framework (SPEC-NEXUS-MANIFIESTO)

**Estado:** F-M0 CERRADO y APROBADO por el architect (2026-08-17). Este documento es
criterio de gate — versionado, no efímero. Origen: `.nexus/_inventario-manifiesto.md`
(borrador de sesión), promovido en F-M1 con dos recategorizaciones ([D] nuevas).
**Método declarado:** enumeración por comando + lectura completa de los 34 SKILL.md,
13 hooks con su código, settings.json, instaladores, CORE.md (1952 líneas), guías,
contratos y ledgers — 3 subagentes de barrido + lectura directa. `[D]` medido · `[I]` inferido.

---

## 1. Censo

- **34 directorios de skills** = 33 skills + 1 alias (`nexus` → nexus-entrypoint).
- **13 mecanismos de enforcement**: 10 hooks de sesión (bloquean solo scope_guard y
  proyecto_gate) + 2 git hooks bloqueantes (pre-commit, commit-msg) + 1 bash inline.
- **~25 artefactos por-proyecto** (CORE §5/§6.4), 5 con contrato formal.
- **Proto-manifiesto fragmentado en ~14 ubicaciones** [D]: CORE §5, §6.4, §7/§7.1,
  §15.1, §16.1-16.3, §24.1, §24.3, §4.2, §10.6, §10.7 + `_skill_graph.json` (26/33)
  + 2 WIRING de instaladores + whitelist de check-encoding + template prepare §4.1.
  → Consolidado en F-M1 como `nexus/skills.yaml` (33/33).

## 2. Skills por puerta (spec §2)

| Puerta | Skills |
|---|---|
| **entender** | inventory, discover, map, extract, atlas, explorar, trace, impact, capture, entrypoint, prepare |
| **roto** | fix, debug, correct, bugs, rpe, las-4 |
| **construir** | design, build, refine-hu, rule-validator, bootstrap, charter, create-skills, create-agents |
| **revisar** | audit, code-review, validate, testing, sentinel, health |
| **transversal** | anclaje, alias `nexus` |

## 3. Grafo de artefactos — estado real

Cadena por artefactos sana y acíclica [D]. Pero el acoplamiento DECLARADO es por
skill: 14 skills con `requires: [nexus-X]` (chequean `_state.yaml` nombrando skill)
y ~30 con bloques "¿QUÉ SIGUE?" por invocación textual; prepare invoca 6 skills con
Skill tool. La divergencia queda registrada por fila en `skills.yaml`
(`divergencia_invocacion`); reescribirla es F-M3, una por una, mecánica PROMOTION.

Enforcement real: BLOQUEA PROYECTO.md/scope/consistencia-framework/commit-msg;
AVISA frescura de operational_map/captures/deployed_state; **CERO** sobre
flows.yaml, registry/, audit.yaml, coverage_ledger, inventory.yaml, fix_log,
validation, designs/ [D].

## 4. Matriz de solapes S1-S10 (resolución declarada; F-M1 documenta, no contrae)

| # | Par | Superficie | Resolución declarada |
|---|---|---|---|
| S1 | atlas ↔ inventory+discover+map+extract | duplicación funcional casi total, universo "sin .nexus/", exclusión no gateada | pipeline manda; decisión de contracción DIFERIDA al re-audit (H-03) |
| S2 | las-4 ↔ debug (live) | protocolo E-I-A-C duplicado | debug manda en NEXUS; degradación a doctrina común diferida al re-audit |
| S3 | impact ↔ entrypoint `--impact` | misma pregunta, dos algoritmos | impact manda; delegación en F-M3 |
| S4 | correct (apply) ↔ build | mecánica apply idéntica | núcleo común extraíble a doctrina; ambas quedan |
| S5 | bugs ↔ fix_log | dos máquinas de estado del mismo defecto, sync por prosa | formalizar sincronía como contrato de artefacto; no fusionar |
| S6 | testing ↔ debug/sentinel/code-review/audit | 5/6 fases solapadas; núcleo = false_fix | track REDISEÑO-K propio (DECIDED 2026-06-05), independiente del manifiesto |
| S7 | trace ↔ design P.1 ↔ entrypoint drill | tres ensambladores de BR↔código↔test | trace manda; delegación en F-M3 |
| S8 | create-skills ↔ create-agents | mismo procedimiento, solo FASE 2 difiere | fusión candidata diferida al re-audit |
| S9 | six-hats: audit ↔ rule-validator ↔ fix | evaluation_protocol.md compartido | patrón correcto — doctrina común, no invocación |
| S10 | capture ↔ engram | dos "guarda esto" | frontera: capture=proyecto, engram=sesión del architect |

## 5. Hallazgos H-01..H-14 — registrados en `nexus/audit_ledger.yaml` con dueño de fase

- **H-01** `hooks/knowledge_first.py` huérfano; slot UserPromptSubmit sin dueño en
  instaladores. [D] → F-M2.
- **H-02 · ENFORCEMENT-FANTASMA** `reanchor.py` cableado a `PostToolBatch` (evento
  no estándar). Medición 2026-08-17 [D]: `_anchor_counter.json` = `{"count": 3}`,
  mtime **2026-06-08** — cero ejecuciones en ~10 semanas de sesiones activas (commits
  hasta agosto). Protección que se cree activa y no corre — la categoría más
  peligrosa. → F-M2 (recablear a evento real o retirar).
- **H-03** `audit_ledger.yaml` congelado en 1.19.0 (CORE 1.25.0): el instrumento de
  decisión de contracción está vencido. [D] → re-audit, prerequisito de toda
  contracción (pre-F-M3).
- **H-04** `_skill_graph.json` cobertura 26/33, `consumes` vacío, requires por
  skill-ref. [D] → superseded parcialmente por skills.yaml (F-M1); tool de regen a
  reconciliar en F-M3.
- **H-05** Enforcement CERO sobre el conocimiento profundo (§3). [D] → F-M3
  (endurecimiento selectivo por PROMOTION).
- **H-06** 16 backups `SKILL.md.bak-*` en 8 dirs de skills. [D] → **RESUELTO en
  F-M1** (borrados 2026-08-17; no estaban trackeados en git).
- **H-07** CORE §5 dice "(v1.23.0)" con header 1.25.0. [D] → F-M2.
- **H-08** `hooks/install/README.md`: 2 filas de WIRING vs 4 cableadas. [D] → F-M2.
- **H-09** `project_graph.contract.md` DRAFT sin tool ni cableo en CORE §5. [D] →
  track propio (DESIGN grafo-keystone), fuera del manifiesto.
- **H-10** Fronteras atlas/explorar no gateadas. [D] → F-M3.
- **H-11** Template de prepare §4.1 materializa el routing §24.1 (sync forzado por
  gate C3, no fuente única real). [D] → F-M2 (puertas doctrinales).
- **H-12** Acoplamiento por invocación dominante (14 requires + "¿QUÉ SIGUE?"). [D]
  → F-M3, una skill por vez, PROMOTION.
- **H-13** nexus-fix: 674 líneas, 3 propósitos, hub ~21 aristas; contiene un
  orquestador incrustado (MODO RESOLUCIÓN). [D] → re-audit (decisión de diseño).
- **H-14 · HUECO DEL GATE F-M1** Las métricas de disparo (spec §4.5) no tienen
  fuente computable: `invocations.log` definido en CORE §5 pero solo 2/33 skills lo
  mencionan; no existe en este repo; los hooks no registran invocaciones. [D]
  Declarado como hueco — las metricas de skills.yaml nacen `no_computable`, no
  escritas a mano. → diseño de instrumentación en F-M2/F-M3 (no se inventa sin
  diseño).

## 6. Veredicto (aprobado con F-M0)

**Núcleo irreducible:** pipeline inventory→discover→map→extract→audit→registry +
sentinel + entrypoint + prepare + fix→debug→correct + eje greenfield + anclaje.

**No falta un agente-cerebro:** el cerebro existe en 4 piezas (CORE §24.1 +
entrypoint + prepare + hooks). Lo que faltaba: `skills.yaml` (des-fragmentación,
hecho en F-M1), `nexus check` (`nexus/tools/check_manifest.py`), puertas como
doctrina (F-M2), traducción requires→artefacto (F-M3). Consistente con el descarte
del Core-Router (2026-06-16). Reconciliación con CORE §7.1 aceptada: `requiere`
nombra ARTEFACTO+condición; `producido_por` es informativo.

**Contracción candidata (33 → ~29-30) DIFERIDA:** toda decisión de fusión/retiro
espera el re-audit (H-03). Única excepción: testing/false_fix (REDISEÑO-K, track
propio). Las filas candidatas permanecen `activa` en skills.yaml.

## 6.5. Cierre de la migración (F-M0 → F-M3), 2026-08-18

Las cuatro fases de la spec están ejecutadas. Resumen de lo que quedó:

| Fase | Estado | Producto |
|---|---|---|
| F-M0 barrido | cerrado | este documento + 14 hallazgos con dueño de fase |
| F-M1 manifiesto | cerrado, gate verde | `nexus/skills.yaml` (33 filas) + `check_manifest.py` |
| F-M2 puertas + guardia | cerrado | `GUIA-PUERTAS.md` + parte de guardia en el session-start |
| F-M3 endurecimiento | cerrado **sin promover nada** | ver abajo |

**F-M3 terminó sin agregar un solo bloqueo, y eso es el resultado correcto.** Su gate exige
≥2 instancias documentadas de que un aviso se ignoró *y dolió*; la medición dio **cero para
las 11 precondiciones candidatas**. Pero la causa no era que el framework estuviera sano: era
que ninguna de las 11 estaba en la tabla de conteo de `hooks/PROMOTION.md`, así que su
contador no podía subir nunca. **El gate era insatisfacible por construcción.** Eso es lo que
F-M3 arregló: las 11 quedan registradas y vigiladas, con criterio explícito de qué cuenta como
violación (aviso emitido + ignorado + con costo — un aviso ignorado sin consecuencia no suma,
porque si nunca duele lo correcto es bajar el aviso, no subirlo a bloqueo).

Único endurecimiento, y en su forma proporcionada: las fronteras de `atlas` y `nexus-explorar`
(H-10) pasaron de prosa a **aviso operativo** — se detectan y se declaran, sin bloquear.

**Prueba de fuego de la spec (§0), verificada:** NEXUS se sigue explicando sin nombrar una sola
skill — *"decí qué querés en una de las cuatro puertas; el sistema te dice qué falta y te avisa
si saltás pasos; lo que descubras queda registrado"*.

## 7. Gate F-M1

`check_manifest.py` evalúa los puntos 1-4 del `nexus check` (spec §4): cobertura,
solapes declarados, grafo de artefactos cerrado, aciclicidad. El punto 5 (métricas
frescas) queda declarado como hueco H-14. Resultado de la corrida: ver salida del
script (a demanda; sin cablear a pre-commit en esta fase).
