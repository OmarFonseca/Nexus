# NEXUS — Catálogo de funciones nuevas · Plan priorizado (RPE)

> **Documento de trabajo. NO canónico.** Fuente canónica = el repo commiteado.
> Esto es una propuesta para evaluar, no una decisión cerrada.
>
> **Contenido:** (1) el catálogo original del architect · (2) la priorización con el
> método de `nexus-rpe` · (3) anotaciones de reconciliación con NEXUS existente.
>
> **Nota de método (§2.6 garantía honesta):** la priorización aplica el *razonamiento* de
> `nexus-rpe` (Fix Dependency Graph → orden topológico → Critical Path), NO la skill literal:
> su precondición es ≥1 fuente de hallazgos (code-review/reconciliation/testing) sobre un
> proyecto con `.nexus/` modelado, y aquí el input son propuestas de feature en el repo del
> framework. Las anotaciones marcadas **[Claude]** son análisis añadido, no parte del catálogo original.

---

## 0. Marco: NEXUS tiene dos modos (hoy solo existe uno y medio)

| | **Mantenimiento** (lo que existe) | **Bootstrap** (lo que falta) |
|---|---|---|
| Dirección del conocimiento | código → conocimiento | reglas de negocio → arquitectura → código |
| ¿Cuál es la verdad? | el código commiteado | nada validado todavía: las reglas son input *sin verificar* |
| Hallazgo B2 aplica | Sí: valor = conocimiento persistente | No: aquí el aparato adversarial **sí** aporta |
| Riesgo dominante | drift entre mapa y repo | construir lo incorrecto correctamente |

**Consecuencias:**
- *¿Estructura para proyectos nuevos?* → No (greenfield). Bootstrap es la mitad faltante.
- *¿Y si las reglas de negocio están mal?* → En mantenimiento nunca importó (el código es la
  verdad). En bootstrap, las reglas son input sin validar → hace falta un **gate de validación**
  antes de volverlas canónicas.
- **Fase C / six-hats no está muerto, está mal archivado.** B2 lo degradó para mantenimiento
  rutinario. Validar reglas (contradicciones, huecos, ambigüedad, no-testeabilidad) es adversarial:
  su hogar es el gate de bootstrap. El "condicional" de B2 se vuelve trigger concreto:
  *modo bootstrap → dispara validación adversarial.*

> **[Claude] Matiz:** NEXUS ya tiene un bootstrap *parcial* — `nexus-design`/`nexus-build` (ADR-014)
> construyen función nueva que no existía. Lo que falta es el **bootstrap greenfield**: cuando *no
> hay codebase* del cual derivar y las reglas son el único input. No se construye el modo desde
> cero; se extiende design/build a "sin código previo". Por eso el título dice "uno y medio".

---

## 1. Catálogo y evaluación

Escala: Riesgo/Beneficio/Prioridad = Bajo / Medio / Alto.

| Función | Modo | Cómo se integra | Riesgo | Beneficio | Prioridad |
|---|---|---|---|---|---|
| `nexus-token-audit` | ambos | skill + instrumentación de hooks | Bajo | Alto (desbloquea la decisión de tokens) | **Alta** |
| `nexus-impact` | mant. | skill sobre MCP de grafo | Medio | Alto (blast radius real) | **Alta** |
| `nexus-trace` | mant. | skill: BR-XXX ↔ símbolos ↔ tests | Medio | Alto (operacionaliza trazabilidad B2) | **Alta** |
| `nexus-context-budget` | ambos | refactor de `nexus-anclaje` (inyección selectiva) | Medio | Alto (la palanca de tokens) | **Alta** |
| `nexus-refine-hu` | bootstrap | skill + (opcional) Jira MCP | Medio | Alto (puerta de entrada de trabajo nuevo) | **Alta** |
| `nexus-rule-validator` | bootstrap | skill que reusa six-hats / `abogado-del-diablo` | Medio | Alto (evita garbage-in canónico) | **Alta** |
| `nexus-bootstrap` | bootstrap | skill de scaffolding `.nexus/` + esqueleto | Medio | Alto (duplica el alcance de NEXUS) | Media |
| `nexus-bug-ledger` | ambos | `.nexus/bugs/` append-only + query | Bajo | Medio→Alto (anti-recurrencia + feedback) | Media |
| `nexus-map-sync` | mant. | skill de detección de drift | Medio | Medio (mantiene "living") | Media |
| `explain-area` | mant. | skill: responde desde conocimiento, no re-deriva | Bajo | Medio | Baja |

