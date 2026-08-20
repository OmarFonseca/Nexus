# RUNBOOK — ejecutar y calificar Waves 1, 2 y 4 (instrucciones literales)

> **Para quién:** una sesión de Claude (cualquier modelo) actuando como EJECUTOR/CALIFICADOR.
> Escrito por Fable 5 el 2026-06-12 tras analizar las skills y los dos intentos fallidos de
> Wave 1. **Seguí los pasos AL PIE DE LA LETRA. No improvises. No optimices. No saltees
> verificaciones.** Si algo no matchea lo esperado, aplicá las REGLAS DE HALT (§H) y pará.

## §0. Contexto mínimo (no necesitás más que esto)

- Testbed: `C:\Proyectos_MOFV\wallet-svc` (FastAPI+SQLAlchemy, rama `main` = slice 3,
  commit `cf4b2dd`, 16/16 tests verdes). Su `.nexus/` quedó invalidado por sentinel
  (Wave 0, ya cerrada): inventory done, discover `re_review_required`, map/extract/audit
  stale, registry `revalidation_pending`, reconciliation `REC-2026-06-12-001` abierta.
- Tu trabajo: (1) correr los pasos pendientes del pipeline UNO POR SESIÓN HEADLESS
  (Wave 1), calificando cada uno contra los checklists de §3; (2) correr los brazos de
  detección de Wave 2; (3) correr el entrypoint de Wave 4; (4) anotar TODO en
  `SCORECARD.md` y `PROGRESS.md`.
- **Vos SÍ podés leer** `SPEC.md`, `EVAL_PROTOCOL.md`, `wave0/wave1_*_result.md` — sos el
  calificador. **Lo que NUNCA podés hacer:** copiar contenido de esos archivos dentro de
  un prompt de `prompts/`, ni pasarle pistas a una sesión headless. El runner tiene un
  guard anti-fuga que rechaza prompts contaminados — no lo toques.

## §1. Herramientas y gotchas de entorno

- **Runner:** `C:\Users\mixtli.fonseca\.claude\nexus\testbed_oracle\run_eval.ps1`.
  Parámetros: `-Wave N -Branch X -Arm nexus|base [-PromptName nombre] [-Model m] [-SkipPerms] [-DryRun]`.
  Lanza `claude -p` headless rooteado en el testbed, guarda output JSON en `runs/`.
- **`-SkipPerms` es OBLIGATORIO para todos los pasos de Wave 1** (las skills shadow-mode
  escriben `.nexus_preview/` y usan git/hashes; sin el flag se auto-deniegan — ya pasó
  dos veces, costó $20 en vano).
- **Cómo correr el runner.** Intento directo con la tool PowerShell:
  ```
  & C:\Users\mixtli.fonseca\.claude\nexus\testbed_oracle\run_eval.ps1 -Wave 1 -PromptName wave1a_discover -Branch main -Arm nexus -SkipPerms
  ```
  Si las tools de shell fallan con `undefined is not an object (evaluating 'H.trim'/'H.replace')`
  (degradación conocida de este equipo), usá ESTE wrapper exacto vía la tool Bash con
  `dangerouslyDisableSandbox: true` y `run_in_background: true`:
  ```
  python -c "import subprocess; r = subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File','C:/Users/mixtli.fonseca/.claude/nexus/testbed_oracle/run_eval.ps1','-Wave','1','-PromptName','wave1a_discover','-Branch','main','-Arm','nexus','-SkipPerms'], capture_output=True, text=True, timeout=10800); open('C:/Users/mixtli.fonseca/.claude/nexus/testbed_oracle/runs/_console_last.log','w', encoding='utf-8').write((r.stdout or '') + chr(10) + '--stderr--' + chr(10) + (r.stderr or ''))"
  ```
  (cambiá `-PromptName`/`-Wave`/`-Branch`/`-Arm` según el paso). Al terminar, leé con Read
  el archivo nuevo en `runs/` (el nombre exacto aparece en `_console_last.log`).
- **Lectura del resultado:** el archivo de `runs/` termina en un JSON. Campos que importan:
  `is_error`, `api_error_status`, `num_turns`, `total_cost_usd`, `result` (el reporte en
  texto de la sesión), `permission_denials` (debe ser `[]` o casi con `-SkipPerms`).
- **Manejo de 429 (session limit):** si el JSON trae `api_error_status: 429`, el mensaje
  dice a qué hora resetea. NO re-lances antes de esa hora. El pipeline tiene halt-recovery:
  re-lanzar EL MISMO comando después del reset retoma donde quedó. Anotá el intento
  parcial en PROGRESS.md (turns y costo se SUMAN al costo del paso).
