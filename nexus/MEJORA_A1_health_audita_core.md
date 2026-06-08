# MEJORA A1 — HEALTH audita CORE contra sí mismo
### Acción #1 del registro empírico · derivada del método (no de la propuesta original)
### Estado: especificada, lista para implementar · toca skill HEALTH → alto costo-de-error

---

## Qué cambió respecto al registro

El registro proponía un check `core_install_matches_canonical` que comparara el CORE instalado
contra una copia canónica. **El método lo refutó:** no existe una copia canónica externa
confiable, y crearla genera recursión (¿quién verifica el canónico?).

La mejora correcta —que sobrevivió al ataque— es **auditar CORE contra sí mismo**, sin copia
externa. Los tres síntomas de A1 (BOM, versión stale, secciones ausentes) son todos detectables
sobre el propio archivo. HEALTH ya hace esto para los SKILL.md; solo falta extenderlo a CORE.

Esto cierra además el hilo documental del bloque 6: *"nadie audita CORE contra sí mismo."*

---

## El parche: 3 checks nuevos en el bloque `objective_check` de HEALTH

Añadir al `objective_check` de `~/.claude/skills/nexus-health/SKILL.md`, con el mismo formato
que los existentes:

```yaml
  - rule: core_no_bom
    check: "~/.claude/nexus/CORE.md NO empieza con BOM (U+FEFF). El BOM reaparece tras ediciones
      en editores Windows y rompe el parsing del primer encabezado. Detección: primer byte del
      archivo != EF BB BF"
    severity_if_fail: important
  - rule: core_internal_version_consistent
    check: "toda mención de versión dentro de CORE.md coincide con su nexus_core_version
      declarado (frontmatter/cabecera). NO debe haber stamps stale (p.ej. 1.6.0, 1.7.0) en
      ejemplos de schema, títulos de sección o el layout §5. Excepción legítima: el ejemplo de
      versión de un BR (version: '1.0.0' en §15.4) NO es versión de CORE. Cierra el hilo H28
      (version-skew interno)"
    severity_if_fail: important
  - rule: core_canonical_sections_present
    check: "CORE.md contiene sus secciones canónicas esperadas: '## 13. Pre-fase de skill' (con
      §13.1 Header y §13.2 Concurrency consolidados), y el template §24.3 incluye 'Regla 0'
      (gate de confianza). Su ausencia indica un CORE stale/pre-corrección instalado sobre el
      corregido"
    severity_if_fail: important
```

**Por qué `important` y no `critical`:** los tres son problemas reales de integridad pero no
impiden que NEXUS opere (CORE sigue siendo leíble). `important` los reporta sin bloquear, que
es la severidad correcta para deuda de instalación. Si prefieres que bloqueen una auditoría,
súbelos a `critical` y añádelos a `failure_gates`.

---

## Dónde más tocar (coherencia de la skill)

1. **Bloque `outcome` (líneas ~36-44):** añadir el flag de que el chequeo de CORE corrió, p.ej.
   `- core_self_consistency_checked: true`, para que el outcome declare que se verificó.
2. **Fase de ejecución (la que corre los checks, ~P.3+):** la lógica de HEALTH debe leer
   `~/.claude/nexus/CORE.md` y aplicar los tres checks. HEALTH ya lo lee en P.1 (CORE check);
   aquí lo verifica además de leerlo.
3. **Tarjeta de Skill (Report):** los hallazgos de CORE aparecen como issues con su severidad,
   igual que los de los SKILL.md.

---

## Verificación de que la mejora funciona (test del check)

Para confirmar que el check detecta A1, correrlo contra el CORE que tenías instalado ANTES de
la reinstalación de T2.0:
- `core_no_bom` → debe FALLAR (tenía BOM).
- `core_internal_version_consistent` → debe FALLAR (tenía stamps 1.6.0).
- `core_canonical_sections_present` → debe FALLAR (no tenía Regla 0 ni §13 consolidado).

Y contra el CORE corregido v1.19.0 (el que entregamos): los tres deben PASAR. Si pasan sobre el
corregido y fallan sobre el viejo, el check discrimina correctamente.

---

## Límite honesto de esta mejora (M4)

[H] Esto previene la recurrencia **solo si HEALTH se corre antes de cada auditoría.** Si el
architect audita sin correr HEALTH primero, el CORE stale pasa desapercibido igual.
→ **Mitigación:** documentar "correr nexus-health" como paso 0 obligatorio de toda tanda de
auditoría (ya está en el checklist del plan maestro; reforzarlo).

[E] Los tres checks detectan exactamente los tres síntomas de A1 — verificable con el test de
arriba.

No resuelve el problema de proceso de fondo ("lo corregido no se copió a lo instalado"); lo
**detecta** cuando ocurre. Resolver el proceso requeriría un instalador con verificación, que es
otra mejora (más cara) — esta es la barata y de alto retorno.

---

## ENTRADA PARA `_decision_log.yaml`

```yaml
- id: DEC-20260607-A1
  decision: "HEALTH audita CORE contra sí mismo (3 checks: no_bom, internal_version_consistent,
    canonical_sections_present)"
  terreno: "modificar skill HEALTH — alto costo-de-error"
  metodos: [M1, M2, M4]
  veredicto: solida
  falsador: "que exista un canónico externo confiable que haga mejor el trabajo (refutado: no lo
    hay sin recursión) / que HEALTH no se corra antes de auditar (mitigado: paso 0 obligatorio)"
  hipotesis_clave:
    - "[H] previene recurrencia SI HEALTH se corre antes de auditar — reabre si se audita sin HEALTH"
  decision_architect: pendiente
  origen: "hallazgo empírico A1 (CORE instalado stale) + hilo documental bloque 6 (nadie audita CORE)"
```
