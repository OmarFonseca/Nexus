# SPEC-PARTE-BUG — plantilla de mapeo de impacto para la puerta «roto»

> **Tipo:** plantilla tipada de parte de exploración, especializada para bugs — extensión
> de `nexus-explorar`/`nexus-fix`, **no** skill nueva.
> **Estado:** parcialmente implementado. El estado real, medido, está en §5.
> **Convención:** `[D]` medido · `[I]` inferido · `[H]` hipótesis

## 0. Qué es y qué no es

Es el **formato del parte de exploración cuando la puerta es «roto»**: la misma pieza que
`nexus-fix` pide como precondición, con estructura específica de bug — causa raíz,
propagación, radio de impacto, verificación del fix.

No es una skill nueva, no es un documento paralelo al parte, y no es prosa libre: es una
plantilla cuyos campos están **tipados por clase de procedencia**, de modo que
`procedencia_gate` la valida mecánicamente. Sin ese tipado, la plantilla es un formulario
para llenar con plausibilidad — teatro con mejor formato.

**El parte-bug se escribe en YAML.** El Markdown es una **vista generada**
(`nexus/tools/render_parte_bug.py`), no una fuente paralela. La razón es dura: el gate solo
ve YAML —`procedencia_gate` matchea `_parte-*.ya?ml` y `check_procedencia` carga con
`yaml.safe_load`—, así que un parte-bug escrito en Markdown sería exactamente el formulario
que nadie valida. Y no hay camino de vuelta a propósito: un formato de presentación que
además es fuente termina divergiendo del que se valida, y entonces el gate mide una cosa y
el architect aprueba otra.

## 1. El principio: cada celda declara qué clase de afirmación es

| Clase | Ejemplos | Exigencia del gate |
|---|---|---|
| **ENUMERACIÓN** («cuántos», «cuáles», «todos») | matriz de impacto, otros consumidores, callers, flujos que comparten implementación | comando + salida; **el conteo y los nombres** declarados deben aparecer en la salida |
| **AUSENCIA** («no hay», «descartado», «no afectado») | flujos descartados, componentes no afectados | comando + `salida_vacia_declarada` + `exit_code` — «corrió y no encontró», jamás «no encontré» |
| **JUICIO** («por qué», clasificación) | causa raíz vs contribuyente, riesgo, tipo de defecto | prosa libre; el gate no lo toca — el juicio es del que diagnostica |

**Regla de oro:** §4, §5 y §6 son enumeraciones y ausencias, **nunca** juicios. Una fila de
«otros consumidores» sin su comando es inválida; un «flujo descartado» sin la salida que lo
descarta es la frase «7 guardas» otra vez.

**Cómo lo sabe el check.** Cada sección declara su naturaleza con `_clase` en la propia
plantilla; el check no la adivina. `juicio`, `plan` y `registro` eximen a los campos sueltos
de la sección — los bloques `procedencia` que aparezcan dentro se validan igual. Esto no es
una concesión: un gate que exige procedencia al diagnóstico es un obstáculo al diagnóstico,
y un obstáculo se desactiva.

## 2. Las once secciones y su ciclo de vida

**DIAGNÓSTICO (§1-§7) — lo que el architect ve y aprueba.**
`§1` resumen, con la condición **reproducida** y su comando · `§2` árbol con `← CAUSA RAÍZ`,
cuyos nodos salen del territorio explorado · `§3` mapa de propagación, con el punto de
quiebre `[D]` de la réplica · `§4` matriz de impacto (filas = enumeración, clasificación =
juicio; la fila «no afectado» es **ausencia**) · `§5` dependencias, enumeración pura · `§6`
radio de impacto — **la sección más importante** · `§7` causa raíz vs síntomas.

**PLAN (§8-§9) — con el diagnóstico aprobado.**
`§8` es `alcance.toco` en formato rico, e incluye la pregunta más valiosa del formato:
**¿alguien depende del valor actual?** Distingue *arreglar el valor* de *romper a quien
depende del valor*; un dependiente legítimo mueve el fix de lugar y genera la regresión
**negativa** de `§9`. `§9` lleva siempre el caso original, más uno por miembro de familia.

**CIERRE (§10-§11) — post-fix, antes de declarar resuelto.**
`§10` re-corre los resolvers: cada rama es un comando **re-ejecutado**, no una casilla
palomeada. **Un bug se cierra cuando la FAMILIA está verificada, no cuando la instancia pasa
su test.** `§11` declara `CONFIRMADO / PARCIAL / REQUIERE_INVESTIGACION` — PARCIAL con las
ramas nombradas vale más que CONFIRMADO por optimismo.

### §6 es donde el formato se gana el peso

