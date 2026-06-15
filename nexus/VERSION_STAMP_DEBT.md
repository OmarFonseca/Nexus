# NEXUS — Deuda de estampa de versión (declarada y aceptada)

```yaml
doc: version_stamp_debt
nexus_core_version: 1.23.0
declared_at: 2026-06-15
declared_by: cierre handoff §4-E
```

> Cierra el pendiente §4-E del `HANDOFF_sesion_2026-06-15.md`. `nexus-health` reporta como
> **informational** que varios archivos del framework declaran un `nexus_core_version` anterior al
> CORE actual (1.23.0). Esta nota **declara esa deuda de forma explícita** (la opción honesta del §4-E:
> "re-stamp con revisión de migración por-archivo, **o** se declara deuda aceptada explícita").

## Por qué NO se re-estampa en bloque (§2.6)

Re-estampar un archivo a 1.23.0 **afirma** que su contenido fue revisado y está alineado con ese CORE.
Hacerlo sin revisar la migración por-archivo sería una **falsa garantía** (§2.6). Por eso la estampa de
cada archivo sigue reflejando la última versión contra la que su contenido fue efectivamente alineado, y
el desfase respecto de 1.23.0 se **acepta como deuda conocida**, no se oculta ni se maquilla.

## Naturaleza del desfase

Los bumps entre la estampa de estos archivos y 1.23.0 fueron **predominantemente aditivos** y acotados a
CORE + skills nuevas (ver `migrations/MINOR_CHANGES.md`):
- **1.21.0** — consolidación post-auditoría F5 (items de CORE §-sección, regla ASCII §19, anti-fabricación §8).
- **1.22.0** — eje B (3 skills nuevas + §8 2ª excepción file:line + enum `project_mode` §6.4/§21.1).
- **1.23.0** — impact/trace (skills nuevas, **aditivo puro, sin cambios de contrato**).

Ninguno reescribió la semántica nuclear de los archivos de abajo; por eso su contenido es **funcionalmente
vigente** aunque la estampa quede atrás. La excepción (architecture_decisions.md) ya se re-estampó.

## Inventario de la deuda

| Archivo | Estampa | Estado | Nota |
|---|---|---|---|
| `architecture_decisions.md` | ~~1.19.0~~ → **1.22.0** | ✅ re-estampado | Su contenido avanzó hasta ADR-021 (1.22.0). 1.23.0 no agregó ADR (la decisión impact/trace se documentó en `DESIGN_nexus-impact-trace.md §Decision #1`, no como ADR). |
| `RULES.md` | 1.19.0 | deuda aceptada | Revisión por-archivo pendiente (1.21 tocó §19 ASCII / §8). |
| `framework_invariants.yaml` | 1.19.0 | deuda aceptada | Revisión por-archivo pendiente (1.21 enumeraciones Capa K). |
| `evaluation_protocol.md` | 1.19.0 | deuda aceptada | Six-hats sin cambios en 1.21-1.23; usado tal cual por rule-validator (1.22). Estampa atrasada, contenido vigente. |
| `error_templates.yaml` | 1.19.0 | deuda aceptada | Sin cambios detectados en los bumps. |
| `INSTALL.md` | 1.19.0 | deuda aceptada | Conteos de instalación pueden requerir refresh (25 canonical / 27 SKILL.md). |
| `coverage_ledger.contract.md` | 1.19.0 | deuda aceptada | Schema sin cambios por bumps aditivos. |
| `operational_map.contract.md` | 1.19.0 | deuda aceptada | Schema sin cambios por bumps aditivos. |
| `stack_profile.contract.md` | 1.19.0 | deuda aceptada | Schema sin cambios por bumps aditivos. |
| `reconciliation.contract.md` | 1.21.0 | deuda aceptada | Más reciente; sin cambios en 1.22-1.23. |

## Cómo saldar la deuda (cuando se quiera)

Re-stamp con **revisión de migración por-archivo**: por cada archivo, contrastar su contenido contra las
entradas 1.20→1.23 de `MINOR_CHANGES.md`, aplicar el cambio si la semántica se movió, y recién entonces
estampar 1.23.0. Hasta ese momento, esta deuda queda **aceptada y visible** — health la reporta como
informational, no bloquea ningún gate.
