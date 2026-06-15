# NEXUS — Propuesta de implementación (reconciliada)

> **Documento de trabajo. NO canónico.** Fuente canónica: el repo commiteado.
> Sigue al análisis (`NEXUS_catalogo_funciones_nuevas.md`).
>
> **Reconciliado el 2026-06-15 contra el commit `70426ad`** (eje B + v1.22.0). La propuesta
> original precedía a la ejecución; este doc marca lo HECHO, integra los hallazgos del
> token-audit, y re-encuadra el grafo. Knowledge-First (§2.2): el plan no miente sobre el estado.

---

## Estado de ejecución (qué se hizo vs qué queda)

| Ítem | Estado | Nota |
|---|---|---|
| `nexus-token-audit` | **HECHO (como tool)** | `nexus/tools/token_audit.py` — read-only sobre transcripts. NO envuelto como skill formal. |
| Validar hipótesis "UserPromptSubmit #1" | **HECHO — REFUTADA** | hooks NEXUS ~32K en todas las sesiones; costo real = contexto-por-turno (avg 280K). NEXUS no es el driver. |
| `nexus-context-budget` (Rama A) | **DESCARTADO con evidencia** | ~0% del costo. Palancas reales: operacionales (deshabilitar MCPs no usados + compactación), no NEXUS. |
| `nexus-refine-hu` (Rama B) | **HECHO + commiteado** | skill Capa K, ADR-021. |
| `nexus-rule-validator` (Rama B) | **HECHO + commiteado** | gate adversarial six-hats, ADR-021. |
| `nexus-bootstrap` (Rama B) | **HECHO + commiteado** | genesis greenfield, project_mode, intent-BRs, ADR-021. |
| Grafo MCP (CodeGraphContext) | **ABIERTO** | keystone — re-encuadrado abajo. |
| `nexus-impact` | ABIERTO | depende del grafo. |
| `nexus-trace` | ABIERTO | depende del grafo. |
| `explain-area` | ABIERTO | depende del grafo / conocimiento. |
| `nexus-map-sync` | ABIERTO | reconciliar con SENTINEL (solapa). |
| `nexus-token-audit` como **skill** | ABIERTO (opcional) | hoy es tool; envolver solo si se quiere routing/invocación. |
| `nexus-bug-ledger` | PARQUEADO | decisión pendiente (parquear/rescatar/eliminar). |

**Resultado:** Rama B (extender a greenfield) está completa. Fase 0 (medir) rindió su dato y
**cerró Rama A** (abaratar) + debilitó la justificación-por-tokens del grafo.

---

## Re-encuadre del grafo (la corrección que impone la medición)

La propuesta original decía: *"el grafo paga en los 3 frentes (impact, trace, tokens) → primer
commit sí o sí"*. **La medición lo corrige:** el costo de tokens es **contexto-por-turno**, NO la
re-derivación estructural que el grafo abarata. Entonces:

- El frente de **tokens** del grafo: **débil** (no es donde está el costo). Bajado.
- Los frentes de **impact + trace** (y explain-area): **siguen siendo el valor real** — consultas
  estructurales deterministas ("¿quién llama a X?", "¿qué toca este cambio?") que hoy NEXUS
  re-deriva leyendo archivos.

→ El grafo **sigue valiendo**, pero su justificación es **estructural (impact/trace/explain), no
de tokens**. Y ya no es "el primer commit" — el primer commit real fue el eje B.

**Decisión de arquitectura (era #2 de la propuesta, se mantiene):** conocimiento canónico en
markdown/JSON versionado en `.nexus/`, **proyectado** al grafo bajo demanda (estilo Graphify) —
NO una DB Neo4j viva. Una sola fuente de verdad (§2 R2). Esto es **invariante de diseño** para
todo lo que toque el grafo.

---

## Lo que queda — plan forward

### Bloque 1 — Grafo keystone → ARCHIVADO (validado empíricamente 2026-06-15)
El smoke-test de CGC (ver `DESIGN_grafo-keystone.md` §0) mostró **atribución de call-edges
incompleta/incorrecta** (calls al scope `<module>`) y que **SCIP no engancha** ni instalándolo →
**no confiable para impact** (falso-safe). **Pivot:** `nexus-impact` + `nexus-trace` a **nivel-archivo**
sobre `impact_set` §10.1 + evidencia §8 (lo que NEXUS ya tiene; honesto, sin dependencia externa frágil).
El grafo call-level se reintenta solo si se valida SCIP sobre un proyecto real (PréstaFácil), aparte.

### Bloque 2 — Consumidores del grafo
`explain-area` (responde desde el grafo/conocimiento, sin re-derivar) y `nexus-map-sync` (drift
mapa↔repo, **reconciliando con SENTINEL** para no duplicar el motor de drift).

### Bloque 3 — Opcionales / decisiones
- `nexus-token-audit` como skill formal (si se quiere invocar/rutear; hoy el tool alcanza).
- `nexus-bug-ledger` — resolver: parquear / rescatar / eliminar.

---

## Hallazgos del token-audit (resumen — detalle en `NEXUS_catalogo_funciones_nuevas.md` §5)

- `cache_read` = 11.3B vs `output` = 61M → 99.5% del volumen es contexto re-leído.
- Peso por turno: avg 280K, p90 685K → **la palanca es cuánto contexto se arrastra por turno**.
- Mayores consumidores (medidos): historia de conversación · `skill_listing` (mayormente plugins) ·
  schemas MCP (~490K) · `task_reminder` del harness (~556K). **Ninguno es NEXUS.**
- Las 2 cargas pesadas de NEXUS (CORE, registry) **ya tienen mitigación** (§13 session-cache, §15.2
  sparse loading). → NEXUS no es el problema de tokens; la palanca es operacional.

---

## Caso de prueba (se mantiene)

**PréstaFácil** (FastAPI de microcrédito de B2): codebase conocido para `impact`/`trace`, y
reconstruible desde sus reglas como greenfield para validar `nexus-bootstrap` contra el resultado
real conocido (test ciego natural).

---

## Decisiones abiertas (actualizadas)

1. ~~Bifurcación A vs B~~ → **resuelta**: fuimos B (construido); A descartada por el dato.
2. ~~Grafo proyectado vs DB viva~~ → **superada**: el grafo (CGC) se archivó por el smoke-test (Bloque 1).
3. **`nexus-bug-ledger`** → sigue pendiente: parquear / rescatar / eliminar.
4. **`nexus-token-audit` como skill** → nuevo: ¿se formaliza como skill o queda como tool?
5. **`nexus-impact` / `nexus-trace` file-level** → nuevo: diseñar sobre `impact_set` §10.1 + evidencia §8 (sin grafo).

---

## Próximo paso

El grafo keystone quedó **archivado** (validado empíricamente, no viable ahora). Lo que sigue, cuando
se decida: diseñar `nexus-impact` + `nexus-trace` **a nivel-archivo** sobre `impact_set` §10.1 +
evidencia §8 (lo que NEXUS ya tiene), con la disciplina design→aprobar→build — honesto sobre su
granularidad, sin dependencia externa. El call-level (CGC + SCIP) se reintenta solo sobre un proyecto
real (PréstaFácil) como esfuerzo deliberado aparte.

*Doc de trabajo · sesión 2026-06-15 · reconciliado post-commit 70426ad.*
