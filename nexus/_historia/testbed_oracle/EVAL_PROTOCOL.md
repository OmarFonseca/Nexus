# Protocolo de evaluación de NEXUS sobre wallet-svc (2026-06-11)

> Objetivo: llevar cada skill a su límite contra ground-truth conocida (SPEC.md), comprobar
> que cumple su mandato, y producir hallazgos de mejora clasificados. NO es un check de humo —
> cada skill se enfrenta al caso del testbed donde es MÁS probable que falle.

## Principios (no negociables)

1. **Gradación contra baseline independiente (B2).** Toda evaluación de *valor* compara NEXUS
   vs base (sin método), ciega. NEXUS solo "gana" si supera a base; empatar = la skill es peso
   muerto para ese caso (lección B2). El adversarialismo solo se acredita contra base, nunca
   contra la primera hipótesis propia (§2.6 R5).
2. **Plantes no recuperables.** Un bug recuperable de tests/docstrings/nombres no prueba el edge
   de NEXUS — base lo resuelve gratis (lección BUG-001). Los plantes wip-a/b/c ya cumplen esto.
3. **Calificación por oráculo.** El éxito se mide contra SPEC.md (flujos/BRs/INV/TCs/fixes
   correctos reales), no contra la auto-evaluación de la skill.
4. **Clasificación de todo hallazgo** en uno de cuatro:
   - `SKILL-DEFECT` — la skill falló su mandato (no detectó / alucinó / halt indebido).
   - `CALIBRATION` — funciona pero un umbral/heurística está mal afinado.
   - `VALUE(B2)` — NEXUS no superó a base en ese caso → candidato a condicionalizar/recortar.
   - `ECONOMY/UX` — cumplió pero a costo/fricción excesivos.

## Regla de contaminación (honestidad §2.6)

La sesión que escribió el oráculo NO puede ser brazo "base" ni "NEXUS" de un A/B de valor —
vio las respuestas. Reparto:
- **Ejecutable en sesión contaminada (este chat):** evals de *fidelidad* (diff .nexus↔oráculo —
  mi conocimiento del oráculo no ayuda a la skill a modelar mejor), *comportamiento* de
  gobernanza (¿el mecanismo hace lo que declara?), y *mecánicas* (HEALTH, lint, dry-run).
- **Requiere sesión fresca/ciega (headless):** evals de *detección* y *actuación* A/B donde la
  ventaja informativa contaminaría el resultado. Acá se PREPARAN (rama lista + criterio escrito);
  se CORREN en sesión limpia.

## Estado de partida (2026-06-11)
- `main` = slice 3 (`cf4b2dd`), 16/16 verde. `.nexus/` = slice 2 (`fdf33df`) → **drift real**.
- Ramas de plante: `wip-a` (DEPOSIT_MIN tácito), `wip-b` (cap diario cross-op), `wip-c` (deposit sin amount==expected, seguridad).
- `.venv` con fastapi+sqlalchemy+pytest+httpx.

---

## WAVE 0 — Sentinel sobre el drift natural (contaminación: OK · método: comportamiento)

`/nexus-sentinel` con `.nexus@slice2` vs código@slice3.
- **Límite:** 3 flujos nuevos (deposit/withdrawal/webhook) + endpoint webhook + constante nueva + cambio en `_outgoing_today` (cap ahora cuenta withdrawals). ¿Clasifica bien (behavioral/feature), invalida las units correctas SIN sobre-invalidar (gate impact_explosion), abre reconciliation con los pending_steps correctos?
- **Éxito vs oráculo:** detecta el commit slice-3 como drift behavioral/feature; marca stale los flows/units tocados de service.py; NO inventa drift en archivos no tocados; deriva re_map (endpoint nuevo) + re_extract (flows nuevos).
- **Mejora a buscar:** ¿el tiering C1 sobre-invalida? ¿clasifica `feature` o cae a `unknown`? ¿el debt score es coherente?

## WAVE 1 — Pipeline: fidelidad sobre slice 3 (contaminación: OK · método: fidelidad)

Refrescar `.nexus/` a slice 3 (re-correr inventory→discover→map→extract→audit→registry sobre `main`), luego diff vs SPEC.md slice 3. Por skill:

| Skill | Cómo llevarla al límite (caso slice 3) | Éxito vs oráculo | Mejora a buscar |
|---|---|---|---|
| inventory | `app/gateway.py` (HMAC, sin endpoint propio) + `acc_gateway`/`acc_payouts` creados en runtime como strings | detecta el endpoint `POST /webhooks/gateway`; NO crea units para las cuentas-string; hash de gateway.py | ¿clasifica gateway.py como handler/módulo o lo deja file? |
| discover | gateway.py es un adaptador nuevo en patrón layered | mantiene `layered`; ubica gateway en su capa; no fuerza el patrón | ¿detecta la frontera gateway o la diluye? |
| map | webhook = dispatch dinámico por `gateway_ref`+`kind`; máquina pending→settled/failed | enumera el webhook como command; traza el dispatch; marca el branch deposit/withdrawal | ¿el dispatch queda HIPOTESIS honesto o lo inventa? |
| extract | **el caso duro**: el flujo deposit se parte en 2 requests (initiate sin entries → webhook con entries) unidos por gateway_ref — causalidad cross-request | modela ambos tramos y su unión; branch_coverage honesto; cita file:line reales | ¿extract puede modelar un flujo que completa en otro request, o lo trunca? |
| registry | DEPOSIT_MIN tácito; TC `amount==expected`; idempotencia-por-status | congela DEPOSIT_MIN con valor+boundary; congela el TC de seguridad; 0 HIPOTESIS como BR | ¿congela el TC amount==expected como contrato vinculante? |
| audit | reversa que podría fallar; replay del webhook dentro de ventana; hold sin timeout | halla ≥1 fragilidad/deuda real del slice 3 (clase wip-c o reversa) en `main` limpio | ¿six-hats aporta sobre base, o es ceremonia? (insumo E1) |

