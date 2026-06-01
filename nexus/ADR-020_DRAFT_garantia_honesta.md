# ADR-020 (BORRADOR) — Principio de Garantía Honesta

```yaml
status: DRAFT — requiere decisión del architect (framework_authority)
propuesto: 2026-05-31
origen: auditoría de construcción 4-métodos (familia epistémica: G3.3·G4.3·G6.4·G7.5·G8.3·G10.3)
supersede: nada — extiende §2.3 (HVP) y §2.5 (Permanent Skepticism)
```

> Este es un **borrador para decisión**, no un ADR aplicado. Presenta 1 principio + 5
> sub-decisiones, cada una con opciones y una recomendación. El architect elige por
> sub-decisión (se puede adoptar un subconjunto). Nada se edita en CORE/skills hasta tu OK.

---

## Contexto — el hallazgo central de la auditoría

Seis gaps de seis skills distintas resultaron ser **una sola verdad**:

> **NEXUS proyecta más garantía de la que su sustrato cognitivo (un LLM razonando) puede
> dar — y la proyecta más fuerte justo donde menos hace falta (el pipeline read-only) que
> donde más (la Capa K que modifica código).**

Evidencia por skill:
- **G3.3 (MAP):** gates con vocabulario mecánico ("AST", "0 faltantes", `>10000 nodes`, `all_static_paths_resolved`) sobre un proceso que es cognitivo y por tanto falible.
- **G4.3 (EXTRACT):** `branch_coverage: 1.00` contra el conteo de MAP — denominador heredado, posible falso "complete".
- **G6.4 (AUDIT):** el reviewer_pass se presenta como "reflexión por otro" (sugiere independencia) cuando es LLM-sobre-LLM.
- **G7.5 (SENTINEL):** la clasificación cognitiva puede sub-invalidar en silencio → stale que *parece* sincronizado.
- **G8.3 (PREPARE):** los 5 mecanismos de integridad protegen el pipeline read-only y **excluyen la Capa K que escribe código** — rigor invertido respecto del riesgo.
- **G10.3 (HEALTH):** mide coherencia interna, nunca eficacia — "HEALTHY" significa "los archivos se referencian consistentes", no "el framework funciona".

El patrón no es un bug de una skill: es la **postura epistémica del framework**, hoy implícita y sobre-optimista. NEXUS nació para matar la "falsa sensación de comprensión" (ADR-001) — y la reintrodujo un nivel más arriba, en su propio vocabulario de garantía.

---

## Decisión propuesta — el Principio de Garantía Honesta

Agregar a CORE (nuevo §2.6, o extensión de §2.5) tres grados de garantía explícitos:

| Grado | Qué es | Quién lo produce | Vocabulario permitido |
|---|---|---|---|
| **MECÁNICA** | determinista, reproducible, verificable por terceros | INVENTORY (content_hash), reconciliación de conteo de endpoints (MAP 4.1b), diff de hash (SENTINEL detección) | "exhaustivo", "0 faltantes", "==" — permitido |
| **COGNITIVA** | mejor esfuerzo de razonamiento LLM, **falsable**, declara su cobertura | MAP (paths), EXTRACT (branches), DISCOVER (patrón), AUDIT (findings), SENTINEL (clasificación) | "cobertura declarada bajo HVP", "no se halló X en [scope]" — **prohibido** el vocabulario mecánico |
| **EXTERNA** | la única "verdad" no-LLM | `architect_verified` (§4.2), runtime observado (§4.1 niveles 1-3) | "verificado" — solo aquí |

**Reglas derivadas:**
1. Ninguna garantía COGNITIVA se presenta con vocabulario MECÁNICO.
2. La incertidumbre se sesga a **fail-safe** (sobre-invalidar, degradar confianza), nunca a optimismo.
3. La garantía EXTERNA es opt-in, pero su **ausencia se reporta como deuda**, no se esconde.

---

## Sub-decisiones (el architect elige cada una)

### D1 — Honestidad de las claims de completitud (G3.3, G4.3)
- **(a)** Status quo: mantener "0 faltantes / branch 1.00" mecánico.
- **(b)** Reformular todo lo cognitivo a "cobertura declarada bajo HVP".
- **(c) [RECOMENDADA]** Dos niveles: mecánico SOLO donde es mecánico (hash, reconciliación de conteo); cognitivo-honesto donde es cognitivo. EXTRACT cross-chequea branches contra el código leído, no solo contra el conteo de MAP.
- *Autoriza:* ediciones G3.3 (MAP F2 + exit_gates), G4.3 (EXTRACT F5).

### D2 — Independencia vs adversarialismo (G6.4)
- **(a)** Status quo: reviewer_pass = "reflexión por otro".
- **(b) [RECOMENDADA]** Reformular per PS §2.5: reviewer_pass = "segunda pasada adversarial estructurada, NO verificación externa". Declarar `architect_verified` como única tierra externa. (Ya está medio-admitido en §2.5; esto lo hace consistente.)
- *Autoriza:* edición G6.4 (AUDIT §9 + descripción).

