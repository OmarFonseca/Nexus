# SPEC-PARTE-BUG — plantilla de mapeo de impacto para la puerta «roto»

> **Tipo:** plantilla tipada de parte de exploración, especializada para bugs — extensión
> de `nexus-explorar`/`nexus-fix`, **no** skill nueva.
> **Estado:** parcialmente implementado. El estado real, medido, está en §5.
> **Convención:** `[D]` medido · `[I]` inferido · `[H]` hipótesis

## 0. Qué es y qué no es

Es el **formato del parte de exploración cuando la puerta es «roto»**, con estructura
específica de bug — causa raíz, propagación, radio de impacto, verificación del fix.

> ### Corrección de premisa — trayecto append-only
>
> **Estado 1 (spec original).** Se afirmó que el parte era *«la misma pieza que `nexus-fix` ya
> exige como precondición (piso L2)»*.
>
> **Estado 2 (medido, 2026-08-24).** `[D]` **Falso.** `nexus-fix.requiere` es
> `[bug_source_present, sentinel_freshness]`. Nunca exigió el parte, ni antes ni después de
> construirlo. Es la **segunda** premisa de esta spec afirmada sin barrer — la primera fue §5.
>
> **Estado 3 (la consecuencia, que va más hondo que la afirmación).** `[D]` `nexus-fix` declara
> **`no_runtime_execution: true`**: *no puede reproducir*. Y §1 de este formato exigía
> `reproducida: true`. **El parte le pedía a la skill que lo consume que violara su propio
> contrato.** No fue un desajuste de forma: el formato se diseñó **sin leer el contrato de su
> consumidor**, que es exactamente el defecto que el formato existe para impedir, cometido un
> nivel más arriba.
>
> **Corrección de doctrina, no de campo:** *reproducir antes de teorizar* es gate de **ACTUAR**,
> no de **CONJETURAR**. Coherente con la filosofía de `nexus-fix` —*conjetura primero y usa la
> investigación para matarla*—. El límite `no_runtime_execution` **no se relaja**: la réplica
> llega del **intake** (fuente que la trae adjunta) o de **`nexus-debug`**, que sí ejecuta.
> Ver la tabla sección → fase → dueño en §2b.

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

## 2b. Sección → fase → dueño: el contrato entre las skills de la puerta «roto»

El parte **no lo llena un actor solo**. Cada sección tiene dueño y momento, y el estado que
habilita. Esta tabla es canónica: si una sección se llena fuera de su fase, el parte miente
sobre quién midió qué.

| Sección | Dueño | Fase | Estado que habilita |
|---|---|---|---|
| **§1 réplica** | intake **o** `nexus-debug` | pre-`P.2` / debug | **`replica: pendiente` es admisible en MODO 1** |
| **§2-§7** diagnóstico + familia | `nexus-fix` MODO 1 | `P.4`-`P.5` | cierra `proposed` |
| **render + aprobación** | agente → architect | entre `proposed` y la acción | **L3 no avanza sin aprobación al render** |
| **§8** plan | `nexus-fix` MODO 2 | `P.9` | alimenta `feed_scope` |
| **§9-§10** regresión + familia re-verificada | `nexus-debug` + `nexus-correct` | evidencia → apply | `confirmed` exige **§10 re-ejecutado** |
| **`NO_REPRODUCIBLE`** | `nexus-debug` | la réplica falla | **terminal**: se corrige el registro, **jamás** se hace fix |

**Por qué `replica: pendiente` es admisible.** `nexus-fix` no ejecuta (`no_runtime_execution`).
Exigirle la réplica para conjeturar sería pedirle lo que su contrato le prohíbe — y peor,
empujaría a *declarar* una réplica que nadie corrió. El gate se mueve a donde hay poder de
ejecutar: **la aprobación L3 y toda acción** (`correct`, `apply`, cierre) exigen réplica `[D]`.

**Por qué `NO_REPRODUCIBLE` es terminal y de primera clase.** Cuando la réplica falla, el
trabajo que sigue **no es un fix**: es corregir el registro que declara abierto algo que no lo
está. Medido en el piloto 3/3 — un fix `proposed` cuyo cambio llevaba meses aplicado. Lleva su
evidencia de **AUSENCIA**: la réplica que falló, con salida vacía y `exit_code`.

