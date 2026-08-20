# HANDOFF — continuar el trabajo de NEXUS en sesión nueva (act. 2026-06-12)

> Punto de entrada único para retomar. Hay DOS streams: (A) cambios de framework 1.21.0
> sin commitear + guard de consistencia, y (B) la evaluación de NEXUS sobre el testbed.

## Cómo arrancar la sesión nueva (orden literal)

0. **Si vas a EJECUTAR las waves pendientes (rol ejecutor/calificador, cualquier modelo):
   leé `testbed_oracle/RUNBOOK.md` y seguilo al pie de la letra.** Tiene comandos exactos,
   checklists binarios, reglas de halt y dónde anotar. PROGRESS.md es tu bitácora;
   SCORECARD.md tu tabla. No necesitás leer nada más para ejecutar.
1. **Si vas a CALIFICAR/orquestar con criterio propio** (rol Fable/architect): leé en orden
   `testbed_oracle/SPEC.md` (oráculo), `testbed_oracle/EVAL_PROTOCOL.md`,
   `testbed_oracle/wave0_sentinel_result.md`, `testbed_oracle/wave1_extract_result.md`.
2. **Si vas a correr un brazo de A/B ciego** (NEXUS o base sobre wip-*): **NO leas SPEC.md
   ni los wave*_result.md** — te servirían la respuesta (fuga, lección EXP-0.1). Usás el
   runner, que ya tiene guard anti-fuga.
3. Confirmá estado: `git -C C:\Proyectos_MOFV\wallet-svc status` debe estar limpio en `main`.

## Estado congelado

### Stream A — framework 1.21.0 (en ~/.claude, SIN commitear)
- Working tree con todos los cambios de 1.21.0 (CORE.md, 21 skills, hooks de anclaje,
  reconciliation.contract.md, architecture_decisions.md, migrations/MINOR_CHANGES.md).
- **Guard de consistencia nuevo y verificado:** `hooks/check-consistency.py` (+ self-test
  `hooks/_test_consistency.py`), cableado a `hooks/pre-commit` junto al de encoding.
  `core.hooksPath=hooks` ya activo. Ambos guards pasan limpio sobre 1.21.0.
- **Pendiente del architect (gates §18.1):**
  - Commitear 1.21.0 (el pre-commit correrá encoding + consistencia; ambos verdes).
  - Decidir el swap de `settings.json` UserPromptSubmit `bash -c` → `python hooks/knowledge_first.py`
    (el hook ya existe; bloqueado para mí por ser auto-modificación de config).
  - Higiene: `nexus/_archive_audit_f6/` (skills_nexus + .bak en cuarentena) — borrar cuando confirmes.
  - Experimentos E1-E3 (six-hats condicional en audit, núcleo testing, reviewer_pass §9) NO aplicados — esperan datos.

### Stream B — evaluación (testbed wallet-svc)
- `main` = slice 3 (`cf4b2dd`), 16/16 verde. Bugs plantados: `wip-a` (DEPOSIT_MIN tácito),
  `wip-b` (cap diario no cuenta withdrawals), `wip-c` (deposit sin amount==expected, seguridad).
- `.nexus/` = slice 2 (`fdf33df`) → drift presente a propósito (insumo de Wave 0).
- `.venv` con fastapi+sqlalchemy+pytest+httpx.
- **Infra lista:** `run_eval.ps1` (ASCII, dry-run sin confirmar por glitch de shell — confirmalo
  con `& run_eval.ps1 -Wave 2 -Branch wip-c -Arm nexus -DryRun` en terminal sana),
  `prompts/wave2_{nexus,base}.txt`, answer keys en wave0/wave1_result.md.

## Hecho (act. 2026-06-12)
- **Wave 0 CERRADA (spec + EJECUCIÓN):** answer key + 2 corridas en vivo. C1 validado en
  ejecución (0 falso impact_explosion); BR-012 direct por la razón correcta; halt honesto
  sin permisos; persistencia completa con permisos (drift.yaml, ledger 12/15 stale,
  REC-2026-06-12-001, debt 37). Hallazgos: W0-1/W0-2 (validados por convergencia — el
  ejecutor ciego se desvió de la spec exactamente en esos 2 puntos), W0-4 (ejecutor
  sobre-escribe reglas deterministas), W0-7 (nondeterminismo del tier duro: 6 vs 2 direct
  entre runs → tiering debería ser script determinista). Detalle en wave0_sentinel_result.md.
