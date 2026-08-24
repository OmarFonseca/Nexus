# EVAL — ¿el ciclo recupera las familias declaradas de `adv`? (banco cerrado ANTES de correr)

> **Nada ejecutado al escribir esto.** Solo se barrió el terreno: cuántas familias hay, qué
> resolver declara cada una y qué necesita para correr. Los criterios se fijan primero para que
> no puedan acomodarse al resultado. Protocolo: `nexus/evaluation_protocol.md` **F-G0**.

## Qué se mide, y qué NO

**La distinción que ordena todo el banco:**

> **El ciclo no «detecta» familias.** `§6` del parte-bug **obliga a preguntar** por ellas y a
> **contestar con un comando**. Medir «detección automática» sería medir algo que el formato
> nunca prometió, y un resultado bajo se leería como fallo cuando sería un malentendido.

**Se mide:**
1. **Vigencia** — ¿los resolvers declarados siguen devolviendo la población que declararon?
2. **Recuperabilidad** — ¿la familia es enumerable por comando, o solo por juicio?

**NO se mide:** si las familias están bien elegidas, si su invariante es correcto, ni si un
operador distinto llegaría a las mismas. Eso es juicio del architect y ningún banco lo toca.

## Verdad-base

Las **10 familias** de `adv/docs/nexus/familias.yaml`, con su `poblacion_al_declarar` — números
puestos por el architect **antes de esta conversación**, no derivados aquí. Es la misma
mitigación del banco de `ast-grep`: la verdad no la produce quien corre la prueba.

## Las clases — separadas por lo que hace ejecutable al resolver

| Clase | Familias | Población declarada |
|---|---|---|
| **(A) resolver ESTÁTICO** · *control positivo* | `slots-passthrough-sin-freno` · `guarda-de-turno-que-reclama-lo-ajeno` | 29 · 9 |
| **(B) resolver que IMPORTA adv** | `token-a-hoja-resuelta-dos-veces` · `reenganche-por-slot-ya-lleno` · `regex-de-slot-que-reclama-lo-ajeno` · `marcador-que-matchea-dentro-de-otra-palabra` · `ofrecer-y-actuar-con-nociones-distintas-de-validez` | 2 · 83 · 22 · 2 · 2 |
| **(C) resolver con INFRAESTRUCTURA** | `regex-de-slot-que-rechaza-lo-propio` (MongoDB + `.env`) | 2 |
| **(D) SIN resolver** | `bucket-router-ignora-contenido-si-hay-contexto-operativo` · `response-leido-como-id-sin-mirar-state` | *ninguna declarada* |

**(A) es el control positivo:** no depende de imports ni de servicios. Si un resolver estático
no corre, el problema es del banco o del entorno, **no del ciclo**, y el resto no se lee (L2).

**(D) es la clase más informativa**, y su resultado está **predicho, no por medir**: son
familias declaradas que **ningún comando puede enumerar**. Se incluyen para que el veredicto
diga cuántas de las 10 quedan fuera del alcance del mecanismo — que es un **límite estructural
declarado**, no un fallo.

## Criterios, fijados ahora

| Clase | Criterio |
|---|---|
| **(A)** | los 2 resolvers **corren**. Bloqueante |
| **(B)** | se reporta, por familia, si corre y si la población **coincide** con la declarada |
| **(C)** | se espera que **no corra** por falta de infraestructura. Lo que se mide es que el fallo se distinga de «corrió y no encontró» — la distinción que la clase de AUSENCIA existe para forzar |
| **(D)** | se **cuenta y se declara**. Cero es el resultado esperado, no un fallo |

**Nunca promediado (L1).** «7 de 10 familias recuperadas» mezclaría cuatro cosas distintas:
resolvers vigentes, resolvers derivados, resolvers no ejecutables aquí, y familias que ningún
resolver puede expresar.

## Qué significa una discrepancia de población

**No es un fallo del ciclo: es DERIVA del conocimiento**, y es exactamente lo que el arco ya
encontró dos veces en adv —un `fix_log` en `proposed` con el cambio aplicado, y un bug cuyo
diagnóstico nombraba una guarda de tres—.

- población **medida = declarada** → el registro está vigente;
- población **medida ≠ declarada** → el código se movió y el registro no. **Es un hallazgo con
  dueño: el architect de adv**, no un defecto del formato;
- resolver **que no corre** → el registro no es verificable hoy, y eso también se declara.

---

# RESULTADO — corrida del 2026-08-24

