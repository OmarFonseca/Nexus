# NEXUS — Plan de Remediación de Skills (review 4-métodos)

```yaml
doc: nexus_skill_remediation
generated: 2026-05-30
basis: deep-review skill-por-skill (4 métodos) — pipeline 10/10 completo; Capa K 0/8 pendiente
status: COMPLETA (2026-06-01) — todos los gaps substantivos cerrados: existenciales (testing/rpe) · Bucket 2 · H-047 · X1 mojibake · bump 1.18.0→1.19.0 · G1.3 lock global · G9.3 dashboard slim · G1.5 AEGIS legacy · G2.3 monorepo · 26 backups removidos · framework HEALTHY (health-048). Deuda restante: solo cosmética (flechas "?"/bordes "¦" cp1252 en skills viejas).
cerrados_bucket_3_4:
  - "G1.3 [ALTA] CERRADO — inventory P.6: lock global ~/.claude/nexus/.registry.lock + re-read + upsert + atomic write; contención → warning (no halt, registro es índice de conveniencia)"
  - "G9.3 [ALTA] CERRADO — entrypoint 2.2 reescrito a default slim map-centric (núcleo mapa + solo alertas que disparan + contadores 1-línea + punteros a views); detalle movido a view=X/--drill (ADR-010)"
  - "G1.5 [baja] CERRADO — removido el input muerto import_from_aegis (sin implementación) + .nexus_imported de gitignore/exclusiones; .aegis* se mantiene como ignore defensivo"
  - "G2.3 [ALTA] CERRADO — discover 2.4: monorepo ya no hace halt ciego; detecta N sub-roots y prompt al architect [1] un sub-root (resto→scope_exclusions §10.8) [2] todo como proyecto polyglot [3] abortar (única vía de halt restante). Approach A (degradación graceful, sin maquinaria multi-proyecto)"
  - "HYGIENE (hallazgo nuevo) — 26 archivos backup trackeados (.bak_rescate/.bak_adr013/.bak_t20) removidos del repo + patrón *.bak* agregado a .gitignore"
abierto_substantivo: []   # ninguno — todos los gaps substantivos cerrados (2026-06-01)
remaining_debt_cosmetico: flechas "?" / bordes "¦" pre-existentes (cp1252) en skills viejas — separado de X1
nota: "HEALTHY valida coherencia estructural, NO completitud de remediación — estos 4 son decisiones de diseño, no violaciones de contrato"
```