«Flujos que comparten la misma implementación» **es la pregunta de familia**, y el
escalamiento L2→L3 lo dispara **la población que devuelve el resolver, no el juicio del
turno**. El check lo hace cumplir: población > 1 con nivel L2 es falla. Y si la familia no
existía, el barrido que la reveló **se deposita** en `familias.yaml` como su resolver — el
descubrimiento sobrevive a la sesión o no ocurrió.

## 3. Proporcionalidad — la plantilla completa NO es para todo bug

Imponerla a un typo mata el protocolo por fricción.

| Nivel | Secciones obligatorias |
|---|---|
| **L2** (bug funcional, piso de `nexus-fix`) | §1 (con réplica), §2, §5, §6 (al menos el resolver corrido), §8, §9 |
| **L3** (contrato compartido, estado común, prompt, esquema) | completa; el diagnóstico §1-§7 requiere **aprobación antes** del plan |
| **Escalamiento** | si §5/§6 revelan familia con >1 miembro o contrato compartido → **re-declara L3**. Nunca se degrada a mitad de tarea |

## 4. «Mostrar antes de atacar»

Lo que se presenta es **§1-§7 renderizado**, con el árbol de causa raíz al frente:

```
python nexus/tools/render_parte_bug.py .nexus/_parte-bug-<tarea>.yaml --diagnostico
```

Solo tras el visto bueno se escribe §8 y se toca código. Para L2 el diagnóstico se muestra
pero no bloquea — salvo que §6 haya encontrado familia, porque eso lo subió a L3 solo.

## 5. Estado del enforcement — MEDIDO, no supuesto

La versión original de esta spec declaraba *«todo con piezas que ya existen»*. Se barrieron
las cinco por comando el 2026-08-24: **dos existían, tres no.** La corrección se conserva
porque la premisa falsa es más instructiva que el error que habría causado.

| Pieza | Estado `[D]` |
|---|---|
| `procedencia_gate` valida las celdas | **construido y vivo.** Su primer disparo real fue sobre esta misma plantilla |
| `check_procedencia` valida estructura por nivel | **construido** — `verificar_parte_bug()`, con fixtures rojo y verde |
| `render_parte_bug.py` | **construido** |
| Hook pre-implementación (sin parte-bug → bloquea) | **NO existe.** Ver `PARTE-BUG-SIN-GATE-DE-ENTRADA` en el ledger |
| Hook post-diff (`diff ⊆ §8`) | **NO existe.** Mismo registro |
| `requires` de `nexus-fix` nombra el artefacto | **NO declarado, a propósito.** Declararlo sin mecanismo que lo verifique sería *declarado sin implementar* — el defecto que la escalera nombra |

**Consecuencia honesta:** hoy el formato **se valida cuando se escribe**, pero **nada obliga
a escribirlo**. El parte-bug es un artefacto disponible y verificado, no un paso forzoso.
Quien lo use obtiene la garantía completa; quien no lo use no encuentra resistencia. Esa
brecha es exactamente lo que cierran los dos hooks faltantes, y está declarada en vez de
disimulada.

## 6. Piloto — pendiente

Sobre **3 bugs reales L2/L3** de un ledger poblado (este repo no tiene `familias.yaml`; `adv`
sí). Métricas: miembros de familia que §6 encuentra y el testimonio no nombraba — *el valor
central, cada uno es un defecto de clase que no llegó a producción* · celdas rechazadas por
el gate · costo de llenado por nivel · fixes cuyo §10 encontró miembros vivos post-fix.

**Criterio bidireccional:** si en 3 bugs §6 nunca encuentra nada que el testimonio no
nombrara **y** el costo es sensible, la plantilla **se adelgaza** (no se abandona): §1 con
réplica, §6 y §10 son innegociables — son el corazón anti-instancia.

## 7. Límites declarados

- **La plantilla estructura el diagnóstico; no lo hace correcto.** Un juicio de causa raíz
  equivocado con procedencia perfecta en sus enumeraciones sigue equivocado. El gate verifica
  procedencia, no verdad.
- **Las familias por comportamiento siguen siendo territorio de lo declarado.** §6 encuentra
  lo que un resolver puede enumerar; la familia semántica sin resolver posible se declara a
  mano. La plantilla obliga a **hacerse la pregunta**, no garantiza la respuesta.
- **El árbol de §2 y el mapa de §3 son presentación.** Su valor es que el diagnóstico se vea
  de un vistazo. No sustituyen las tablas con procedencia — las resumen.
- **Nada obliga a usar el formato** (§5). Es la brecha más grande y la más fácil de olvidar.

## 8. Archivos

| Qué | Dónde |
|---|---|
| plantilla | `skills/nexus-explorar/assets/_parte-bug.yaml` |
| validación | `nexus/tools/check_procedencia.py` — `verificar_parte_bug()` |
| fixtures | `nexus/tools/fixtures/parte_bug_{verde,rojo}.yaml` |
| render | `nexus/tools/render_parte_bug.py` |
| gate | `hooks/procedencia_gate.py` |