### D3 — Sesgo fail-safe de la incertidumbre (G7.5)
- **(a)** Status quo: la clasificación solo halt si confidence < INFERIDA.
- **(b) [RECOMENDADA]** Elevar A-05 a principio general: ante incertidumbre de clasificación, **sobre-invalidar** (structural/behavioral por default), nunca sub-invalidar. El stale-que-parece-sincronizado es el pecado cardinal.
- *Autoriza:* edición G7.5 (SENTINEL F2).

### D4 — Integridad para la Capa K que modifica código (G8.3)
- **(a)** Status quo: Capa K totalmente fuera de §11 (solo architect-in-loop).
- **(b) [RECOMENDADA]** Check externo ligero post-apply: `diff ⊆ final_scope` + transiciones de `fix_log` válidas + tests registrados. Capa K sigue interactiva, pero el extremo riesgoso (escribir código) gana una red automática.
- **(c)** Extensión completa de §11 a Capa K (pesado, contradice la naturaleza interactiva).
- *Autoriza:* ediciones G8.3 (PREPARE o un verificador nuevo ligero), G15.1 (CORRECT post-apply), y la familia de autoridad G14.1/G15.3/G16.5.

### D5 — Medición de eficacia (G10.3) + estatus de architect_verified (G12.5/EP-2)
- **(a)** Status quo: HEALTH mide coherencia; architect_verified opt-in/no-bloqueante.
- **(b1) [RECOMENDADA]** Agregar a HEALTH un modo "ground-truth probe" (MC-1): tomar un flow de comportamiento conocido y verificar que el modelo de NEXUS lo predice. Es la capacidad ausente más importante del framework.
- **(b2) [decisión separada, más pesada]** Política de mínimo `architect_verified` para declarar READY en BRs `system_wide`. — *Recomiendo discutirla aparte; b1 no la requiere.*
- *Autoriza:* edición G10.3 (HEALTH nueva fase de eficacia).

---

## Los 4 métodos sobre el DISEÑO mismo del ADR

**M1 · Divide y vencerás.** El ADR = 1 principio + 5 sub-decisiones **independientes**. Se puede adoptar un subconjunto (p.ej. D2+D3 ya, D4 después). No es monolítico — esa es su fortaleza: bajo riesgo de adopción incremental.

**M2 · Abogado del diablo.** (1) **¿Es sobre-ingeniería de la honestidad?** Riesgo real: que NEXUS pase de "teatro de falsa-confianza" a "teatro de hedging" — todo "no se encontró evidencia de X en [scope]", ilegible. *Mitigación:* el grado MECÁNICO preserva el lenguaje firme donde corresponde; solo lo cognitivo se vuelve honesto. (2) **¿Reduce valor?** Un architect que pregunta "¿está 100% cubierto?" recibe "cognitivamente cubierto, N incertidumbres" — menos cómodo, pero **verdadero**. El propósito de NEXUS es verdad sobre comodidad (es su razón de existir). (3) **¿D4 rompe el modelo interactivo de Capa K?** No con la opción (b) ligera — el check es post-hoc, no orquestación.

**M3 · Seis sombreros.** ⚪ 1 principio + 5 sub-decisiones, adopción incremental, toca 6 skills + CORE. 🔴 se siente *el* trabajo de la auditoría — confrontar la postura epistémica del framework. ⚫ riesgo de hedging ilegible; D4 podría inflar; el cambio más profundo = más superficie de error. 🟡 mata la falsa-confianza de raíz; alinea el framework con su propio ADR-001; D5-b1 le da a NEXUS lo que más le falta (eficacia); incremental = seguro. 🟢 adoptar D2+D3 primero (baratas, alto valor, bajo riesgo), D1+D4+D5 después. 🔵 es la decisión correcta y madura; el único riesgo real (hedging) se controla con el grado MECÁNICO.

**M4 · Teoría de la hipótesis.** *Asume:* que el encuadre honesto **mejora** las decisiones del architect vs el encuadre cómodo. *Evidencia:* PS §2.5 ya tomó esta dirección y es coherente = **[I]**. Que no degrade a hedging ilegible = **[H]** — falsable: si tras D1 los outputs se vuelven inusables de tan hedge-ados, se revierte D1. *Falsador del ADR entero:* un caso donde la garantía cognitiva-honesta lleva al architect a una **peor** decisión que la garantía mecánica-optimista. No se halló tal caso en el análisis; el riesgo es de forma (legibilidad), no de fondo.

---

## Consecuencias si se adopta (todo o subconjunto)

- CORE gana §2.6 (Garantía Honesta) o extensión de §2.5. Bump MINOR.
- Autoriza las ediciones de skill: G3.3, G4.3, G6.4, G7.5, G8.3, G10.3 (+ familia autoridad G14.1/G15.1/G15.3/G16.5 vía D4).
- HEALTH gana fase de eficacia (D5-b1) — cierra el agujero de "coherencia ≠ eficacia".
- **Orden sugerido de adopción (por riesgo/valor):** D2 → D3 → D5-b1 → D1 → D4. (b2 aparte.)

## Recomendación global

**Adoptar el principio + D1(c) · D2(b) · D3(b) · D4(b) · D5-b1.** Diferir D5-b2 (política architect_verified-para-READY) a una conversación propia. Es la postura honesta, incremental y de bajo riesgo — y es, literalmente, NEXUS aplicándose a sí mismo el principio que predica.