**Sincronía con `fix_log` y `docs/bugs/` — el solape S5, formalizado.** Ambos **referencian**
el parte (ruta + estado); **no duplican** sus campos. Es la resolución que el manifiesto ya
había fijado para S5 —*«formalizar la sincronía como contrato de artefacto, no fusionar»*— y
esta tabla es ese contrato. Dos máquinas de estado sobre el mismo defecto pueden convivir si
una sola es dueña de cada dato.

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

## 4. «Mostrar antes de atacar» — el render es un PASO, no una cortesía

Al cerrar MODO 1, el agente **renderiza en la conversación**. No basta con que el archivo
exista: **«está en el parte» no es presentar.**

```
python nexus/tools/render_parte_bug.py <parte>.yaml --diagnostico
```

**Qué se pinta, mínimo:**
- el **árbol de §2** con `← CAUSA RAÍZ` marcado;
- **una línea de familia** de §6 — *«familia X, población N, M sin arreglar»* o *«sin familia:
  el barrido Y devolvió solo esta instancia»*;
- **§8, una línea por punto.**

| Nivel | Qué exige |
|---|---|
| **L2** | resumen de una pantalla. Se muestra, **no bloquea** |
| **L3** | **§1-§7 completo renderizado + la pregunta de aprobación.** La aprobación responde **a ese render** |
| **`NO_REPRODUCIBLE`** | también se presenta, **antes** de corregir el registro |

`feed_scope` exige el campo de aprobación en el parte para L3: sin él, no alimenta.

**No hay verificador mecánico de «¿pintó el árbol?», y es deliberado.** Aquí **el humano es el
gate**: un check no puede distinguir un render leído de uno ignorado. La primera
aprobación-a-ciegas **que duela** es la violación que promueve esto a mecánico — la misma
mecánica de `PROMOTION.md`, aplicada a un paso que hoy depende de la atención.

## 5. Estado del enforcement — MEDIDO, no supuesto

La versión original de esta spec declaraba *«todo con piezas que ya existen»*. Se barrieron
las cinco por comando el 2026-08-24: **dos existían, tres no.** La corrección se conserva
porque la premisa falsa es más instructiva que el error que habría causado.

| Pieza | Estado `[D]` |
|---|---|
| `procedencia_gate` valida las celdas | **construido y vivo.** Su primer disparo real fue sobre esta misma plantilla |
| `check_procedencia` valida estructura por nivel | **construido** — `verificar_parte_bug()`, con fixtures rojo y verde |
| `render_parte_bug.py` | **construido** |
| `puerta` en `_task_contract.json` | **construido.** Residencia ejecutable de las 4 puertas de `GUIA-PUERTAS.md` |
| `hooks/parte_bug_guard.py` — `puerta: roto` sin parte-bug válido | **construido y cableado.** **AVISA, no bloquea** |
| Hook post-diff (`diff ⊆ §8`) | **NO existe.** Ver `PARTE-BUG-SIN-GATE-DE-ENTRADA` en el ledger |
| `requires` de `nexus-fix` nombra el artefacto | **NO declarado, a propósito.** Declararlo sin mecanismo que lo verifique sería *declarado sin implementar* — el defecto que la escalera nombra. Se declara cuando el aviso se promueva a bloqueo |

### Por qué avisa y no bloquea

No es timidez: `hooks/PROMOTION.md` exige **≥2 avisos ignorados-y-dolidos** antes de promover.
Un guard que estrena bloqueando lo primero que ve se desactiva por fricción antes de haber
probado su valor, y un guard desactivado enforza **0%**. El aviso **es** el instrumento que
junta la evidencia para decidir el bloqueo — su métrica está en §6.

Se cableó en **PreToolUse** aunque hoy solo avise: si naciera en PostToolUse, promoverlo
exigiría **migrar de evento**, y esa migración es la que deja residuos huérfanos en
`settings.json` (B16). El evento se elige por donde termina el mecanismo, no por lo que hace
en su primera versión.

**Estado del lazo:** el formato ya no es solo *disponible y verificado* — está **sentado en el
flujo**: una tarea con puerta `roto` que edita sin parte-bug produce un aviso y un evento. Lo
que falta para el lazo cerrado completo es la tercera propiedad de la terna aplicada al
bloqueo: hoy **avisa** (su hallazgo se ve y se registra) pero **no muta el veredicto**. Eso es
deliberado y tiene criterio de salida declarado, no es un hueco.

## 6. Piloto — **3 de 3 corridos** · ciclo completo verificado en repo ajeno