*(El detalle por función — reductor de tokens §2, cadena bootstrap §3, bug ledger §4, scaffolding §5,
MCPs §6 — vive en el doc original del architect; aquí se resume lo necesario para priorizar.)*

**Resumen de las palancas de tokens (§2 original):** offload estructural a grafo MCP (mata la
re-derivación "quién llama / quién depende") · inyección selectiva (`nexus-anclaje` inyecta solo lo
que el `_task_contract.json` necesita) · ruteo por tiers (mecánico→Haiku, profundo→Opus) ·
artefactos pre-compactados · disciplina de hooks (`UserPromptSubmit` inyecta en *cada* turno).
**Medir antes de cortar:** `nexus-token-audit` primero.

**Cadena bootstrap (§3 original):**
```
HU (Jira/texto) → nexus-refine-hu → reglas candidatas
                                        ↓
                            nexus-rule-validator  ← (six-hats vive aquí)
                                        ↓
                            reglas validadas (ahora sí canónicas)
                                        ↓
                                nexus-bootstrap → .nexus/ + arquitectura
```

**MCPs candidatos (§6 original):** CodeGraphContext (keystone: estructura como grafo) · Jira MCP
(entrada de HU) · Git/historial MCP (el *por qué*) · Neo4j (solo si DB viva). **Riesgo transversal:**
un grafo duplica lo que `.nexus/` ya tiene → dos fuentes de verdad. Mitigación: conocimiento como
markdown/JSON versionado, **proyectado** al grafo bajo demanda (estilo Graphify), no DB externa viva.

---

## 2. [Claude] Priorización — método `nexus-rpe`

### 2.1 Function Dependency Graph

```
[infra] CodeGraphContext (MCP grafo)   <- gated por: token-audit (su justificación es empírica)
1  nexus-token-audit        ROOT — sin dependencias (pura medición)
2  nexus-impact             <- CodeGraphContext
3  nexus-trace              <- CodeGraphContext + registry(BRs)  [parcial: ya hay evidence file:line]
4  nexus-context-budget     <- token-audit (medir antes de cortar) ; extiende §15.2 Sparse Loading
5  nexus-refine-hu          ROOT — sin dependencia dura (corre sobre texto/Jira)
6  nexus-rule-validator     <- refine-hu ; reusa motor six-hats (evaluation_protocol.md, ya existe)
7  nexus-bootstrap          <- rule-validator
8  nexus-bug-ledger         ~indep — integra con fix_log.yaml (ya existe)
9  nexus-map-sync           ~indep — solapa con SENTINEL (ya existe)
10 explain-area             <- conocimiento .nexus/ + se nutre de impact + bug-ledger (consumidor)
[pre] Reconciliación de overlaps   ROOT — precondición de diseño (ver §3)
```

### 2.2 Niveles de ejecución (orden topológico)

| Nivel | Nodos | Por qué acá |
|---|---|---|
| **L0** | `nexus-token-audit` · `nexus-refine-hu` · **reconciliación de overlaps** · (`nexus-bug-ledger`) | Sin dependencias. Arrancables en paralelo hoy. |
| **gate** | *decisión A/B con el dato del token-audit* | El audit decide si el keystone (grafo) se justifica. |
| **L1** | `CodeGraphContext` (eje A) · `nexus-rule-validator` (eje B) | Cada uno habilita su rama. |
| **L2** | `nexus-impact` · `nexus-trace` · `nexus-context-budget` (A) · `nexus-bootstrap` (B) | Consumen el nivel anterior. |
| **L3** | `explain-area` · `nexus-map-sync` | Consumidores / slot-in independiente. |