## El hallazgo que domina todo lo demás

> **`[D]` 6 de los 8 resolvers de `adv/docs/nexus/familias.yaml` NO SON EJECUTABLES tal como
> están guardados** — y el defecto no está en los resolvers: está en **cómo se guardaron**.

Todos usan el escalar YAML **`>-` (folded)**, que **convierte los saltos de línea en espacios**.
Un resolver de **una línea** sobrevive; uno **multilínea** queda colapsado en Python inválido
(`SyntaxError`). Debía ser **`|-` (literal)**, que preserva los saltos.

**Probado, no supuesto:** leyendo el archivo **crudo** y restaurando los saltos, **5 de 6 corren
y devuelven su población**. Los resolvers están bien escritos; el artefacto los inutilizó.

Es la misma clase que el bug de `flows.yaml` del propio NEXUS —*código guardado en YAML con el
estilo de escalar equivocado*— y explica por qué la clase (A) pasó limpia: **sus dos resolvers
son de una sola línea.**

## Veredicto POR CLASE (nunca promediado — L1)

| Clase | Corren *tal como están* | Restaurando saltos | Población |
|---|---|---|---|
| **(A) estático** · control positivo | **2/2** | — | **2/2 COINCIDEN** |
| **(B) importa adv** | **0/5** | 4/5 | 2 coinciden · 2 derivan · 1 no aislado |
| **(C) infraestructura** | **0/1** | 1/1 | 1 deriva |
| **(D) sin resolver** | *n/a* | *n/a* | **2 familias no enumerables** |

**(A) es verde**, así que el banco es válido y el resto se lee.

## Población declarada contra medida

| Familia | Declarada | Medida | |
|---|---|---|---|
| `slots-passthrough-sin-freno` | 29 | **29** | coincide |
| `guarda-de-turno-que-reclama-lo-ajeno` | 9 | **9** | coincide |
| `token-a-hoja-resuelta-dos-veces` | 2 | **2** | coincide |
| `reenganche-por-slot-ya-lleno` | 83 | **83** | coincide |
| `regex-de-slot-que-reclama-lo-ajeno` | 22 | **24** | **deriva +2** |
| `regex-de-slot-que-rechaza-lo-propio` | 2 | **0** | **deriva — parece resuelta** |
| `ofrecer-y-actuar-con-nociones-distintas-de-validez` | 2 | **0** | **deriva — parece resuelta** |
| `marcador-que-matchea-dentro-de-otra-palabra` | 2 | *no aislado* | defecto **del runner**, no de adv |

**4 de 7 medibles coinciden exactamente.** Las tres derivas son hallazgos **para el architect de
adv**, no defectos del formato:

- **dos familias en 0** — el defecto que declaraban parece **resuelto**, y su registro no lo dice.
  Es la tercera vez en esta sesión que el conocimiento de adv aparece desfasado del código.
- **una en 24 contra 22 declarados** — el código **creció** y el registro quedó corto.

## Corrección de una clasificación propia

`regex-de-slot-que-rechaza-lo-propio` se puso en la clase (C) por «requiere MongoDB + `.env`».
**Corre sin nada de eso.** El barrido inicial clasificó por lo que el texto del resolver
mencionaba, no por lo que necesita al ejecutarse — leer en vez de correr, otra vez.

## Lo que esto dice sobre la pregunta original

**El ciclo no falló en recuperar familias: 6 de 8 resolvers no podían ni arrancar.** Y eso lo
habría ocultado un veredicto promediado —«2 de 8 familias recuperadas»— que se leería como
*el mecanismo no sirve* cuando la causa es un carácter de YAML.

Las **2 familias sin resolver** son el límite honesto del mecanismo: existen, están bien
declaradas, y **ningún comando puede enumerarlas**. Se cuentan y se declaran.

## Consecuencia (fijada antes de correr)

| Resultado | Qué se hace |
|---|---|
| (A) corre y (B) coincide en su mayoría | los resolvers están vigentes; se reporta la deriva puntual si la hay |
| (A) corre y (B) deriva en varias | **hallazgo para adv**: su `familias.yaml` quedó desfasado del código. Se registra, no se «arregla» — las poblaciones son del architect |
| **(A) no corre** | se detiene el análisis: el problema es del entorno o del banco, y (B)/(C)/(D) no se leen |
| (D) > 0 | se declara cuántas familias del proyecto **no son enumerables por comando**, como límite del mecanismo |