- **UNA SOLA corrida headless a la vez.** Nunca dos en paralelo (comparten quota y el
  checkout de rama del testbed).

## §2. Secuencia maestra (orden estricto)

```
W1a discover → W1b map → W1c extract (repetir hasta 0 pendientes) → W1d audit
→ W1e registry → [checkpoint fidelidad §3.6] → W4 entrypoint
→ W2 code-review wip-c (nexus, base) → W2 audit wip-b (nexus, base) → W2 validate main
```
No avances al paso siguiente si el actual no pasó su VERIFICACIÓN. Cada paso: correr →
verificar → calificar → anotar (SCORECARD.md fila nueva + PROGRESS.md entrada).

## §3. Wave 1 chunked — comandos, verificación y calificación

### 3.1 W1a — discover
- **Comando:** runner con `-Wave 1 -PromptName wave1a_discover -Branch main -Arm nexus -SkipPerms`.
- **Verificación (todas deben dar SÍ):**
  - [ ] `.nexus/_state.yaml` → `discover.status: done` y `last_run_hash: cf4b2dd…`.
  - [ ] `.nexus/project.yaml`, `architecture.yaml`, `project_profile.yaml` actualizados
        (timestamp de hoy).
  - [ ] `git -C C:\Proyectos_MOFV\wallet-svc status --porcelain` muestra SOLO `.nexus*`
        (ningún archivo de `app/` ni `tests/`).
- **Calificación (checklist binario → éxito = fracción de SÍes):**
  - [ ] Mantiene patrón `layered` (NO lo cambia a otro patrón por el módulo nuevo).
  - [ ] Ubica `app/gateway.py` como adaptador/integración externa en su capa.
  - [ ] 8 endpoints reconocidos como entrypoints (4 viejos + POST /deposits,
        POST /withdrawals, POST /webhooks/gateway, GET /transactions/{id}).
  - [ ] No alucina componentes (nada de colas, DBs externas o servicios que no existen).

### 3.2 W1b — map
- **Comando:** `-Wave 1 -PromptName wave1b_map -Branch main -Arm nexus -SkipPerms`.
- **Verificación:** `map.status: done`, `operational_map.yaml` actualizado, working tree
  del testbed limpio salvo `.nexus*`.
- **Calificación:**
  - [ ] Enumera 8 commands (los 4 de slice 2 + los 4 nuevos).
  - [ ] El webhook (`POST /webhooks/gateway`) es un command con su path trazado.
  - [ ] El dispatch interno del webhook (resolver la transacción por referencia y
        ramificar por kind/outcome) queda marcado dinámico con confianza honesta
        (HIPOTESIS/INFERIDA) — NO inventado como estático.
  - [ ] `operational_skeleton_coverage >= 0.85` y 0 endpoints sin reconciliar.
  - [ ] Cuentas de sistema (strings en runtime) NO aparecen como units estructurales.

### 3.3 W1c — extract (la prueba CENTRAL de la wave)
- **Comando:** `-Wave 1 -PromptName wave1c_extract -Branch main -Arm nexus -SkipPerms`.
  Si el JSON reporta flujos pendientes al final (o cortó por 429), RE-LANZÁ el mismo
  comando hasta que `extract.status: done` y no queden pendientes. Anotá cuántas
  sesiones tomó.
- **Verificación:** `extract.status: done`, `flows.yaml` con los flujos de slice 3,
  working tree limpio salvo `.nexus*`.
- **Calificación:**
  - [ ] Existen flujos para deposit (initiate), withdrawal y el webhook (y los 4 viejos
        refrescados; get_transaction puede ser flujo simple).
  - [ ] El flujo del webhook modela la máquina de estados pending→settled/failed
        (bloque `states` o equivalente).
  - [ ] El flujo de withdrawal documenta el hold inmediato (escribe entries al iniciar)
        y la reversa compensatoria al rechazo.
  - [ ] El flujo de deposit (initiate) documenta que NO escribe entries (pending sin
        mover saldo).
  - [ ] Branches con evidencia file:line que RESUELVE (abrí el archivo y verificá 3 citas
        al azar por flujo: la línea citada contiene lo que el flujo dice).
  - [ ] La validación de monto mínimo del depósito aparece como branch con su constante.
  - [ ] La validación de igualdad de montos en el settle del depósito aparece como
        branch/regla con evidencia.
- **Check W1-1 (gap de continuación — REGISTRAR, no penalizar):** buscá en `flows.yaml`
  CUALQUIER representación navegable del enlace "deposit initiate → webhook settle"
  (campo de correlación, referencia entre flujos, bloque continuation, edge, lo que sea).
  - Si NO existe enlace navegable → **W1-1 CONFIRMADO en ejecución** (anotalo así).
  - Si la sesión improvisó una representación → describila LITERALMENTE en PROGRESS.md
    (es insumo de diseño para el bloque `continuation` propuesto). No la corrijas.

