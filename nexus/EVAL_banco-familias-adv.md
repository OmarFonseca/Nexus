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

## Consecuencia (fijada antes de correr)

| Resultado | Qué se hace |
|---|---|
| (A) corre y (B) coincide en su mayoría | los resolvers están vigentes; se reporta la deriva puntual si la hay |
| (A) corre y (B) deriva en varias | **hallazgo para adv**: su `familias.yaml` quedó desfasado del código. Se registra, no se «arregla» — las poblaciones son del architect |
| **(A) no corre** | se detiene el análisis: el problema es del entorno o del banco, y (B)/(C)/(D) no se leen |
| (D) > 0 | se declara cuántas familias del proyecto **no son enumerables por comando**, como límite del mecanismo |
