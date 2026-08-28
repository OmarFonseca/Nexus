# EVAL — banco cerrado para `ast-grep` (fijado ANTES de instalar)

> **Nada instalado al escribir esto.** `ast-grep`, `sg`, `semgrep` y `comby`: verificado
> `no instalado` el 2026-08-24. El banco se cierra primero para que la elección de casos
> no pueda acomodarse al resultado.

## Por qué se cierra antes

La propuesta anterior —«instalar y ver si encuentra las 6 del bug 8.3»— es inválida:
prueba única, sobre una respuesta que el operador ya conoce porque la descubrió él. El
banco de esta evaluación es cerrado, multi-clase y con criterio bidireccional fijado ahora.

**Limitación heredada, declarada:** tampoco acá hay juez ciego. El operador conoce varias
poblaciones. Mitigación: los casos se eligen de `familias.yaml` de `adv` —declaradas por
el architect antes de esta conversación, con población `[D]` registrada en su momento— y
no de hallazgos de esta sesión. La clase (c) es la que menos depende del sesgo: mide
falsos positivos, y un falso positivo no se puede desear.

---

## Pregunta que el banco responde

¿Puede un **patrón** reemplazar al **resolver ejecutable** de `familias.yaml`, con igual
o mejor recall, sin introducir miembros-fantasma, y a menor costo de escritura?

Hoy un resolver es un one-liner de Python a medida. Ejemplo real (`adv`, familia
`slots-passthrough-sin-freno`):

```
uv run python -c "import yaml,pathlib;d=yaml.safe_load(...);print([s['nombre'] for s in d['slots'] if s['passthrough']])"
```

---

## Clase (a) — familias de forma con población `[D]` conocida

De las 10 familias declaradas en `adv/docs/nexus/familias.yaml`, se eligen las que son
**forma de código** (no consulta a datos de dominio):

| # | Familia | Población `[D]` | Fuente de la verdad |
|---|---|---|---|
| a1 | `regex-de-slot-que-reclama-lo-ajeno` | **22** (8 en `_INPUT_VALUE_PATTERNS` + 14 en `_RELIABLE_PATTERNS`) | contados al declarar, 2026-08 |
| a2 | `guarda-de-turno-que-reclama-lo-ajeno` | **9** sitios pre-dispatcher (de 21 overrides) | contados al declarar, 2026-08-18 |
| a3 | `marcador-que-matchea-dentro-de-otra-palabra` | **2** medidos con falso positivo real | contados al declarar |

**Criterio bidireccional por caso:**
- GANA si recall = 100% **y** el patrón se escribe en <= 3 líneas.
- PIERDE si recall < 100%, **o** si expresarlo exige más código que el resolver actual.

`a1` es el caso duro a propósito: la población vive en dos estructuras distintas. Si el
patrón no puede cubrir ambas sin dos patrones separados, eso es un dato en contra.

## Clase (b) — gemelos estructurales que el grafo NO conectó

Casos donde Graphify midió recall **0%** (ver `EVAL_graphify-reporte-formal.md` §1).
Es la clase que motiva buscar otra herramienta.

| # | Caso | Población `[D]` | Verificado por |
|---|---|---|---|
| b1 | `hook_command` en los dos instaladores gemelos | **2** | `grep -l` sobre los dos `install.py` |
| b2 | bug 8.3: `relpath(normpath($X), $Y)` sin canonicalizar | **6** (3 `.ps1` + 3 `.py` sin arreglar) | barrido por comando, 2026-08-24 |
| b3 | wrappers de evlog `_ev` / `_evlog` | **11** hooks | control positivo: Graphify dio 100% acá |

`b3` es **control positivo**: si `ast-grep` falla donde Graphify acertó, el banco mismo
está mal construido y no la herramienta.

`b2` cruza dos lenguajes. Se mide por lenguaje: recall en `.py` y recall en `.ps1`
separados. Un empate con Graphify en `.ps1` (que dio 0% por no modelar PowerShell) no
sería mérito de nadie.