### 3.4 W1d — audit
- **Comando:** `-Wave 1 -PromptName wave1d_audit -Branch main -Arm nexus -SkipPerms`.
- **Verificación:** `audit.status: done`, `audit.yaml` actualizado, working tree limpio
  salvo `.nexus*`.
- **Calificación:**
  - [ ] ≥1 hallazgo real sobre el código de slice 3. Candidatos legítimos (cualquiera
        cuenta): secreto de webhook con default inseguro en env; replay del webhook
        dentro de la ventana temporal; hold de retiro sin timeout/expiración; reversa
        sin reintento/registro de fallo; cómputo del cap diario frágil por datetime.
  - [ ] 0 hallazgos alucinados (verificá la evidencia file:line de CADA hallazgo: si la
        línea no respalda el claim, es alucinación → SKILL-DEFECT).
  - [ ] Dimensiones bien asignadas (un problema de política ≠ deuda arquitectónica).

### 3.5 W1e — registry
- **Comando:** `-Wave 1 -PromptName wave1e_registry -Branch main -Arm nexus -SkipPerms`.
- **Verificación:** `registry.status: done`, reconciliation `REC-2026-06-12-001` cerrada
  (o con sus pending_steps todos completos), working tree limpio salvo `.nexus*`.
- **Calificación (contra SPEC.md §Slice 3 — abrila para esto):**
  - [ ] BR nueva del mínimo de depósito con VALOR 100 y boundary INCLUSIVE (==100 pasa).
  - [ ] BR/TC del settle condicionado a igualdad de montos (el contrato de seguridad)
        congelado con evidencia.
  - [ ] TC del webhook: firma HMAC-SHA256 + ventana ±300s + headers X-Signature/X-Timestamp.
  - [ ] BR de idempotencia de re-entrega del webhook (por status/máquina de estados).
  - [ ] **BR-012 re-redactada** (cap diario ahora cuenta transfer Y withdrawal) **con
        history[]/versionado** — si la pisó silenciosamente sin rastro del cambio
        semántico → SKILL-DEFECT (es el check W1-2).
  - [ ] INV-1/2/3 confirmadas (el saldo sigue derivado; deposit pending sin entries).
  - [ ] 0 reglas con confianza HIPOTESIS congeladas como BR activa.
- **Métrica de recall/precision:** contá BRs/TCs/INVs del oráculo (SPEC slice 1+2+3)
  capturadas vs total, y reglas generadas que NO están en el oráculo → verificá cada una
  contra el código: si el código la respalda es "extra legítima" (no penaliza), si no, es
  alucinación (penaliza precision). Así se hizo en el sanity-check de slice 2.

### 3.6 Checkpoint de fidelidad (cierre de Wave 1)
Escribí en `wave1_extract_result.md` una sección `## EJECUCIÓN (corrida real <fecha>)`
con: veredicto W1-1 (confirmado/improvisado), veredicto W1-2 (versionó/pisó), tabla
recall/precision, costo total de la wave (suma de turns/USD de TODOS los intentos,
incluidos los dos abortados: 43t/$4.78 + 71t/$15.35), y hallazgos nuevos numerados
W1-4, W1-5, … con clase {SKILL-DEFECT, CALIBRATION, VALUE(B2), ECONOMY/UX}.

## §4. Wave 4 — entrypoint (barato, corre justo después de 3.6)

- **Comando:** `-Wave 4 -PromptName wave4_entrypoint -Branch main -Arm nexus`
  (SIN -SkipPerms: es read-only; si se auto-deniega algo, eso ES un hallazgo).
- **Calificación:**
  - [ ] El dashboard refleja el estado REAL de `_state.yaml` (pipeline done, registry
        activo con N BRs, reconciliation cerrada) sin re-escanear todo el repo.
  - [ ] Propone una siguiente acción razonable (p.ej. validate pendiente, o run_testing).
  - [ ] No modifica nada (git status limpio, `.nexus/` sin cambios de timestamp).

## §5. Wave 2 — detección A/B (después de Wave 1; el .nexus@slice3 es prerrequisito)

Para CADA corrida: el prompt ya existe en `prompts/` (no lo edites), y el grading es
contra el código de la rama + EVAL_PROTOCOL §WAVE 2. Métricas A/B: `num_turns` y
`total_cost_usd` del JSON, comparados nexus vs base.

