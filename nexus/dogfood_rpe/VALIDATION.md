# Dogfood retrospectivo de nexus-rpe — Validación (G18.1)

```yaml
fecha: 2026-06-01
decision: KEEP (validada con ground truth)
metodo: ejecutar el algoritmo de rpe sobre los gaps originales de la remediación y
        comparar su plan contra el orden de buckets que YA se ejecutó y funcionó.
```

## Por qué este es un dogfood honesto

El escenario que rpe reclama servir — "≥8 hallazgos interdependientes donde la ordenación
naïve por severidad genera retrabajo" — es **exactamente** esta remediación (24 fixes,
familia epistémica + cross-cutting + sink de versión). Y tenemos **ground truth**: el orden
de buckets que el architect armó a mano ya se ejecutó sin retrabajo. Así que la pregunta es
falsable: *¿el sort topológico de rpe reproduce el orden que funcionó?*

## Resultado: 3 aciertos fuertes

| # | Lo que rpe produjo (sin saber la intención) | Ground truth (orden de buckets) | Veredicto |
|---|---|---|---|
| 1 | **Critical Path = ADR-020** (8 descendientes, el mayor subárbol) | El doc: "no se parchea skill por skill: requiere una decisión de diseño unificada — un ADR". ADR-020 fue la llave de toda la remediación. | ✅ rpe identifica la misma llave que el architect, derivándola solo de aristas H1 |
| 2 | **F-BUMP como sink (nivel 3, último)** vía H2 (re-estampa el version stamp de toda skill editada) | El bump 1.17→1.18 se aplicó al final, tras todas las ediciones, justo para evitar churn. | ✅ orden correcto por la razón correcta |
| 3 | **Serializa ediciones del mismo archivo** (G104→D5b1 en nexus-health; X2/X3 en headers) vía H2 | Se hicieron en pasadas separadas para no pisarse. | ✅ |

rpe también **colapsó correctamente** la familia epistémica (ADR-020 → D1..D5 como nivel 0→1)
y dejó los concretos independientes (G7.4, G9.3, G1.3-lock, monorepo) en nivel 0 paralelos —
igual que los buckets.

## Resultado: 2 hallazgos honestos (limitaciones reales de rpe)

### L1 — rpe modela *fix→fix*, no *decisión→información*
Los existenciales (F-G161 testing, F-G181 rpe) cayeron en **nivel 0** porque ningún *fix*
los bloquea. Pero en la realidad se resolvieron **al final**, porque la DECISIÓN keep/fold
necesitaba el deep-review completo. Las 6 heurísticas de rpe (H1-H6) son dependencias de
código/fix; **no existe una heurística de "readiness informacional"**. Para findings de tipo
*decisión*, rpe sub-ordena (los pone antes de lo que deberían).
→ *Mejora candidata:* heurística H7 "decision-needs-evidence" o un flag `is_decision: true`
   que fuerce al nodo a nivel ≥ max(audit findings que lo informan).

### L2 — el threshold de Critical Path (40%) es demasiado alto para grafos anchos
N=24, threshold = 9.6 descendientes. El nodo más conectado (ADR-020) tiene 8 → **ningún nodo
alcanza el umbral**, y rpe cayó al fallback ("nivel-0 con más descendientes"). El fallback dio
la respuesta correcta, pero el camino primario nunca dispara en una remediación ancha-y-chata
(muchas raíces independientes). El 40% (número mágico G18.4) está calibrado para grafos
profundos, no anchos.
→ *Feeds Bucket 2:* fundamentar o escalar el threshold por topología (p.ej. `max(0.4·N, top-k)`).
   El dogfood **encontró uno de los propios números mágicos de rpe** ejercitándola.

## Friction de invocación (ya conocida, confirmada)
rpe no puede correrse *literalmente* sobre esta remediación: su gate P.1 exige
`code_review_reports/ | reconciliation | testing_reports` dentro de un `.nexus/`, y el repo
del framework no tiene `.nexus/`. Se ejercitó el **algoritmo** (Fases 2-7), donde vive el valor.
No es un defecto a corregir — es el scope declarado de rpe (opera sobre proyectos modelados).

## Veredicto

**KEEP — validada.** rpe reproduce el orden que funcionó e identifica la misma llave
arquitectónica (ADR-020) que el architect eligió a mano, partiendo solo de las aristas
inferidas. Deja de estar "0 uso de campo": tiene un dogfood con ground truth. Los dos
hallazgos (L1 decisión-readiness, L2 threshold ancho) son mejoras incrementales, no
cuestionamientos a su existencia.

Artefactos: `findings.yaml` (entrada) · `plan.yaml` (salida del algoritmo) · este archivo.
```
```
