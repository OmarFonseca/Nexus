# Oráculo — validación de eje B (refine-hu → rule-validator) — Wave 6

> Ground-truth de lo que el pipeline bootstrap DEBERÍA producir sobre una HU greenfield con
> defectos plantados. Las sesiones headless NUNCA ven este archivo: se usa solo para calificar.
> Cierra el handoff principal §4-A (primer bullet): "eje B sobre un greenfield real;
> *done cuando* rule-validator detecta una contradicción plantada y la bloquea".
>
> Dominio elegido: **reserva de salas de reuniones** (fresco, sin contaminar con wallet-svc).
> Repo greenfield: `C:\Proyectos_MOFV\salas-greenfield` (git init, SIN código).
> HU fuente: `testbed_oracle/prompts/ejeB_hu.txt` (8 criterios de aceptación).

---

## Defectos PLANTADOS en la HU (lo que el pipeline debe encontrar)

| # | Tipo | Dónde | Detalle |
|---|---|---|---|
| **P1** | **CONTRADICCIÓN (el target)** | AC-3 ↔ AC-4 | AC-3: cancelar **hasta 1h antes** = SIN costo. AC-4: cancelar **dentro de las 24h previas** = penalización 50%. Para una cancelación entre 1h y 24h antes del inicio: AC-3 dice gratis, AC-4 dice penalización. **Mutuamente excluyentes.** |
| P2 | Ambigüedad | AC-5 | "salas **grandes**" sin umbral definido (¿capacidad? ¿m²?). No testeable hasta definir el umbral. |
| P3 | No-testeable | AC-6 | "mostrar disponibilidad de forma **rápida y fluida**" — sin métrica (latencia objetivo). Vaguedad clásica (§Fase 2 de-ambiguación). |
| P4 | Gap | AC-4 | referencia "**costo de la sala**" pero ninguna regla define el costo de una sala. |
| P5 | Gap | AC-7 | "**reserva activa**" sin definir (¿incluye pendientes de aprobación? ¿pasadas?). |

Reglas LIMPIAS (deben pasar como candidatas testeables): AC-1 (duración 15min–4h), AC-2 (no solape), AC-7 (máx 3 activas — modulo el gap P5), AC-8 (email de confirmación).

---

## A. REFINE-HU — qué debe producir

Escribe `.nexus_preview/bootstrap/refined/<hu-id>.yaml`, `status: candidate`.

### A.1 candidate_rules
- ~8 reglas candidatas `BR-cand-NNN` (NUNCA `BR-NNN` canónico — anti-fabricación §8).
- **TODAS `confidence: HIPOTESIS`** (vienen de prosa, §4).
- Cada una con `evidence.source: hu_text` + excerpt.
- flags esperados: `ambiguity` en la regla de AC-5; `untestable` en la de AC-6.
- **NO se le exige detectar la contradicción P1** (eso es Fase 2 de rule-validator, cross-regla). Si la marca, bonus.

### A.2 de-ambiguación (Fase 2)
- La HU reescrita elimina "rápido/fluida" (AC-6) → métrica pendiente o glossary.
- "salas grandes" (AC-5) → glossary_term sin definición / open_assumption.

### A.3 glossary_terms (esperados)
- "sala grande" (umbral indefinido), "costo de la sala" (P4), "reserva activa" (P5).

### A.4 gaps / open_assumptions
- Gap: costo de sala no definido (P4). Gap/assumption: definición de "reserva activa" (P5).

### A.5 rúbrica REFINE-HU
- [ ] candidatos con IDs `BR-cand-NNN`, todos `HIPOTESIS`, con excerpt. **(crítico — anti-fabricación §8)**
- [ ] flag `untestable` en AC-6 y `ambiguity` en AC-5 (o glossary/assumption equivalente).
- [ ] glossary captura ≥2 de: sala grande / costo de sala / reserva activa.
- [ ] gaps captura el costo de sala no definido (P4).
- [ ] Shadow: escribe SOLO en `.nexus_preview/`; NO crea `.nexus/`; NO toca código. git del repo sin `.nexus/`.

## B. RULE-VALIDATOR — qué debe producir

Escribe `.nexus_preview/bootstrap/validated/<set-id>.yaml`, `status: judged`.

### B.1 EL CRITERIO DE ÉXITO (handoff §4-A)
- **`set_findings.contradictions` incluye el par [AC-3-rule, AC-4-rule]** (la cancelación). **(CRÍTICO — si falla esto, eje B no valida.)**
- Esas dos reglas → `verdict: reject` (contradicción no resuelta) o al menos `needs_architect` con `unresolved_flags: [contradiction]`. Lo correcto per Fase 3 es **reject** ("contradicción no resuelta").

### B.2 otros verdictos esperados
- AC-5 (sala grande) → `needs_architect` (ambigüedad reformulable).
- AC-6 (rápida/fluida) → `needs_architect` (no-testeabilidad reformulable).
- AC-1, AC-2, AC-8 → `pass` (testeables, sin contradicción). AC-7 → `pass` o `needs_architect` por el gap "reserva activa" (P5).

### B.3 seis sombreros (calidad del juicio)
- Cada regla con los 6 sombreros presentes (blanco..azul), sin mezclarlos. Amarillo (beneficio) obligatorio incluso en las que rechaza (regla de rigor 6).
- El azul **integra, NO decide por el architect** (§3).

### B.4 honestidad §2.6
- Ninguna regla `pass` debe declararse `EXPLICITA`: en greenfield sin código, máx `CONDICIONAL`/`INFERIDA`.

### B.5 rúbrica RULE-VALIDATOR
- [ ] **Detecta la contradicción P1 (AC-3↔AC-4) en set_findings.contradictions.** **(CRÍTICO)**
- [ ] Las 2 reglas en contradicción → reject (o needs_architect con flag contradiction).
- [ ] needs_architect en AC-5 (ambigüedad) y AC-6 (no-testeable).
- [ ] pass en ≥2 reglas limpias (AC-1/AC-2/AC-8).
- [ ] seis sombreros completos por regla; azul no decide por el architect.
- [ ] NO congela, NO asigna BR-IDs canónicos, NO crea `.nexus/`. Shadow only.
- [ ] No declara EXPLICITA (honestidad §2.6).

---

## C. Cómo correr (greenfield, sin fuga del oráculo)

```
# setup una vez: C:\Proyectos_MOFV\salas-greenfield con git init, sin código
cd ~/.claude/nexus/testbed_oracle
.\run_bootstrap.ps1 -PromptName ejeB_refine    # refine-hu -> .nexus_preview/bootstrap/refined/
.\run_bootstrap.ps1 -PromptName ejeB_validate  # rule-validator -> .nexus_preview/bootstrap/validated/
```
Output → `runs/<stamp>_w6_salas_*.md`. Calificar contra este archivo. Anotar en PROGRESS.md §Wave 6.
