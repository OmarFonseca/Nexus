# PRUEBA-A — criterios sellados ANTES de corregir

> **Nada corregido al escribir esto.** El commit de este archivo es el sello: cualquier cambio
> posterior a los criterios es visible en git y descalifica la prueba.
> Protocolo: `evaluation_protocol.md` **L3** en su forma final — los criterios de éxito se
> escriben y commitean antes de tocar una sola cita.

## Campo fijado (P0, cerrado)

**`C:/Proyectos_MOFV/asistente-voz` @ `59689ad`** — 174 archivos en `.nexus/`, remote
`git.seguritech.org:92/bigdata-seguritech/asistente-voz`, último commit 2026-08-24.

Los dos colaterales *high* que la instrucción puso como precondición **no lo eran**:

| Colateral | Resultado de P0 |
|---|---|
| `REGISTRY-ADV-ANCLADO-AL-CLON-EQUIVOCADO` | **FALSO**. El registry ya declara `repo_root: C:/Proyectos_MOFV/asistente-voz` y lista el otro clon en `otros_clones_locales`. Entrada **retirada** con su causa raíz: un `grep -rn "adv"` descartó la línea correcta —que no contiene esa cadena— y devolvió solo las menciones al clon viejo |
| `ADV-WORKTREES-INFLAN-CONTEO` | **ya mitigado**. `check_citas.py:58` excluye `.venv`, `worktrees` y `solo_temporal`. Conteo `[D]`: 14,093 → 1,674 (`.venv`) → 1,099 (worktrees) → 664 (`solo_temporal`). El 21× es de `.venv`; worktrees aporta ~1.5× |

## Remedio elegido (decisión del architect, 2026-08-26)

**Corrección quirúrgica de citas**, no re-extract. Razón medida: `flows.yaml` tiene **30
flujos**, la deriva está en **23 de ellos** (no concentrada), y `nexus-extract` procesa uno por
invocación con `requires: [nexus-map]` — que a su vez está anclado a 69 commits. El re-extract
literal es el pipeline completo de NEXUS, trabajo de varias sesiones.

**Riesgo del remedio, declarado antes de aplicarlo:** la corrección quirúrgica repara las citas
**sin re-derivar el comportamiento**. Si una regla del flujo cambió de fondo, la cita quedará
apuntando bien a código que hace otra cosa. **Esta prueba mide vigencia de citas, no
corrección del conocimiento**, y esa distinción va en el veredicto.

---

## Los cuatro criterios

### C-A1 — vigencia · *el criterio que decide la prueba*

| | |
|---|---|
| **PASA** | `vigente` con estimado puntual **>= 80%** **Y** piso del IC95 **por encima de 56%** |
| **FALLA** | cualquiera de las dos |

**Aritmética, fijada ahora:** la línea base dio 243/536 = **45%**, IC95 [188–298] = **[35%,
56%]**. El 56% es su techo. Exigir que el piso nuevo lo supere elimina el solape de intervalos:
sin solape no hay discusión sobre si mejoró.

Con muestra de 48 y p=0.80, el error estándar es 5.8% y el IC95 ±11.3% → **piso ≈ 69%**, que
supera 56% con holgura. **El criterio es alcanzable y exigente a la vez** (L3: una condición de
victoria debe ser ganable por construcción).

### C-A2 — deriva residual

| | |
|---|---|
| **PASA** | deriva residual en `flows.yaml` ≈ 0, y **cada caso residual explicado individualmente** |
| **FALLA** | residuales sin explicación caso por caso |

Adaptado al remedio quirúrgico: una cita reparada minutos antes no puede derivar salvo que la
reparación fuera mala. **Cada excepción es hallazgo**, no ruido tolerado.

### C-A3 — fabricación

| | |
|---|---|
| **PASA** | **cero** citas ambiguas **nuevas** en lo corregido — el check de P2 corre sobre la salida con 0 hits |
| **FALLA** | una sola cita ambigua introducida por la corrección |

Las 147 ambiguas viejas **fuera** de `flows.yaml` no cuentan (reparación reactiva, alcance ya
declarado). Las **88 de dentro de `flows.yaml` deben haber desaparecido**: si se toca la cita,
se toca bien.

### C-A4 — visibilidad · *re-interpretado por el remedio, y por qué*

**Conflicto declarado ahora, no descubierto después.** La instrucción pide que el parte de
guardia muestre `flows.yaml` a distancia ~0 tras el re-extract. Con corrección quirúrgica **no
hay re-extract**, así que `repo_hash_at_update` **no debe cambiar**: ese campo declara *contra
qué commit se derivó el conocimiento*, y el conocimiento no se re-derivó. Actualizarlo sería
falsear la procedencia — exactamente el defecto que esta prueba combate.

**Resolución sellada:** se introduce un campo **distinto y honesto**,
`citas_verificadas_at: <hash>`, que declara *contra qué commit se verificaron las citas*. Son
dos hechos distintos y merecen dos campos.

| | |
|---|---|
| **PASA** | `flows.yaml` lleva `citas_verificadas_at: 59689ad`, y el parte de guardia lo muestra junto a la distancia del ancla de extracción |
| **FALLA** | se toca `repo_hash_at_update` sin haber re-extraído, o la visibilidad no llega al parte |

---

## Consecuencia comprometida

| Resultado | Qué se hace |
|---|---|
| los cuatro en verde | veredicto **CORREGIDO** |
| **C-A1 falla** | se firma **CORRECCIÓN INSUFICIENTE con el número real**. **No** se re-muestrea hasta que salga, **no** se ajustan criterios, **no** se promedia. Se diagnostica por clase y se reporta qué remedio faltó |
| C-A2, C-A3 o C-A4 fallan | se reporta cuál y por qué; el veredicto global es INSUFICIENTE aunque C-A1 pase |

## Protocolo de re-medición (P4), sellado también

1. **Universo re-derivado** post-corrección — el conteo de citas cambia al reparar.
2. **Muestra fresca**, sorteada **después** de las correcciones, con el mismo diseño
   determinista y estratificado. **No se re-auditan las 48 originales**: quien corrigió sabe
   cuáles eran.
3. **Auditor separado del corrector**: la muestra nueva la audita un agente **sin el contexto de
   la corrección** — recibe la muestra, la definición de clases y la orden de verificar cada
   cita **por comando**. Cada «vigente» debe ser una enumeración verificada, no una lectura.
   **Residual declarado:** mismo modelo y mismo framework; baja un escalón el límite
   juez-no-ciego de la línea base, no lo elimina.
4. **Tabla por clase y por artefacto, nunca promediada** (L1), con IC95, al lado de la línea
   base.