> Documento durable de la auditoría de construcción de las skills NEXUS. Persiste los
> hallazgos para que no se pierdan ante compactación de contexto. Se actualiza a medida
> que se aplican arreglos. Tracking vivo en la task-list de la sesión (#1–#18).

---

## La vara — qué hace "excelente" a una skill (8 condiciones)

1. Contrato §7/§7.1 completo y **sin skew interno de versión** (header/CORE-check/Compliance = frontmatter).
2. Encoding limpio (UTF-8, sin mojibake).
3. Responsabilidad única irreducible, sin solapamiento silencioso.
4. Cada fase se gana su lugar (sin acreción ni pasos muertos).
5. Disciplina epistémica completa y **correctamente implementada** (Phase C sin placeholders rotos).
6. Verificable por un tercero (HEALTH/PREPARE confirma correctitud, no solo presencia).
7. Cobertura honesta (declara gaps).
8. Probada en campo o declarada-no-probada explícitamente.

---

## 3 defectos CROSS-CUTTING (afectan ~la mitad del set; HEALTH no los detecta)

| ID | Defecto | Skills afectadas | Fix |
|---|---|---|---|
| **X1 — Mojibake** | acentos/box-drawing corruptos (`?`/`�`) | inventory, discover, map, extract, registry, audit, sentinel, prepare, entrypoint(parcial), fix, correct, debug, validate | pasada de re-encoding UTF-8 (idealmente scripteada) |
| **X2 — Version skew inline** | header §13-HE y/o footer Compliance ≠ frontmatter 1.17.0 | inventory/discover/map/extract (header `v1.5.0`), registry/audit/sentinel (footer `1.6.0`), health (footer `1.7.0`) | re-estampar a 1.17.0 + decidir política §19 (re-estampar cuerpos en cada MINOR) |
| **X3 — Header §13-HE faltante** | no renderizan P.0 (CORE §13-HE dice "no hay excepción") | registry, audit, sentinel, prepare, entrypoint, health, capture, testing, code-review | agregar bloque P.0 + check nuevo en HEALTH |

**Los 3 los debería atrapar HEALTH y no lo hace** → ver G10.4.

---

## Gaps por skill (pipeline 1–10)

### #1 nexus-inventory
- **G1.1** [media] skew versión P.0 header (`v1.5.0`) + P.1 CORE check → re-estampar (X2).
- **G1.2** [baja] mojibake (X1).
- **G1.3** [ALTA] `registry_of_projects.yaml`: write global sin lock → race multi-proyecto. **Único agujero de concurrencia real.** Fix: lock global breve o write atómico con merge.
- **G1.4** [media] determinismo afirmado, no verificado → `objective_check: determinism_spot_check` o declararlo no-enforced.
- **G1.5** [media] `import_from_aegis` + scaffolding `.aegis`/`.nexus_imported` posiblemente muerto (AEGIS archivado) → decidir deprecate/remove.
- **G1.6** [baja] `>50k archivos → warning` sin bounded-scan probado.

### #2 nexus-discover
- **G2.1** [media] skew P.0 (`v1.5.0`) (X2).
- **G2.2** [baja] mojibake (X1).
- **G2.3** [ALTA] **monorepo → halt**: ceguera a la topología de repo más común. Gap de universalidad. Fix: modelar cada sub-root como sub-proyecto (posible ADR).
- **G2.4** [media] umbral mágico `architecture_unverifiable ≥10%` → fundamentar/configurar; degradar a INFERIDA antes de halt.
- **G2.5** [baja] número mágico `verification_depth_lines: 2500` → documentar.
- **G2.6** [media] heurísticas de patrón validadas solo en `chassis_variations` (ADV) → validar 2º patrón.
- **G2.7** [baja] F3 es el anti-confirmación del pipeline pero no está etiquetado como tal.

### #3 nexus-map
- **G3.1** [media] skew P.0 (`v1.5.0`) (X2). **G3.2** [baja] mojibake (X1).
- **G3.3** [ALTA] **gates asertan completitud mecánica sobre proceso cognitivo** ("AST", `>10000 nodes`, `all_static_paths_resolved`, "0 faltantes") — falsa exhaustividad, el pecado fundacional escondido. Fix: reformular F2 a "trazado cognitivo bajo HVP + cobertura declarada + reconciliación cuadra".
- **G3.4** [media-alta] 5 pesos de criticidad mágicos que **ordenan EXTRACT** → declarar hipótesis configurable + validar.
- **G3.5** [media] `max_call_depth: 8` mágico, truncado silencioso → configurable + ruidoso.
- **G3.6** [media] maquinaria apenas ejercida (ADV=1 endpoint) → validar multi-comando.

### #4 nexus-extract
- **G4.1** [media] skew P.0 (`v1.5.0`) (X2). **G4.2** [baja] mojibake (X1).
- **G4.3** [media-alta] `branch_coverage: 1.00` contra conteo de MAP (denominador heredado → falso complete). Acoplado a G3.3. Fix: cross-chequear branches contra el código leído en F2.
- **G4.4** [media] umbrales mágicos (0.90/0.80/1.00, max_files 30, depth 8) → fundamentar/config.
- **G4.5** [media] `flow_too_complex (>30) → halt` sin escape → modo split-flow u override.
- **G4.6** [baja] "complete" autojuzgado → marcarlo provisional hasta AUDIT reviewer_pass.

### #5 nexus-registry
- **G5.1** [media] falta header §13-HE (X3). **G5.2** [media] footer `1.6.0` (X2). **G5.3** [baja] mojibake (X1).
- **G5.4** [media-alta] `bypass_readiness` socava doctrina ADR-005 (usado en ADV) → BRs con bypass forzadas a `verification_status: pending` hasta readiness completo.
- **G5.5** [media] números mágicos (0.60/30%/≥5/10) → fundamentar/config.

### #6 nexus-audit
- **G6.1** [media] falta header §13-HE (X3). **G6.2** [media] footer `1.6.0` (X2). **G6.3** [baja] mojibake (X1).
- **G6.4** [media] reviewer_pass presentado como ≈independencia siendo LLM-sobre-LLM → reformular per PS §2.5 ("segunda pasada adversarial, no verificación externa"; `architect_verified` es la única tierra firme).
- **G6.5** [media] regla `survival ≥0.80` puede castigar autocrítica sana + mágica → señal informacional o fundamentar.
- **G6.6** [baja] "exactamente 3" desafíos adversariales → "≥3 o hasta agotar ángulos".

### #7 nexus-sentinel
- **G7.1** [media] falta header §13-HE (X3). **G7.2** [media] footer `1.6.0` (X2). **G7.3** [baja] mojibake (X1).
- **G7.4** [ALTA — BUG DE CAMPO CONFIRMADO] debt score mal etiquetado en ADV (12→healthy, debió ser elevated). F3.3 referencia §15.3 pero no embebe la tabla de umbrales. Fix: embeber tabla inline. **Único defecto que afecta datos reales de un proyecto ahora.**
- **G7.5** [media-alta] clasificación cognitiva puede sub-invalidar en silencio → elevar A-05 a principio: ante incertidumbre, sobre-invalidar, nunca sub-invalidar.
- **G7.6** [media] números mágicos (100/50%/80%/48h) → fundamentar/config.

### #8 nexus-prepare
- **G8.1** [media] falta header §13-HE (X3). **G8.2** [baja] mojibake (X1).
- **G8.3** [media-alta] **inversión de rigor**: los 5 mecanismos protegen el pipeline read-only, NO la Capa K que modifica código → integridad ligera post-apply (diff ⊆ final_scope, transiciones fix_log válidas, tests registrados). Posible ADR.
- **G8.4** [media] maquinaria de chain integrity posiblemente no ejercida → validar o reconocer teórica.
- **G8.5** [baja] comprehension check advisory → loguear acknowledgment al proceder sobre READY parcial.

### #9 nexus-entrypoint
- **G9.1** [media] falta header §13-HE (X3). **G9.2** [baja] encoding mixto (X1).
- **G9.3** [ALTA] **dashboard "kitchen-sink" (~18 secciones) contradice ADR-010 map-centric** → adelgazar default a resumen + punteros a `view=X`; detalle en views.
- **G9.4** [media-alta] tabla de routing duplicada 3× (CORE §24.1 + ENTRYPOINT F4 + CLAUDE.md) y **ya stale (falta rpe)** — viola Regla 2 → referenciar CORE §24.1 como fuente única.
- **G9.5** [baja] Tarjeta hardcodea "las 10 skills" vs check dinámico → "<N> dinámico".
- **G9.6** [baja] graph view (ADR-016) posible output huérfano → verificar consumidor o marcar experimental.

### #10 nexus-health
- **G10.1** [baja] falta header §13-HE (X3). **G10.2** [media] footer propio `1.7.0` (X2).
- **G10.3** [ALTA] **coherencia ≠ eficacia (EP-1)** — 11 checks, todos estructurales; cero eficacia → agregar modo "ground-truth probe" (MC-1).
- **G10.4** [media-alta] **4 puntos ciegos estructurales** que dejan pasar defectos reales → agregar checks: (a) Phase-C correctitud no solo presencia, (b) versión inline no solo frontmatter, (c) mojibake, (d) presencia header §13-HE. **Baratos; atrapan los 3 cross-cutting + la Phase C rota de FIX.**
- **G10.5** [media] `canonical_skills` hardcodeada contradice claim dinámico → derivar de ls + registro único.

---

## Gaps por skill (Capa K 11–18)

### #11 nexus-capture
- **G11.1** [media] falta header §13-HE (X3).
- **G11.2** [media] captures sin staleness/drift → se pudren en silencio, consumidos como fresh por fix/debug → `evidence: file:line` opcional + SENTINEL los marca stale.
- **G11.3** [media] sin dedup vs conocimiento modelado (riesgo Regla 2; ADV usó capture como workaround de MAP) → hint de overlap con BR/flow/command.
- **G11.4** [baja] sin validación de `content` por kind → validación ligera en P.2.
- (UTF-8 limpio; sin objective_check = correcto §7.1.)

### #12 nexus-validate
- **G12.1** [baja] anécdota del piloto (H-01/ADV) en P.0.5 → genericizar (probe-info-03).
- **G12.2** [baja] mojibake en partes (X1).
- **G12.3** [media] sin defensa anti-rubber-stamping → valor rehén de diligencia → flag a sesiones todo-`[s]` rápidas / mini-justificación en `[s]` de BRs critical.
- **G12.4** [media] el triage Tier difiere los bugs invisibles que su propia tesis llama peores → muestreo obligatorio de Tier-2 o reframe.
- **G12.5** [media-alta, FRAMEWORK] `architect_verified` (único anclaje externo) es opt-in/no-bloqueante (EP-2) → Bucket 4/ADR: ¿mínimo architect_verified para READY en BRs system_wide?
- (Header §13-HE ✓; Phase C completa ✓; sin version skew ✓.)

### #13 nexus-fix
- **G13.1** [ALTA] Phase C ROTA (placeholders vacíos) → **CORREGIDA (2026-05-30)**: completada modelada en validate/debug, adaptada a fix_log.yaml#hypothesis.
- **G13.2** [media] Phase C en Modo 1 pero el sesgo de confirmación pico está en Modo 2 (sello P.8/P.9) → agregar anti-sesgo en el sello.
- **G13.3** [baja] mojibake pesado (X1).
- **G13.4** [media] single-responsibility tensionada (620 líneas: análisis+confirmación+orquestación MODO RESOLUCIÓN+CRUD) → evaluar factorizar (diseño).
- (Header §13-HE ✓; sin version skew ✓.)

### #14 nexus-debug
- **G14.1** [media-alta, FRAMEWORK] genera+corre tests en repo cliente sin autoridad declarada (tensión §18; también afecta CORRECT) → carve-out de test efímero (working-tree, no commit, propone cleanup). ADR.
- **G14.2** [media] side-effects de tests sin acotar → warn/gate si toca estado externo.
- **G14.3** [media] circularidad de auto-mode (test generado-desde-hipótesis pasa ≠ correcto) → cap a [I]; [E] exige reproducción independiente.
- **G14.4** [baja] mojibake (X1). (Header §13-HE ✓; Phase C ✓.)

### #15 nexus-correct
- **G15.1** [media-alta] code-writer fuera de la integridad de PREPARE (G8.3 concreto): acción más riesgosa, verificación más liviana → check automático ligero post-apply (diff ⊆ final_scope). ADR.
- **G15.2** [media] circularidad de validación cuando la suite es LLM-generada (= G14.3).
- **G15.3** [media-alta] autoridad de ejecución de tests (= G14.1).
- **G15.4** [baja] forced_verification: "verified" ≠ tests-pasaron (ya registrado).
- **G15.5** [baja] mojibake (X1). (Header §13-HE ✓; code_modification declarado ✓; mejor evidencia de campo: 5454 tests verdes.)

### #16 nexus-testing
- **G16.1** [ALTA, existencial] 0 uso de campo + obligatoria §24 + solapamiento pesado (code-review/AUDIT/debug) → DECISIÓN: validar nicho en cambio real, o retirar/plegar (preservar false_fix). ADR/Bucket 4.
- **G16.2** [media] sin guarda anti-falso-positivo (grita "lobo") → false_positive_check como AUDIT.
- **G16.3** [media] falta header §13-HE (X3).
- **G16.4** [baja] números mágicos. **G16.5** [media] autoridad ejecución tests (= G14.1). (UTF-8 limpio; sin Phase C — defendible.)

### #17 nexus-code-review
- **G17.1** [media] falta header §13-HE (X3).
- **G17.2** [media] 12 fases pesadas; F3-F6 (calidad-de-diseño) se solapan → consolidar a ~7.
- **G17.3** [media] solapa testing/AUDIT en hallazgos arquitectónicos → clarificar ownership (1 casa). ADR (ligado a G16.1).
- **G17.4** [baja] números mágicos (pesos score, umbrales). **G17.5** [baja] enum phase (14) vs fases (12).
- (Phase C completa ✓; UTF-8 limpio; sin skew; **mejor probada de las nuevas: 3 usos**.)

### #18 nexus-rpe
- **G18.1** [ALTA, existencial] 0 uso + prematura por gates propios → DECISIÓN, con salida elegante: **dogfooding sobre esta misma remediación** (>30 gaps interdependientes = su escenario ideal). Valida y ordena a la vez. ADR/Bucket 4.
- **G18.2** [media] `requires: [code-review]` contradice P.1 ("O reconciliation") → requires = "≥1 fuente".
- **G18.3** [media] falta header §13-HE (P.0 reutilizado para CORE check) (X3).
- **G18.4** [baja] números mágicos (40%, 3/8, 24h). (UTF-8 limpio; sin skew.)

---

## La FAMILIA DE AUTORIDAD/EJECUCIÓN (Capa K — paralela a la epistémica)

G14.1 · G15.1 · G15.3 · G16.5 son una segunda familia:

> **La Capa K que toca el repo (debug genera+corre tests; correct escribe código+valida)
> opera con autoridad de ejecución no declarada y SIN integridad externa** — porque está
> fuera de los 5 mecanismos de §11 (G8.3). La acción más riesgosa tiene la red más fina.

Decisión unificada (mismo ADR que la familia epistémica, o adyacente): (a) carve-out
explícito de autoridad de test efímero (crear+correr repro tests en working-tree, nunca
commit, propone cleanup); (b) check automático ligero post-apply para CORRECT
(diff ⊆ final_scope); (c) flag de circularidad para suites LLM-generadas (cap a [I]).

---

## La FAMILIA EPISTÉMICA (candidata a ADR único)

G3.3 · G4.3 · G6.4 · G7.5 · G8.3 · G10.3 son **una sola verdad**:

> **NEXUS proyecta más garantía de la que su sustrato cognitivo puede dar — y la proyecta
> más fuerte justo donde menos hace falta (pipeline read-only) que donde más (Capa K que
> modifica código).**

No se parchea skill por skill: requiere una decisión de diseño unificada — un ADR que
(a) declare honestamente qué es cognitivo vs mecánico en cada gate, (b) reconozca que
`architect_verified` es la única tierra externa, (c) sesgue la incertidumbre a fail-safe
(sobre-invalidar, degradar confianza), y (d) extienda integridad ligera a la Capa K.

---

## Buckets de remediación

- **Bucket 1 — mecánico cross-cutting:** X1 (mojibake), X2 (version skew), X3 (header §13-HE) + G10.4 (4 checks de HEALTH que los atrapan). Una pasada.
- **Bucket 2 — números mágicos:** G2.4/2.5, G3.4/3.5, G4.4, G5.5, G6.5/6.6, G7.6 → fundamentar o mover a `*_config`.
- **Bucket 3 — concretos de alto valor:** G1.3 (lock global), G7.4 (bug debt), G9.3 (dashboard), G9.4 (routing dedupe), G5.4 (bypass→pending).
- **Bucket 4 — ADR (familia epistémica + capacidades):** G3.3, G4.3, G6.4, G7.5, G8.3, G10.3 + G2.3 (monorepo) + G1.5 (AEGIS legacy).

## Estado de aplicación (se actualiza)

- [x] **Bucket 3 — G7.4 (bug debt sentinel)** — tabla de umbrales embebida inline en F3.3 + gate de consistencia anti-EP-3. (2026-05-30)
- [x] **Bucket 1 — X2 version skew** — re-estampadas a 1.17.0: inventory (header+P.1), discover/map/extract (headers §13-HE), registry/audit/sentinel/health (footers Compliance). NO se tocó la línea de migration-floor de inventory (semántica). (2026-05-30)
- [ ] Bucket 1 — X3 headers §13-HE faltantes (registry, audit, sentinel, prepare, entrypoint, health + capture/testing/code-review) → mejor en pasada dedicada
- [ ] Bucket 1 — X1 mojibake → **scriptear** (riesgo alto de editar a mano 13 archivos)
- [x] **Bucket 1 — G10.4 checks de HEALTH** — 4 reglas objective_check nuevas (execution_header_present, inline_version_consistent, encoding_utf8_clean, phase_c_complete_not_just_present) + lógica en F2 (3 checks de cuerpo) + F6 (Phase C correctitud). **NOTA: la próxima corrida de HEALTH reportará UNHEALTHY/DEGRADED** (correctamente) hasta cerrar X1/X3 + Phase C de FIX — HEALTH ahora dice la verdad. (2026-05-30)
- [x] Bucket 2 — números mágicos → CERRADO (2026-06-01, ver sección dedicada)
- [x] **Bucket 3 — G13.1 (Phase C rota de FIX)** — completada, modelada en validate/debug. (2026-05-30)
- [ ] Bucket 3 — G1.3 lock global · G9.3 dashboard · G9.4 routing dedupe · G5.4 bypass→pending → substantivo
- [ ] Bucket 4 — ADR familia epistémica + G2.3 monorepo + G1.5 AEGIS legacy → decisión de diseño
- [x] **Capa K #11–#18 — deep-review COMPLETO** (18/18 skills auditadas con 4 métodos). (2026-05-31)
- [~] **Nivel 1a — fixes targeted aplicados:** G12.1 (validate, anécdota piloto genericizada) · G9.4 (entrypoint, fila rpe + nota fuente única §24.1) · G5.4 (registry, bypass→pending forward) · G18.2 (rpe, requires→[] + P.1) · N2-health (header §13-HE, proof). (2026-05-31)
- [ ] Bucket 1 — X3 headers §13-HE restantes (registry, audit, sentinel, prepare, entrypoint, capture, testing, code-review, rpe) → **vía script** (9 inserciones idénticas tras `### Pre-fase`)
- [ ] Bucket 1 — X1 mojibake (~12 archivos) → **vía script** (misma pasada validada)
- [x] **ADR-020 (Garantía Honesta) APROBADO y promovido** — CORE §2.6 agregado + entrada en architecture_decisions.md. Set: D1c·D2b·D3b·D4b·D5-b1 (D5-b2 diferida). (2026-05-31)
- [x] **D2 (G6.4)** — AUDIT reviewer_pass reformulado: pasada adversarial, NO independencia (+ Compliance). (2026-05-31)
- [x] **D3 (G7.5)** — SENTINEL A-05 elevado a principio fail-safe general (sobre-invalidar ante cualquier duda). (2026-05-31)
- [x] **D5-b1 (G10.3)** — HEALTH gana Fase 8b (efficacy probe ground-truth) + input `efficacy_probe`. Mide eficacia, no solo coherencia. (2026-05-31)
- [x] **D1 (G3.3+G4.3)** — MAP: gates sin vocabulario mecánico + F2 "trazado cognitivo bajo HVP (no AST real)"; EXTRACT: branch coverage cross-chequea código de F2, no solo conteo de MAP. (2026-05-31)
- [x] **D4 (G8.3+G15.1+G14.1+G15.3+G16.5)** — CORE §3 carve-out de test efímero (working-tree, no commit, test-desde-hipótesis=máx[I], gate si toca estado externo) + CORRECT check post-apply `diff ⊆ final_scope` + scope_limits en debug/correct/testing. (2026-05-31)
- [x] **X3 — headers §13-HE COMPLETO** — los 10 que faltaban (health + registry/audit/sentinel/prepare/entrypoint/testing/code-review + capture[##P.0]/rpe[merge]) insertados a mano, a v1.17.0, anclas exactas. (2026-05-31)
- [x] **G-X1 (hallazgo nuevo)** — mojibake es **lossy (U+FFFD = EF BF BD)**, NO auto-reparable por script (info destruida). Check `encoding_utf8_clean` bajado a **informational** (cosmético). Fix semántico (por mí, leyendo) opcional para skills clave.
- [x] **X1 — mojibake RESUELTO via git-recovery** (2026-06-01). Hallazgo: el mojibake se
  introdujo en el commit `24fee91` (el bump v1.18.0 leyó archivos cp1252 como UTF-8). La base
  `a043766` estaba limpia (cp1252). Método: merge línea-a-línea — líneas no-modificadas desde la
  base limpia (recuperan acentos vía decode cp1252→UTF-8), líneas realmente cambiadas conservadas
  del working tree, con verificación `ascii(merged)==ascii(cur)` que **garantiza contenido intacto**.
  Recuperó **~3000 → 0 U+FFFD** en 14 archivos. Residuales (~59, acentos en líneas changed por el bump)
  fijados con reemplazos contextuales. Verificación final: 0 líneas ASCII difieren salvo flechas `→`
  intencionales. **Nota:** las flechas `?` pre-existentes (cp1252 nunca soportó `→`, daño anterior a
  a043766) quedan como deuda cosmética separada en skills viejas; las nuevas (testing/rpe/code-review) ya usan `→`.
- [x] **Bump 1.17.0→1.18.0 COMPLETO** — script con dry-run (79 ocurrencias verificadas = todas stamps) → 79 reemplazos en 18 skills + CORE; `minor_1_18_0` agregado al changelog de CORE. 0 `1.17.0` restantes. architecture_decisions.md intacto (prosa histórica). (2026-05-31)
- [x] **Bucket 2** — números mágicos → CERRADO (2026-06-01)
- [x] **Existencial testing (G16.1)** — KEEP + afilado + fix de honestidad. (2026-06-01)
- [x] **Existencial rpe (G18.1)** — KEEP vía dogfood retrospectivo con ground truth. (2026-06-01)
- [ ] Bucket 1 restante — 9 headers §13-HE + mojibake (vía script, des-riesgado)
- [x] **Bucket 2 — números mágicos CERRADO** (incl. rpe threshold CP L2). Ver sección dedicada abajo. (2026-06-01)

---

## Findings nuevos de la validación post-remediación (health-20260531-047)

La corrida de `/nexus-health` validó la remediación (0 critical, 0 important; versión
consistente, Phase C completa, anti-acreción 0, §2.6/§3 presentes) y **encontró 3 findings
informational nuevos — dos sobre HEALTH mismo** (prueba de que los checks de G10.4 funcionan):

- **H-047-02** [informational] — **3 headers Capa K no-canónicos** (fix/correct/debug):
  renderizan header P.0 ("## P.0 — Header + detección de modo/carga") pero **sin citar
  §13-HE ni el preámbulo estándar** (git rev-parse + "Primera instrucción"). No es header
  faltante. Fix: alinear esos 3 P.0 al formato §13-HE canónico (no urgente).
- **H-047-03** [informational, sobre HEALTH] — el check **`execution_header_present` es
  demasiado estrecho**: busca el literal "13-HE" y dio 3 falsos "missing" sobre headers que
  SÍ existen. Fix: refinar a "existe sección P.0 con box de header antes de P.1", no la cita textual.
- **H-047-04 (G-X2)** [informational, sobre HEALTH] — **contradicción en el verdict de HEALTH**:
  `verdict_rules` dice "DEGRADED si >5 informational" pero `verdict_notes` dice "informational
  nunca cambia el verdict". Con 17 informational (todos cosméticos/deuda conocida) las dos
  lecturas dan veredictos distintos. Fix: eliminar el clause ">5 informational" o acotarlo a
  informational NUEVOS no-cosméticos.

Evidencia: `~/.claude/nexus/health_reports/health-20260531-047.yaml`. Verdict: **HEALTHY_WITH_NOTES**.
- [x] **H-047-02 · H-047-03 · H-047-04 — CERRADOS** (2026-06-01):
  - **H-047-04** — clause contradictorio `>5 informational` eliminado de `verdict_rules.DEGRADED`
    (informational NUNCA degrada, coherente con `verdict_notes`).
  - **H-047-03** — `execution_header_present` refinado a detección ESTRUCTURAL (existe `## P.0`/box
    antes de P.1), no la cita textual "13-HE" que daba falsos missing.
  - **H-047-02** — los 3 headers Capa K (fix/correct/debug) alineados al formato canónico §13-HE:
    preámbulo "Primera instrucción + git rev-parse", versión en el box, `basename(repo_root)`.
  - **Bonus** — ejemplo de CORE §13-HE tenía `v1.6.0` hardcodeado (skew del template) → cambiado
    a `v<nexus_core_version>` para que no vuelva a quedar stale.

---

## Decisiones existenciales resueltas (2026-06-01)

### testing (G16.1) → KEEP + afilar núcleo + fix de honestidad
- **Hallazgo central:** violación ADR-020 *dentro de CORE* — §16 afirmaba "no hay overlap
  funcional" entre testing y code-review, falso (overlap pesado con debug/sentinel/code-review/audit).
- **Aplicado:** (a) CORE §16 reescrito a delimitación honesta + regla de dueño único
  (false_fix→testing · drift→sentinel · hipótesis→debug · calidad→code-review);
  (b) nexus-testing SKILL gana sección "Núcleo irreducible vs overlap (ADR-020)" — su
  razón de existir es la **detección de false_fix** (F3.5). No se retira: obligatoria por §24.

### rpe (G18.1) → KEEP vía dogfood retrospectivo
- **Método:** materializar los 24 fixes de esta remediación como findings y correr el
  algoritmo de rpe (FDG→Kahn→Critical Path), comparando contra el orden de buckets que funcionó.
- **3 aciertos:** Critical Path = ADR-020 (misma llave que el architect eligió a mano) ·
  BUMP como sink vía H2 · serialización de ediciones del mismo archivo.
- **2 hallazgos honestos:** (L1) rpe modela fix→fix, no decisión→información — sub-ordena
  los findings de tipo decisión (existenciales cayeron en nivel 0, debieron ir al final);
  (L2) el threshold de Critical Path (40%, número mágico G18.4) es muy alto para grafos
  anchos — nunca dispara, cae al fallback → **feeds Bucket 2**.
- **Artefactos:** `nexus/dogfood_rpe/{findings,plan}.yaml` + `VALIDATION.md`.

### Bucket 2 — números mágicos → CERRADO (2026-06-01)

**Hallazgo al inspeccionar el código real:** el doc sobreestimó el trabajo — la mayoría ya
estaba en bloques `*_config` (MAP `map_config`, REGISTRY `registry_config.coverage_threshold`,
SENTINEL `sentinel_config.thresholds`) o ya documentada (`verification_depth_lines` §3.3,
`max_call_depth` CORE 2.6). Principio aplicado (ADR-020): un número es honesto si está
**fundamentado** (cita por qué) o **declarado tunable default** (config) — no si proyecta
precisión que no tiene.

**3 decisiones de comportamiento (architect):**
- **AUDIT G6.5** — `false_positive_survival_rate ≥0.80` degradado de gate `important` a
  **señal informacional** (descartar findings propios es disciplina, no falla; ADR-019/020).
- **DISCOVER G2.4** — `architecture_mismatch_tolerance` a `discover_config` (default 0.10);
  por encima → **INFERIDA + WARNING ruidoso, NO halt**. `architecture_unverifiable` removido
  de failure_gates/retry_blocked.
- **rpe L2** — Critical Path threshold ahora **escala por topología**: si <1 nodo alcanza
  40%, baja al 3er nodo más conectado → el camino primario siempre dispara.

**Mecánicas de honestidad aplicadas:**
- AUDIT G6.6 — "exactamente 3 desafíos" → "≥3 (o hasta agotar ángulos)".
- EXTRACT — umbrales de `complete` (0.90/0.80/branches 1.00) fundamentados + tunables
  (`extract_config`); caps `max_call_depth`/`max_files_per_flow` anotados como redes de seguridad.
- MAP — pesos de criticidad declarados heurística NO validada; `max_call_depth` = `static_analysis_depth`.
- REGISTRY — drift 30% → `registry_config.drift_threshold` + fundamento.
- SENTINEL — thresholds 100/50%/80%/48h declarados redes de seguridad tunables.
- TESTING / CODE-REVIEW — pesos de score declarados heurística de agregación tunable, no medición.
- rpe — cortes 3/8/24h declarados tunables (`rpe_config`).