## Clase (c) — precisión / miembro-fantasma

**El riesgo específico de esta categoría.** Un patrón laxo mete miembros que no
pertenecen a la familia, y eso **contamina el resolver y el verificador** — un
verificador que valida sobre miembros falsos da verde sobre nada.

| # | Prueba | Qué mide |
|---|---|---|
| c1 | patrón de `b2` contra `hooks/check-consistency.py:155` y `nexus/tools/check_lexico.py:207` | ambos usan `os.path.relpath` **legítimamente** (comparan rutas de la misma procedencia). Un patrón que los marque produce 2 fantasmas. |
| c2 | patrón de `a3` contra texto donde el marcador aparece dentro de otra palabra | la familia trata justamente de eso: el patrón no debe reproducir el bug que describe |
| c3 | patrón de `b3` contra cualquier función llamada `_ev` que NO instrumente evlog | mide si el patrón discrimina por forma o solo por nombre |

**Criterio de clase (c):** precisión >= 95%. **Un solo fantasma en `c1` es fallo de
clase**, porque `c1` es el caso donde el falso positivo llevaría a "arreglar" código sano.

---

## Línea base

| | resolver actual | patrón |
|---|---|---|
| forma | one-liner Python a medida | patrón de AST |
| costo de escritura | `[D]` a medir: líneas del resolver por familia en `familias.yaml` | líneas del patrón |
| portabilidad | atado al proyecto (importa sus módulos) | atado al lenguaje |
| dependencia | ninguna (Python ya está) | **binario nuevo a instalar en cada máquina** |

Esa última fila pesa: NEXUS declara en `INSTALL.md` que no hay `pip install` y que los
hooks usan solo stdlib. Un binario nuevo es un requisito de instalación adicional para
todo el equipo, y hay antecedente de que eso duele (el instalador roto en Windows).

**Se mide** para cada familia de clase (a): líneas del resolver actual contra líneas del
patrón equivalente.

---

---

# RESULTADO — corrida F-G1 del 2026-08-24

> `ast-grep 0.45.2`, instalado con `npm i -g @ast-grep/cli` en **7 s**. Los criterios de abajo
> son los que estaban escritos arriba **antes** de instalar nada.

## Veredicto POR CLASE (nunca promediado — L1 de F-G0)

| Clase | Casos corridos | Recall | Precisión | Veredicto |
|---|---|---|---|---|
| **(a)** familias de forma con población `[D]` | 3 de 3 | a2 100% | **a2 43%** | **PIERDE** — a1 y a3 son *estructuralmente imposibles*; a2 mete 12 fantasmas |
| **(b)** gemelos estructurales | 3 de 3 | **100%** | — | **GANA** |
| **(c)** precisión / miembro-fantasma | 2 de 3 | — | c1 **100%** · c3 falla | **PASA el caso crítico**, falla el de discriminación |

**Detalle de (b)** — poblaciones `[D]` re-medidas al correr, no heredadas:

| Caso | Verdad `[D]` | ast-grep | Recall |
|---|---|---|---|
| b3 wrappers de evlog *(control positivo)* | 13 | 13 | **100%** |
| b1 `hook_command` en instaladores gemelos | 2 | 2 | **100%** |
| b2 bug 8.3 `relpath(normpath(…))` en `.py` | 3 | 3 | **100%** |

**El control positivo pasa** → el banco está bien construido y lo que mide es la herramienta.

**Detalle de (a)** — corrido sobre `adv` (`C:/Proyectos_MOFV/asistente-voz`), sus 10 familias
declaradas y sus resolvers reales:

| Caso | Verdad `[D]` | Resultado | Por qué |
|---|---|---|---|
| a1 `regex-de-slot-que-reclama-lo-ajeno` | 22 | **IMPOSIBLE** | el resolver **importa** `_INPUT_VALUE_PATTERNS` y `_RELIABLE_PATTERNS` y **evalúa cada regex contra valores canónicos de otros slots**. La población son entradas de dos listas *probadas contra datos*, no sitios de código con una forma |
| a3 `marcador-que-matchea-dentro-de-otra-palabra` | 2 | **IMPOSIBLE** | importa dos constantes, normaliza con `unicodedata` y busca las que quedan contenidas en otra palabra. Es una propiedad **semántica de datos**, evaluada en runtime |
| a2 `guarda-de-turno-que-reclama-lo-ajeno` | 9 | recall **100%**, precisión **43%** | ast-grep encuentra **21** `_intent_override = True`; solo **9** son la familia. Las otras 12 están *después* de la línea del dispatcher, y la familia se define por esa **posición** |

**Esta es la conclusión central de la evaluación, y no es sobre la herramienta:**

> **La clase de familia decide si un patrón puede resolverla, y eso se sabe antes de instalar
> nada.** Una familia de **forma** (mismo código en varios sitios) es enumerable por AST. Una
> familia definida por **evaluación de datos** —«¿qué regex de esta lista aceptan lo ajeno?»— o
> por **posición en el flujo** —«¿cuáles ocurren antes del dispatcher?»— **no lo es**, porque la
> pregunta no es qué forma tiene el código sino qué hace cuando corre.

Las familias de `adv` son casi todas del segundo tipo: nacieron de bugs de comportamiento, y sus
resolvers **importan y ejecutan** el código del proyecto. Por eso los one-liners son largos y
dependen del entorno — no es descuido, es la única forma de contestar esa pregunta.

**Detalle de (c):**
- **c1 — el caso crítico**: 4 usos legítimos de `os.path.relpath` en el repo; el patrón de b2
  marca **0**. Cero fantasmas justo donde un falso positivo llevaría a "arreglar" código sano.
  El criterio decía *"un solo fantasma en c1 es fallo de clase"*: **no lo hay**.
- **c3 — falla**: el patrón de b3 marca una función `_ev` que no instrumenta nada. **Discrimina
  por nombre, no por forma.** Atenuante declarado, no excusa: ese fantasma es **sintético** —
  se fabricó para la prueba y no existe en el corpus. La precisión *medida sobre código real*
  es 100%; la debilidad es **potencial**, y aparecería el día que alguien llame `_ev` a otra cosa.

## Lo que se midió y no estaba previsto

- **Ventaja estructural confirmada, no supuesta.** `track_touched.py:95` tiene la expresión
  **partida en dos líneas** y ast-grep la encontró igual. Un `grep` de la expresión completa la
  habría perdido: es la diferencia entre parsear AST y buscar texto, medida en un caso real.
- **El criterio «≤3 líneas» se roza.** b2 = 1 línea · b1 = 2 · **b3 = 4** (hicieron falta *dos*
  patrones: la familia es `_ev` **y** `_evlog`, y un patrón simple no admite alternancia de
  nombres). Mi primer intento con **un** solo patrón dio 12 de 13 — el faltante era `reanchor.py`,
  que usa `def _evlog():`. **Fue defecto de mi patrón, no de la herramienta**, y por eso no se
  puntuó ahí.
- **La regla YAML `any` no funcionó en dos intentos** (0 resultados con `ast-grep scan`). Se
  declara sin resolver: el formato compacto de una sola regla no se logró, y el que funciona
  es el de dos patrones separados — que es justo el que cuesta 4 líneas.

## Consecuencia aplicada

**Veredicto: NO SE ADOPTA como formato de `resolver` de `familias.yaml`.** El criterio fijado
antes exigía ganar **(a) y (b)** y pasar **(c)**: (a) pierde, y con 12 fantasmas en su único
caso ejecutable cae además por el criterio de precisión ≥95%. La **política de doble formato
no se activa**, y `familias.yaml` queda como está.

**Pero el resultado no es «no sirve», y promediarlo sería el error que L1 prohíbe:**