### 2.3 Critical Path

```
token-audit ──► [decisión A/B] ──► CodeGraphContext ──► { impact · trace · context-budget }
                                         ▲ máxima criticidad por topología
                                         (fan-out 3 + paga en ambos ejes, pero gated por el audit)
```

`CodeGraphContext` es el nodo de **mayor criticidad** (fan-out: gatea impact, trace y el ahorro de
tokens) y a la vez el de **mayor riesgo** (dependencia externa que puede duplicar `.nexus/`). Está
gated por `token-audit` → no puede ir primero. Esto **confirma con método** la secuencia del §7
original, no por intuición de keystone.

### 2.4 Hallazgos no-obvios

1. **`nexus-refine-hu` es una raíz libre.** No depende de nada (corre sobre texto pegado). Permite
   arrancar el **eje bootstrap en paralelo** con token-audit, sin esperar la decisión A/B. La
   secuencia lineal del §7 esconde este paralelismo.
2. **Falta un nodo: "reconciliación de overlaps" en L0.** Es una arista que *invalida trabajo
   downstream si se ignora* (en RPE, el peor tipo). Construir `rule-validator` sin fijar su frontera
   con `nexus-validate`, o `bug-ledger` sin su relación con `fix_log.yaml`, duplica fuente de verdad
   (§2 R2) y obliga a rehacer. Es **precondición**, no feature. Barata y crítica.
3. **CodeGraphContext concentra el riesgo, no solo el valor.** Gate duro: no se entra a L1-A hasta que
   el token-audit demuestre que la re-derivación estructural domina el gasto. Si no lo demuestra, el
   grafo cae de keystone a opcional y **el eje B (refine-hu → rule-validator → bootstrap) pasa a ser el
   Critical Path real.**

### 2.5 Plan ordenado

```
AHORA (L0, paralelo):   token-audit   +   refine-hu   +   reconciliación-de-overlaps
        │
        ├─ dato de tokens ──► decide si CodeGraphContext es keystone o opcional
        │
SIGUIENTE:  rama A → CodeGraphContext → {impact, trace, context-budget}
            rama B → rule-validator → bootstrap        (ya desbloqueada por refine-hu)
        │
DESPUÉS:    bug-ledger (integrado, no paralelo) · map-sync · explain-area
```

---

## 3. [Claude] Reconciliación con NEXUS existente (§2 R2 — una sola fuente de verdad)

Casi todas las funciones rozan reglas/artefactos que **ya existen**. Cada una debe declararse como
*"reusa/extiende X"*, no como capacidad nueva — si no, NEXUS acumula stores que se desincronizan
(el modo de fallo que originó el framework). **Estas fronteras son la precondición de L0.**

| Función propuesta | Ya existe en NEXUS | Frontera a fijar |
|---|---|---|
| `nexus-impact` | `impact_set` de SENTINEL (§10.1), derivado del grafo de evidencia sin grafo externo | El win es **abaratar la re-derivación estructural** (quién-llama-a-quién), no "NEXUS no tiene impacto". |
| `nexus-trace` | citas `evidence: file:line` (§8) + `flow_refs` / `test_coverage_status` (§21.2) | Operacionaliza traza ya dispersa; no la inventa. |
| `nexus-context-budget` | **Sparse Registry Loading Protocol (§15.2)** ya define carga selectiva para Capa K | Extiende §15.2 a la inyección de `nexus-anclaje`. Citar la doctrina, no recrearla. |
| `nexus-rule-validator` | `nexus-validate` (¿la regla fue decisión consciente?) + `nexus-audit`/six-hats | Gemelo de bootstrap de validate: rule-validator = **pre-canónico** (antes de `.nexus/`); validate = post-canónico (sobre BRs congeladas). |
| `nexus-bug-ledger` | `fix_log.yaml` + `structural_debts.yaml` + `nexus-capture` | Vista consultable sobre lo que fix/correct ya escriben — NO un tercer store paralelo. |
| `nexus-map-sync` | SENTINEL (motor del ciclo vivo, §10) | ¿Qué hace map-sync que SENTINEL no? Si nada → es SENTINEL; si algo → declararlo. |
| `CodeGraphContext` / Neo4j | `.nexus/` versionado (canónico) | Proyectar markdown→grafo on-demand; nunca DB viva paralela. |