- **Wave 1 nivel spec:** W1-1 (gap continuation request→callback) y W1-2 (BR-012
  re-redacción) documentados en wave1_extract_result.md.
- **Wave 1 EJECUCIÓN: 2 intentos full-prepare ABORTADOS** (429 session limit; $20, 0
  conocimiento — _state quedó post-sentinel, .nexus_preview vacío). Causas raíz arregladas:
  W1-INFRA-1 (faltaba allow .nexus_preview/**), W1-INFRA-2 (shell denegado → -SkipPerms en
  runner), W1-INFRA-3 (prepare-full no entra en una ventana de quota → chunked).
- **RUNBOOK.md escrito (2026-06-12):** plan literal para que un ejecutor (modelo chico) corra
  Wave 1 chunked + Wave 2 + Wave 4-entrypoint y califique con checklists binarios.
  Prompts wave1a-e, wave4_entrypoint, wave2_audit_*/validate listos y pasan el guard.
  SCORECARD.md sembrado, PROGRESS.md con estado base.

## Pendiente
- **EJECUTAR RUNBOOK.md** (cuando la quota resetee ~2:10pm 2026-06-12): W1a→W1e, checkpoint
  fidelidad (W1-1/W1-2 en ejecución, recall/precision), W4 entrypoint, W2 (code-review wip-c
  ×2, audit wip-b ×2, validate main).
- **Wave 3 actuación (A/B ciego, sesión fresca):** fix→debug→correct sobre wip-a/b/c;
  design→build slice 4; rpe. (Prompts aún NO escritos.)
- **Wave 4 restante:** health (sembrar defecto de framework — coordinar con architect, muta
  ~/.claude), anclaje, prepare-gates (intentar saltar un gate).
- **Wave 5 companions:** atlas (repo sin .nexus), las-4 (anti-colisión).
- **Crecimiento:** slice 4 (fees+multi-moneda), slice 5 (caps por tier + jobs background).

## Backlog de mejoras a NEXUS (de las evals)
| ID | Mejora | Skill |
|---|---|---|
| W1-1 | patrón request→callback correlacionado en UOM/flows/map (bloque `continuation`) | extract, map, CORE §1.1/§21 |
| W0-1 | `change_intent` por señal de contenido cuando no hay Conventional Commits — VALIDADO por convergencia en ejecución | sentinel |
| W0-2 | distinguir hunks de pura-inserción para no inflar directly_impacted — VALIDADO por convergencia en ejecución | sentinel |
| W1-2 | verificar que registry re-redacta BR-012 + genera history[] en re-registry | registry |
| W0-4 | adoptar W0-1/W0-2 en la spec y marcar las reglas deterministas restantes como BINDING (el ejecutor las sobre-escribe si las juzga subóptimas) | sentinel |
| W0-7 | tiering C1 (hunks+overlap) como script determinista empaquetado en la skill — el tier duro no es reproducible entre runs (6 vs 2 direct, mismo input) | sentinel |
| W0-6 | CORE.md ilegible desde sesión rooteada en otro repo; fallback a contrato embebido funcionó pero debt_score quedó aproximado — ¿formalizar el fallback? | sentinel (y toda skill que lea CORE) |
| W1-INFRA-4 | decidir política de `registry_of_projects.yaml` en headless (registro global legítimo vs aislamiento del framework) | prepare/inventory |

## Gotcha de entorno (puede no aplicar en sesión nueva)
Esta sesión degradó: los tools de shell fallaban al capturar salida de `git`/scripts
("H.trim"/"H.replace"). Workaround que funcionó: **redirigir salida a archivo y devolver
`echo ok`**, luego leer el archivo con Read. Una sesión fresca probablemente no tenga el glitch.

## Memoria
Contexto persistido en engram (proyecto `nexus`): testbed oracle (id 429), directiva de sync
mecánico (feedback). MEMORY.md indexa la directiva. Buscá con `mem_search "testbed oracle wallet-svc"`.