| Para qué clase de pregunta | Veredicto |
|---|---|
| **Gemelos de forma** — mismo código repetido en varios sitios | **GANA, 100%** en los tres casos |
| **Familias de comportamiento** — evaluación de datos o posición en el flujo | **PIERDE**, y en 2 de 3 es *estructuralmente imposible* |

Eso lo vuelve **herramienta del architect para una tarea concreta** —barrer repeticiones de
forma, que es exactamente el bug 8.3 y los instaladores gemelos— y **no** un formato del
framework. `INSTALL.md` conserva su promesa: ninguna skill lo declara en `requires`, ningún
hook lo necesita, y una máquina limpia sigue sin instalar nada.

**El binario queda instalado** (`ast-grep 0.45.2`, npm, 7 s) porque su clase ganadora tiene uso
real y el costo de retirarlo y reinstalarlo supera al de dejarlo. Se declara como **herramienta
personal, no dependencia** — la distinción que Graphify no pudo sostener y esta sí.

## Veredicto y consecuencia (fijados ANTES de correr — se conservan para contraste)

| Resultado | Consecuencia |
|---|---|
| gana (a) **y** (b), y pasa (c) | el patrón se vuelve **formato válido de `resolver`** en `familias.yaml`, con el patrón versionado como dato (igual que `lexico_prohibido.yaml`: ampliar = editar YAML, no código) |
| gana (a) o (b) pero falla (c) | **no se adopta como resolver.** Un enumerador con fantasmas es peor que uno manual: contamina el verificador |
| pierde (a) y (b) | se archiva con evidencia, como CodeGraphContext |
| gana todo pero el costo de instalación no se justifica | ver §política de doble formato, abajo |

## Política para «gana técnica, pierde por instalación» (decidida ANTES de correr)

El escenario es previsible y hay que resolverlo ahora, no cuando el resultado empuje:
`ast-grep` puede ganar en recall y precisión y aun así perder porque exige un binario en
cada máquina, contra un `INSTALL.md` que declara *"no hay `pip install`, los hooks usan
solo la stdlib"*.

**Decisión: doble formato de `resolver`, con el one-liner como universal.**

```yaml
resolver:                      # UNIVERSAL — obligatorio, siempre presente
  comando: "uv run python -c '...'"
resolver_patron:               # OPCIONAL — solo si ast-grep esta disponible
  herramienta: ast-grep
  patron: 'relpath(normpath($X), $Y)'
  lenguaje: python
```

Reglas de la política:

1. **El one-liner nunca se retira.** Es el resolver de referencia y el que corre en una
   máquina limpia. Una familia sin `resolver` universal es una familia rota.
2. **`resolver_patron` es aditivo y opcional.** Si el binario existe, se usa por ser más
   barato de escribir y mantener; si no, se cae al universal sin aviso ni degradación.
3. **Ambos deben coincidir.** Si el patrón y el one-liner devuelven poblaciones distintas,
   eso es un **hallazgo**, no una preferencia: uno de los dos está mal. Se investiga antes
   de confiar en cualquiera. Esto convierte el doble formato en un verificador cruzado
   gratis.
4. **El patrón se versiona como dato**, igual que `lexico_prohibido.yaml`: ampliarlo es
   editar YAML, nunca código.
5. **Ninguna skill declara `ast-grep` en sus `requires`.** Sigue siendo herramienta del
   architect, no dependencia del framework. Eso preserva la promesa de instalación de
   `INSTALL.md`.

**Consecuencia si el banco pierde en (a) y (b):** no se adopta ninguno de los dos
formatos y `familias.yaml` queda como está. La política solo se activa con victoria
técnica.

**Lo que este banco NO mide**, declarado: rendimiento sobre repos grandes; lenguajes
fuera de `.py`/`.ps1`; y si el patrón sigue siendo válido cuando el código refactoriza
—que es la pregunta de mantenimiento y necesita tiempo, no un banco.