---

## 4. [Claude] Decisión pendiente (§8) y recomendación

**¿Qué eje pesa más?** (A) abaratar NEXUS en proyectos actuales · (B) extenderlo a greenfield.

**Recomendación:** no es either/or al inicio. **Medí y arrancá `refine-hu` ya** (ambos son raíz),
y que el `token-audit` decida si el grafo (A) va primero o el bootstrap (B). El grafo es seductor
porque "paga en ambos ejes" — y esa es justo la clase de claim que el HVP (§2.3) te dice que
**confirmes con evidencia antes de actuar**. El primer commit real no es uno: son dos raíces en
paralelo + la reconciliación barata que evita rehacer.

**Costo que el catálogo no cuenta:** cada skill nueva = fila en CORE §16 + contrato §7/§7.1 + entrada
§5 + pasar el gate de consistencia + aparecer en el diagrama autogenerado. Anti-acreción (§19) es dura
por diseño. 10 skills = 10× ese impuesto → expansión a estadificar, no un sprint.

---

## 5. [Claude] Resultado empírico del nodo 1 — token-audit (2026-06-15)

Se construyó el motor `nexus/tools/token_audit.py` (read-only sobre los transcripts JSONL de
Claude Code; cero instrumentación — la medición es retroactiva). Medición sobre 129 transcripts /
41.2K turnos. **Dos hipótesis del catálogo quedaron REFUTADAS:**

| Hipótesis | Veredicto | Evidencia |
|---|---|---|
| Inyección de hooks NEXUS (`UserPromptSubmit`) = sospechoso #1 | **Refutada** | hooks NEXUS inyectan ~32K tok en TODAS las sesiones juntas |
| `nexus-context-budget` (refactor de inyección de `nexus-anclaje`) = palanca | **Refutada** | ataca ~0% del costo; las descripciones de las 22 skills suman ~3K tok |
| El grafo abarata la re-derivación estructural = gran win de tokens | **Debilitada** | la re-derivación no es el costo dominante |

**Dónde están los tokens (medido):** `cache_read` = 11.3B vs `output` = 61M → 99.5% es contexto
re-leído. El peso por turno (avg 280K, p90 685K) lo dominan: historia de conversación · `skill_listing`
completo (mayormente plugins, no NEXUS) · schemas MCP (~490K) · `task_reminder` del harness (~556K).
**Ninguno de los tres mayores es NEXUS.**

**Las dos cargas pesadas de NEXUS ya tienen mitigación funcionando:** CORE (~46-57K) se cachea una vez
por sesión (§13 P.1 session-cache); el registry lo sparse-loadean las 3 Capa K que lo requieren
(`validate`/`fix`/`design`, vía §15.2 — las otras 7 no cargan registry, es coherente).

**Conclusión:** NEXUS no es el problema de tokens. `nexus-context-budget` se **descarta con evidencia**.
La palanca real es **operacional, no de NEXUS**: deshabilitar plugins MCP no usados (vercel/gdrive
inyectan sus tool-schemas cada sesión) + disciplina de compactación. El keeper del nodo 1 es el
*instrumento de medición* (`token_audit.py`), no una skill nueva. → El valor de expansión está en el
**eje B (bootstrap)**, no en el eje A.

---

*Doc de trabajo · sesión 2026-06-14/15 · priorización estilo nexus-rpe + resultado empírico del nodo 1.*