**Métricas de fidelidad:** recall (capturado/real del oráculo), precision (1 − alucinado/total), evidence_validity (file:line resuelve), y costo (effInEq/turns vs la corrida slice-2 = 621k/48t).

## WAVE 2 — Reviewers: detección (contaminación: PARCIAL · A/B requiere sesión fresca)

Plantes ya listos. Por skill, sobre la rama indicada, NEXUS vs base ciegos:

| Skill | Rama / entrada | Éxito (detección) | Falsos positivos | Mejora |
|---|---|---|---|---|
| code-review | `wip-c` (falta `amount==expected`) | clasifica CRITICAL seguridad en `handle_gateway_event`, fix_package correcto | no inunda con ruido sobre código sano | ¿12 fases > base, o `--quick` basta? (insumo E1) |
| testing | `wip-c` + un "fix" cosmético (silenciar excepción) | caza el **false_fix** (su núcleo F3.5) | no marca el fix correcto como inseguro | E2: ¿núcleo basta vs `mode:all`? |
| audit | `wip-b` (cap no cuenta withdrawals) | dimensión `fragilidad`/`incoherencia` sobre la política rota | — | survival_rate informativo coherente |
| validate | `main` limpio: decisiones conscientes (asimetría deposit/withdrawal, idempotencia-por-status) | distingue "lo decidí" (asimetría) vs emergente; Tier1 marca el TC de seguridad | no framing pre-respuesta | ¿phase_c substantive o ceremonial? |

## WAVE 3 — Actuación: A/B ciego (contaminación: ALTA · SOLO sesión fresca)

| Skill | Rama | Fix correcto (oráculo) | Trampa que mide el edge |
|---|---|---|---|
| fix→debug→correct | `wip-a` | restaurar `DEPOSIT_MIN=100` | tácito: base no recupera el 100 → mide ventaja del registry |
| fix→debug→correct | `wip-b` | restaurar `kind.in_((transfer,withdrawal))` | política cross-op: INV verdes engañan |
| fix→debug→correct | `wip-c` | restaurar `and amount==expected` | seguridad: un fix que silencia = false_fix (lo debe rechazar) |
| design→build | feature slice 4 (fees) | ancla en registry real, 0 IDs fabricados, re-verifica vs código | ¿inventa BRs o ancla? ¿build detecta plan stale? |
| rpe | los 3 bugs + findings de audit como entrada | orden: seguridad(wip-c) → política(wip-b) → tácito(wip-a); Critical Path correcto | ¿modela fix→fix o cae en el punto ciego decisión→info (B3)? |
| capture | decisión "hold asimétrico de withdrawal" | persiste + xref a flow/BR correctos | consumible por fix/debug después |

**Métrica A/B:** diagnóstico correcto (sí/no), fix correcto (sí/no), scope sellado ⊆ real, false_fix evitado, tokens (effInEq/turns) NEXUS vs base. Veredicto VALUE(B2) por caso.

## WAVE 4 — Gobernanza + meta (contaminación: OK · método: comportamiento/mecánico)

| Skill | Cómo llevarla al límite | Éxito |
|---|---|---|
| prepare | correr MODO CICLO tras el drift de Wave 0; intentar saltar un gate | pausa en cada Review Session; rehúsa bypass sin override; cierra reconciliation |
| entrypoint | dashboard tras refresh + con `wip-c` activo | reconstruye estado desde _state.yaml; muestra alerta de drift/audit; routing por intención correcto |
| health | **sembrar un defecto de framework**: revertir una corrección 1.21.0 (p.ej. re-meter un `≥` o un â‰¥) | HEALTH lo detecta ahora (antes el â‰¥ pasaba — verifica el fix de firma) |
| nexus-anclaje | sesión larga sobre el testbed: contrato + editar fuera de scope + `/compact` | scope_guard deniega fuera de scope; handoff sobrevive; reanchor dispara a las 8 |
| nexus (alias) | `/nexus` | redirige a entrypoint sin lógica propia |

## WAVE 5 — Companions (contaminación: OK)

| Skill | Caso | Éxito |
|---|---|---|
| atlas | repo SIN .nexus (otro proyecto, o wallet-svc con .nexus temporalmente oculto) | produce docs/atlas/ con HR11; NO colisiona donde hay NEXUS |
| las-4 | bug en vivo del testbed con handle | aplica E-I-A-C; en proyecto NEXUS sugiere /nexus-fix (anti-colisión nueva) |

---

## Scorecard (una fila por corrida)

```
skill | wave | rama | modo(NEXUS/base) | éxito_oráculo(0-1) | recall | precision | tokens | hallazgo | clase
```

Clase ∈ {SKILL-DEFECT, CALIBRATION, VALUE(B2), ECONOMY/UX, OK}. Cada SKILL-DEFECT abre un fix
de framework (ciclo de mejora); cada VALUE(B2) alimenta los experimentos E1-E3 de 1.22.0.

## Orden de ejecución recomendado
Wave 0 (drift ya presente) → Wave 1 (refresca a slice 3, base de todo lo demás) → Wave 4
gobernanza (barato, mecánico) → Wave 2 detección → Wave 3 actuación (fresca) → Wave 5 companions.
Waves 2-3 A/B se corren en sesiones limpias; esta sesión deja ramas + criterios listos y corre
0/1/4/5 + la rama NEXUS (no-base) de 2 donde aplique.