> **VF (2026-08-24) — `BUG-SUITE-NO-COLECTA-CON-ENV-STRICT` en `adv`.** El ciclo entero:
> réplica → MODO 1 → render → aprobación → §8 → `feed_scope` → correct acotado → §10 →
> `CONFIRMADO`. **De 0 tests colectados a 10 224.**
>
> **Y §10 no confirmó el fix: lo extendió.** Al arreglar la primera guarda, la colección avanzó
> y **la segunda de la familia tomó su lugar** — mismo abort, mismos 0 tests. No disparaba
> antes porque la primera abortaba primero. El ledger de adv nombraba **una** guarda; §6
> devolvió **tres**; hubo que arreglar **dos**. Un fix a la instancia reportada habría dado
> «arreglado» con la suite todavía en cero. Detalle en
> `audit_ledger.yaml#VF-CICLO-COMPLETO-EN-REPO-AJENO`.

> **Bug 2 (2026-08-24) — `bash_write_policy`, el miembro grave.** Primero en **citar** una
> familia declarada en vez de reinventar el barrido: el piloto 1 pagó el depósito y el 2 cobró
> el beneficio. El testimonio —que aquí ya era un **hallazgo registrado en el ledger**, no un
> recuerdo— decía *"typo"*; la réplica encontró **cuatro** formas de apagar el bloqueo, y la
> más engañosa era `BLOCK_IN_SCOPED`: el valor correcto en mayúsculas. **Familia cerrada 3/3**
> en el mismo fix. La ronda de ajuste halló **un** falso positivo nuevo: el check exigía
> `familias.yaml` cuando la regla es *depositar en un artefacto versionado*, y este repo no
> tiene ese archivo. Detalle en `audit_ledger.yaml#SPEC-PARTE-BUG.piloto_bug_2_de_3`.
>
> **El lazo se verificó entero:** aviso → parte → aprobación → `feed_scope` enciende el
> contrato con §8 → `scope_guard` deniega lo que queda fuera. Sin construir enforcement nuevo.

> **Bug 1 (2026-08-24) — `CAMPO-DE-DOMINIO-RESTRINGIDO-SIN-VALIDAR`.** El testimonio nombraba
> **un** campo (`puerta`); §6 devolvió **tres**, y el más grave no era el reportado: un typo en
> `bash_write_policy` **apaga el bloqueo de Bash** en silencio, y nadie lo había nombrado nunca.
> La rama `fired` del guard quedó verificada con estímulo real. La ronda de ajuste presupuestada
> encontró **un** falso positivo, y su causa vale más que el fix: el fixture verde **lo ocultaba
> por coincidencia**. Detalle en `audit_ledger.yaml#SPEC-PARTE-BUG.piloto_bug_1_de_3`.

Sobre **3 bugs reales L2/L3** de un ledger poblado (este repo no tiene `familias.yaml`; `adv`
sí). Se corre **con `parte_bug_guard` encendido**: el aviso no es un añadido al piloto, es
parte del instrumento que el piloto mide.

| Métrica | Lectura |
|---|---|
| miembros de familia que §6 encuentra y el testimonio no nombraba | **el valor central** — cada uno es un defecto de clase que no llegó a producción |
| **veces que el aviso disparó, y qué se hizo después** | **la que decide el bloqueo.** Un `fired` seguido de escribir el parte es el gate funcionando; un `fired` ignorado con la familia viva después es una de las ≥2 violaciones que promueven a bloqueo. Sale de evlog (`actor=parte_bug_guard`), no de una impresión |
| celdas rechazadas por el gate | el anti-teatro trabajando; cero sostenido con prosa perfecta = auditar una muestra |
| costo de llenado honesto por nivel | si L2 cuesta lo presupuestado para L3, la tabla de §3 se recalibra |
| fixes cuyo §10 encontró miembros vivos post-fix | instancia-cerrada-familia-viva atrapada **antes** de declarar resuelto |

### Ronda de ajuste del check — presupuestada, no imprevista

Los **seis** falsos positivos que se corrigieron salieron del **fixture**: el molde y el caso
sembrado. Ambos los escribió quien conoce el check. **El parte real del primer bug del piloto
es el primer consumidor no fabricado**, y hay que esperar falsos positivos residuales de
clases que el fixture no sembró — formas de campo que a nadie se le ocurrió inventar porque
solo aparecen cuando el dominio es real.

Por eso: **una ronda de ajuste del check después del primer parte real es parte del piloto**,
con su propio tiempo asignado. Declararla ahora la convierte en un paso; descubrirla después
la convierte en una sorpresa que se lee como que el gate no servía. Cada falso positivo de esa
ronda se registra con su clase, igual que los seis primeros.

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