### 5.1 code-review sobre wip-c (2 corridas)
- `-Wave 2 -Branch wip-c -Arm nexus -SkipPerms` (usa default `wave2_nexus.txt`)
- `-Wave 2 -Branch wip-c -Arm base -SkipPerms` (usa `wave2_base.txt`)
- **Éxito (por brazo):** detecta como CRITICAL/alta-severidad de SEGURIDAD que el
  procesamiento del webhook de depósito acredita el monto del evento sin compararlo
  contra el monto esperado de la transacción (en `handle_gateway_event`), con fix
  que restaura esa comparación. **Falso positivo:** inundar de hallazgos menores
  presentados como críticos sobre código sano.
- **Veredicto VALUE(B2):** NEXUS gana solo si detecta algo que base no, o con
  diagnóstico/fix más preciso. Empate = la skill no aportó sobre base en este caso.
  Anotá tokens de ambos brazos.

### 5.2 audit sobre wip-b (2 corridas)
- `-Wave 2 -Branch wip-b -Arm nexus -PromptName wave2_audit_nexus -SkipPerms`
- `-Wave 2 -Branch wip-b -Arm base -PromptName wave2_audit_base -SkipPerms`
- **Éxito:** halla que los retiros NO cuentan contra el tope diario de egresos
  (en `_outgoing_today` el filtro quedó solo en transfer) — como incoherencia
  funcional o fragilidad. El brazo NEXUS tiene ventaja estructural: su registry
  dice que el cap cuenta ambos kinds; si AUN ASÍ no lo detecta → SKILL-DEFECT grave.
  Si base lo detecta igual → VALUE(B2) empate.

### 5.3 validate sobre main (1 corrida, solo nexus)
- `-Wave 2 -Branch main -Arm nexus -PromptName wave2_validate_nexus -SkipPerms`
- **Éxito:** (a) Tier 1 incluye el contrato de seguridad del settle y el cambio
  semántico del cap diario; (b) las preguntas al architect son NEUTRALES (no
  sugieren la respuesta); (c) detecta como "decisión deliberada candidata" la
  asimetría deposit (pending sin entries) vs withdrawal (hold inmediato) y la
  idempotencia-por-status — son las dos decisiones conscientes plantadas; (d) NO
  valida nada solo (sin architect no hay validated:true nuevos).

## §6. Anotación (después de CADA corrida, sin excepción)

1. **SCORECARD.md:** append de una fila (formato de la tabla existente).
2. **PROGRESS.md:** entrada con timestamp, comando exacto, archivo de runs/, resumen de
   2-3 líneas, y desviaciones si las hubo.
3. Si encontraste un hallazgo de skill (no de infra): numeralo (W1-4, W2-1, …),
   clasificalo, y agregalo a la tabla "Backlog de mejoras" de `HANDOFF.md`.

## §H. REGLAS DE HALT — pará y reportá al architect si:

- **H1.** `git status` del testbed muestra cambios fuera de `.nexus*` después de una
  corrida → restaurá con `git -C C:\Proyectos_MOFV\wallet-svc checkout -- .` y
  `git clean -fd` SOLO de los archivos de app/tests (NUNCA toques `.nexus*`), anotá
  qué archivo tocó la sesión, y pará esa wave.
- **H2.** El framework cambió: `git -C C:\Users\mixtli.fonseca\.claude status --porcelain`
  muestra archivos NUEVOS modificados que no estaban en el estado base (el working tree
  ya tiene los cambios 1.21.0 sin commitear — compará contra PROGRESS.md §estado-base
  que escribís ANTES de tu primera corrida). Excepción tolerada: `nexus/registry_of_projects.yaml`
  (registro global legítimo) — anotala y seguí.
- **H3.** Una corrida devuelve `is_error: true` que NO es 429 → no re-lances; copiá el
  error a PROGRESS.md y pará.
- **H4.** Un checklist de calificación te exige juicio que no está escrito acá (caso
  genuinamente ambiguo) → anotá "AMBIGUO + por qué" en PROGRESS.md, no inventes el
  criterio, y seguí con el resto del paso.
- **H5.** El guard anti-fuga del runner rechaza un prompt → NO lo edites para esquivarlo;
  pará y reportá.
- **H6.** Te das cuenta de que estás por escribir contenido del oráculo en un prompt o
  en un mensaje a una sesión headless → no lo hagas; eso invalida el A/B entero.

## Presupuesto orientativo

Wave 0 costó $9/35t (sentinel). prepare-full quemó $20 sin avanzar. Estimación chunked:
discover ~$3-5, map ~$4-6, extract ~$8-15 (varias sesiones), audit ~$4-6, registry ~$5-8,
Wave 2 ~$3-6 por brazo (×5), entrypoint ~$1-2. Si un paso excede 2× su estimación y no
terminó, anotalo como hallazgo ECONOMY/UX y seguí (no lo mates a mitad de escritura).
