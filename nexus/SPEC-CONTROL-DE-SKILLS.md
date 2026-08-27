# SPEC — capa de control de skills

> Estado: **PROPUESTA**, sin implementar. Fecha 2026-08-27.
> Cierra H-14 (`metricas.disparos: no_computable`) y la Prueba 3 declarada como hueco en
> `AUDITORIA-USO-REAL.md`. Marcas de evidencia: `[D]` dato verificado por comando en esta
> sesion · `[I]` inferencia sobre datos · `[H]` hipotesis de diseno, sin verificar.

---

## 0-bis. Las ocho preguntas, y quien responde cada una

Las P1-P8 son **transcripcion literal del architect** (2026-08-27), no redaccion de esta skill.
Definen el objetivo de la capa: la capa sirve cuando NEXUS las responde con evidencia.

```
P1. ¿Que skills se activan, con que frecuencia, en que proyectos, y cuanto contexto cuestan?
P2. ¿Cuales se solapan entre si o consumen la salida de otra?
P3. ¿Hay senal de resultado por activacion (proxy duro, sin autoevaluacion)?
P4. ¿Donde aparecen huecos: ninguna skill aplico, aplico mal, o el usuario tuvo que corregir?
P5. ¿Cada hueco tiene estado (detectado/registrado/cubierto/verificado/cerrado) y ese estado
    sobrevive compactacion?
P6. ¿Hay un gate que valide la ficha de skill y reabra huecos que vuelven?
P7. ¿Se puede pedir un reporte unico que responda P1-P6 sin leer archivos a mano?
P8. ¿Podemos medir si la capa mejora las decisiones sobre skills, contra un baseline?
```

### Matriz de cobertura — corrida el 2026-08-27, 8 piezas ejecutadas

> Se transcribe aca porque **no estaba versionada**: se entrego en conversacion y solo su
> conclusion habia quedado escrita (v2, "Por que hay un v2"). Un diagnostico que ordena el trabajo
> y vive fuera del repo no puede citarse ni verificarse — es el mismo defecto que este SPEC
> documenta para otros artefactos.

| | Estado | Que lo cubre hoy | Que falta |
|---|---|---|---|
| **P1** | CUBIERTO (con limite temporal) | `skill_metrics.py` (`agregar()`, `carga_estatica()`); `token_audit.py` §4 ya daba output_tokens por skill `[D]` | ventana movil de 30 dias (§3.0) |
| **P2** | PARCIAL | `skills.yaml` `solapes` (49 pares, 2 sin resolucion) + `check_manifest.py` P2; grafo de 37 aristas productor->consumidor validado cerrado y aciclico por P3/P4 `[D]` | el cruce solape x uso real, y el consumo REAL (Prueba 3) |
| **P3** | NO EXISTE | nada; lo mas cercano es la Prueba 2 de la auditoria, escrita a mano | los proxies (A4, §5) |
| **P4** | PARCIAL, solo para hooks | `check_wiring.py` W4 (6 avisos: `scope_guard` 1,406 evaluaciones / 0 disparos) + `evlog` `[D]` | el equivalente para skills: las 3 clases no se computan |
| **P5** | NO EXISTE para huecos — el molde si | `docs/bugs/<ID>.md`: 27 fichas con `estado`, `familia`, `reproduccion`, `fix_sha` y **`verificador`** `[D]` | `tipo: hueco` sobre ese esquema |
| **P6** | PARCIAL | `check_manifest.py`, `check-consistency.py` (C1a-C6), `health-NNN.yaml` `[D]` | **nada ejecutaba un verificador**: las 27 fichas declaraban su comando y nadie lo corria |
| **P7** | PARCIAL, el vehiculo ya existe | el parte de guardia ya agrega 4 cosas en SessionStart `[D]`; `nexus-entrypoint` es el dashboard | ni uso de skills ni huecos aparecian ahi |
| **P8** | PARCIAL | baseline congelado (`AUDITORIA-USO-REAL.md`) + precedente metodologico (`experiment_0.1`, pre-registro con falsador) `[D]` | el instrumento para esta pregunta |

**Resumen: 1 cubierto · 5 parciales · 2 inexistentes (P3, P5).** De ahi salieron las tres piezas
nuevas admitidas —runner de verificadores, cruce solape x uso, bloque en el parte— y la conclusion
de que el resto ya existia y solo habia que citarlo.

---

## 0. Dos premisas del pedido que no se sostienen

`[D]` **`familias.yaml` SI existe — corregido el 2026-08-27.** La primera version de este SPEC
dijo que no existia; el error fue del metodo: se busco solo en `~/.claude` (el framework) y el
archivo vive en los PROYECTOS — `asistente-voz/docs/nexus/familias.yaml`, 782 lineas. Registra
familias de defectos, se puebla de forma reactiva (una familia se declara cuando un error la
revela, nunca por enumeracion preventiva) y cada familia trae un **`resolver` ejecutable, jamas
una lista estatica**. Es el mismo patron que el `verificador:` de las fichas de bugs, y el campo
`familia:` de esas fichas apunta aca. **Es reutilizable y hay que tenerlo en cuenta**: buscar una
pieza de NEXUS solo en el repo del framework es un error de metodo, porque el conocimiento vive
en los proyectos por diseno.

`[D]` **No hay semaforo ni `health.json`.** El artefacto real de salud es
`nexus/health_reports/health-NNN.yaml` (63 corridas). No expone un estado agregado consultable
por script: cada reporte es un YAML por corrida. Reutilizable como *serie historica*, no como
semaforo.

Lo que si existe y este SPEC reutiliza: `nexus/skills.yaml`, `nexus/tools/check_manifest.py`,
`nexus/tools/evlog.py`, `nexus/tools/token_audit.py`, el formato de `nexus-bugs`
(`docs/bugs/<ID>.md`) y la mecanica de `hooks/PROMOTION.md`.

---

## 1. El hallazgo que cambia el diseno

La auditoria del 2026-08-26 concluyo: *"0 de 33 skills estan instrumentadas... nadie puede decir
cuantas veces corrio una skill"*. Esa conclusion es **correcta sobre `evlog` y falsa sobre el
sistema**: `[D]` los transcripts de Claude Code (`~/.claude/projects/*/*.jsonl`) traen el campo
`attributionSkill` en **8,100 de 145,391 registros**, y cada registro trae `message.usage`.

Derivado hoy, sin instrumentar nada `[D]`:

| skill | episodios | sesiones | proyectos | carga estatica |
|---|---|---|---|---|
| nexus-anclaje | 31 | 16 | 7 | 4,514 tok |
| nexus | 24 | 14 | 4 | 131 tok |
| nexus-sentinel | 20 | 9 | 3 | 5,296 tok |
| nexus-fix | 16 | 6 | 2 | 10,192 tok |
| … | | | | |

29 de 34 skills con registro en la ventana disponible.

> Correccion sobre la primera version de este SPEC: aquella tabla decia 534 episodios para
> `nexus-anclaje`. Ese conteo era ingenuo — contaba cada cambio de atribucion contiguo en el
> archivo, y las skills se alternan mucho dentro de una sesion. Agrupando por `sessionId` con
> corte de 30 minutos, la cifra real es **31**. El numero inflado no cambia ningun veredicto,
> pero si la lectura de costo: no eran 534 activaciones. `token_audit.py` ya lee esta fuente para otra pregunta (donde se van los
tokens) y nadie la habia mirado para esta.

**Consecuencia:** la metrica 1 del pedido (frecuencia por proyecto y global) y la mitad de la
metrica 3 (costo) **no requieren instrumentacion nueva**: requieren un lector. Lo que si falta
instrumentacion es el *resultado* de cada corrida (§3).

`[I]` Limite de la fuente: "episodio" = corrida de registros contiguos con la misma atribucion.
Una skill interrumpida y retomada cuenta dos. La correccion (agrupar por `sessionId` + ventana
temporal) es aritmetica, no instrumentacion. Se declara el sesgo en el artefacto generado.

---

## 2. (a) Modelo de datos

### 2.1 Ficha de skill — declaracion y medicion separadas

**`nexus/skills.yaml` no se convierte en la ficha.** Es curado a mano y append-only (B15); un
generador que lo reescriba pisa declaracion humana. La ficha se parte en dos, unidas por `id`:

| Archivo | Naturaleza | Quien escribe | Campos |
|---|---|---|---|
| `nexus/skills.yaml` | declarado, curado, append-only | humano | `proposito`, `solapes`, `requiere`/`produce`, `estado`, **`revision:` (nuevo)** |
| `nexus/skills_metrics.yaml` | medido, regenerable, sobrescribible | `skill_metrics.py` | todo lo derivado |

Campo nuevo en `skills.yaml` (declarado, no generado):

```yaml
revision: {fecha: "2026-08-26", evidencia: "[D]", fuente: AUDITORIA-USO-REAL.md, veredicto: VIVA}
```

Fila de `skills_metrics.yaml` (generada):

```yaml
- id: nexus-fix
  uso:      {episodios: 220, sesiones: 7, ultimo: "2026-08-24", por_proyecto: {adv: 180, claude: 40}}
  costo:    {carga_estatica_tokens: 4210, tokens_atribuidos: 228558134, cache_read_pct: 0.83}
  producto: {artefacto: "docs/fixes/fix_log.yaml", existe: true, parsea: true}     # Prueba 1
  discrimina: {corridas_con_historico: 12, con_hallazgo: 12}                        # Prueba 2
  consumo:  no_computable                                                           # Prueba 3, §3
  resultado: no_computable                                                          # §3, decision A4
  solape_activo: [{con: nexus-prepare, ambas_usadas: true, resolucion_declarada: pendiente}]
```

`carga_estatica_tokens` es el costo que el pedido llama "tokens de contexto que carga": tamaño
del `SKILL.md` + `references/`, exacto y barato `[D]`. `tokens_atribuidos` es otra cosa —
consumo total de la corrida, dominado por cache. **No se suman ni se comparan**: mezclarlos fue
lo que hizo ilegible la columna de costo en la auditoria.

`solape_activo` es **derivado**, no declarado: cruza el `solapes` de `skills.yaml` con
`uso.episodios` de ambas partes. Es exactamente el corte de la auditoria (solape activo vs
teorico) convertido en dato vivo, sin fuente nueva.

### 2.2 Registro de huecos — un archivo por hueco

`docs/nexus/huecos/HUECO-<slug>.md`. Patron `nexus-bugs`, por sus razones: versionado **fuera de
`.nexus/`** (sobrevive `git clean -xfd` y compactaciones), un archivo por item (validable por
script sin parsear un YAML de 2,000 lineas), y `git log` como audit trail.

```yaml
---
id: HUECO-extract-citas-rotas
detectado:  {fecha: "2026-08-26", por: consulta, evidencia: "EVAL_conocimiento-desfasado-reporte.md: 58% citas rotas"}
estado:     verificado            # detectado -> registrado -> cubierto -> verificado -> cerrado
clase:      skill_aplico_mal      # ninguna_aplico | skill_aplico_mal | intervencion_manual
skills:     [nexus-extract]
cubierto:   {fecha: "2026-08-27", por: "commit 86d6a11", que: "block-scalar en extract"}
prueba_no_reproduccion:
  comando:  "python nexus/tools/check_citas.py --flujo X"
  fallaba_antes: {commit: "ba8f3af", salida: "58% roto", fecha: "2026-08-26"}
  pasa_ahora:    {commit: "86d6a11", salida: "0% roto", fecha: "2026-08-27"}
ventana_cierre: {sesiones_requeridas: 5, observadas: 2}
---
```

Append-only: las transiciones se agregan como lineas de historial en el cuerpo; el front-matter
lleva el estado vigente. Se adopta la leccion del `audit_ledger`: **un item que cambia de estado
se mueve de estado en un solo lugar** — nunca se marca resuelto dejando la fila en la lista de
abiertos (defecto real, 5 casos el 2026-08-18).

---

## 3. (b) Que evento alimenta cada metrica — y cual falta

| Metrica del pedido | Fuente | Estado |
|---|---|---|
| frecuencia global y por proyecto | `projects/*/*.jsonl` · `attributionSkill` | `[D]` **disponible hoy** |
| invocacion explicita escrita | `history.jsonl` (`display`, `project`, `sessionId`) | `[D]` disponible, mide otra cosa (§3.1) |
| costo de carga en contexto | tamaño de `SKILL.md` + `references/` | `[D]` disponible |
| costo de corrida | `message.usage` de los registros atribuidos | `[D]` disponible |
| solapamiento vivo | derivado: `solapes` × `episodios` de ambas partes | `[D]` disponible |
| produjo artefacto valido (Prueba 1) | mtime/parse del artefacto declarado en `produce` | `[D]` disponible |
| discrimina (Prueba 2) | historicos: `health_reports/`, `drift_history/`, reportes de audit | `[D]` disponible, solo para las que dejan historico |
| ultima revision + `[D]/[I]/[H]` | campo `revision:` declarado a mano | `[D]` trivial |
| **resultado observado (util/neutro/estorbo)** | — | **FALTA — hueco H-C, §3.2** |
| **consumo: alguien lee su salida (Prueba 3)** | — | **FALTA — hueco H-B** |
| **fin de corrida: completo / abandonado** | — | **FALTA — hueco H-A** |

### 3.0 El limite duro del sensor: ventana movil de ~30 dias

`[D]` Los transcripts se purgan solos (`~/.claude/.last-cleanup`, `cleanupPeriodDays`, default 30).
Medido el 2026-08-27: `history.jsonl` cubre desde 2026-03-31 (5 meses) y los transcripts solo desde
2026-07-22 (44 archivos, 319 MB). **El sensor ve ~5 semanas hacia atras y despues olvida.**

Consecuencia obligatoria para la implementacion: `skill_metrics.py` **debe persistir agregados**, con
la misma politica que `evlog` ya aplica a `invocations.log` (rollup durable antes de perder el crudo).
Sin eso, cualquier serie historica de uso de skills se borra sola cada mes y las preguntas del pedido
—"¿esta skill se usa?", "¿el hueco dejo de reproducirse?"— pierden su base justo cuando empiezan a
tener respuesta. Es el mismo error que la rotacion destructiva de `evlog`, ya resuelto una vez.

### 3.1 Lo que `history.jsonl` NO mide

`[D]` Registra que el architect **escribio** `/nexus-fix`. No registra la activacion por
descripcion (el modelo dispara la skill sin comando). La brecha es grande: 32 `/nexus-anclaje`
escritos contra 534 episodios atribuidos `[D]`. Usar `history.jsonl` como frecuencia de uso
subcuenta ~16x. Sirve para una pregunta distinta y legitima: cuanto uso es deliberado.

### 3.2 El resultado observado choca con la doctrina de `evlog`

El pedido quiere "la activacion produjo algo util, fue neutra, o estorbo". `evlog.py` prohibe
exactamente eso en su condicion C1: *"un LLM que registra sus propios exitos reintroduce el
punto ciego por la puerta del logging"*. **No se puede computar "fue util" desde eventos sin
violar el principio que hace confiable al log.** Alternativas en §6 (A4). Hasta que el architect
elija, el campo se emite como `no_computable` — declarado, nunca inventado.

### 3.3 Deteccion de huecos desde eventos

Las tres clases del pedido, y con que se detectan:

| Clase | Señal observable | Disponible |
|---|---|---|
| `ninguna_aplico` | sesion con `Edit`/`Write` sobre codigo y cero registros con `attributionSkill` | `[D]` hoy |
| `skill_aplico_mal` | episodio de skill S seguido, en la misma sesion, de re-edicion de los mismos archivos | `[I]` derivable, con falsos positivos (iteracion normal) |
| `intervencion_manual` | `knowledge_first` disparo (`fired`) y hubo edits igual; `track_touched` fuera de scope | `[D]` hoy, via `evlog` |

`[H]` Ninguna de las tres es un detector confiable por si sola. La propuesta es que
`skill_metrics.py` **liste candidatos**, no que declare huecos: un hueco entra al registro
cuando el architect lo confirma. Un detector flaky que abre huecos solo produce un backlog que
nadie cree — el mismo argumento con el que `PROMOTION.md` dejo el conteo de violaciones en juicio
humano.

---

## 4. (c) Scripts y gates

| Pieza | Nueva | Que hace | Donde corre |
|---|---|---|---|
| `nexus/tools/skill_metrics.py` | **si** | lee transcripts + disco, escribe `skills_metrics.yaml` y la lista de huecos candidatos | a demanda + `SessionStart` (cacheado) |
| `nexus/tools/check_manifest.py` §5 | no, **se completa** | hoy reporta HUECO H-14. Pasa a validar de verdad | pre-commit |
| `nexus/tools/check_huecos.py` | **si** | valida la maquina de estados y **ejecuta** las pruebas de no-reproduccion | pre-commit |

**Por que un motor nuevo y no extender `token_audit.py`:** ese tool responde "donde se van los
tokens" y no emite artefacto consumible por un check. `skill_metrics.py` debe **reutilizar su
lector de transcripts** (factorizado a funcion compartida), no duplicarlo. Duplicar el parser
crea dos verdades sobre la misma fuente — el defecto que este SPEC existe para evitar.

**Por que `skill_metrics.py` NO va a pre-commit:** `[D]` recorre 145,391 registros. Los checks si
van: leen YAML ya generado y son baratos. Un gate lento se desactiva por frustracion, y
desactivado da 0% de enforcement contra el 70% de la prosa (`PROMOTION.md`, paso 1).

Que valida `check_manifest.py` §5 una vez completado (todo bloquea, nada es prosa):

1. todo `id` de `skills.yaml` activa tiene fila en `skills_metrics.yaml`, y viceversa;
2. toda fila declara `revision:` con `fecha` + `evidencia` en `[D]/[I]/[H]`;
3. `revision.fecha` con mas de N sesiones de antiguedad → aviso (nunca bloqueo: la antiguedad no
   es un defecto, es una deuda de atencion);
4. skill con `episodios: 0` en una ventana de ≥N sesiones **exige una fila de decision** —
   retirar, fusionar o justificar por que sigue. El gate no decide; obliga a que alguien decida.

Acoplamiento (B15): tocar `skills.yaml` obliga a correr `check_manifest.py`. Agregar el campo
`revision:` a 33 filas es un cambio de esquema — entra al manifiesto de acoplamiento
`framework_coupling.md` antes de ejecutarse.

---

## 5. (d) Cubierto y verificado

**Cubierto** — existe un cambio identificable (commit + skill/hook/regla) cuyo proposito
declarado es ese hueco. Es una afirmacion sobre *intencion*: barata, y por si sola no vale nada.

**Verificado** — existe una prueba que cumple **las tres**:

1. se ejecuta por comando, sin juicio de por medio;
2. **fallaba antes del cambio**, con evidencia datada (commit + salida);
3. pasa ahora.

El punto 2 es el que hace el criterio duro. Sin el, la prueba pudo escribirse alrededor del fix y
pasaria igual sin el fix. Precedente propio: el check de `execution_count` para notebooks se
probo contra dos notebooks rotos a proposito y **dejo pasar los dos** — un gate verde que
certifica otra cosa y encima tranquiliza. Una prueba de no-reproduccion sin su falla previa
documentada es exactamente ese gate.

**Cerrado** — verificado **mas** una ventana de observacion: la prueba corre en ≥N sesiones
posteriores sin reproducir el hueco. Se reutiliza `evlog.sesiones_observadas(repo, desde=fecha)`,
que existe precisamente para distinguir *"todavia no ocurrio"* de *"no pasa"*. Sin ventana se
repetiria H-02: declarar sano lo que solo estaba sin observar.

### 5.1 Via 2 — verificado por observacion `[I]`, para huecos no testeables

No todo hueco admite una prueba que falle antes: "ninguna skill aplico en una situacion recurrente" no
tiene assert. Para esos, una segunda via, **explicitamente mas debil y marcada `[I]`**:

> **M sesiones consecutivas con la condicion de activacion PRESENTE y sin reproduccion del hueco.**

Las dos partes importan. Sin la condicion de activacion, el contador sube en sesiones donde el hueco
**no podia ocurrir** y el cierre es puro artefacto del calendario — H-02 otra vez, con otra ropa: se
declara sano lo que solo estaba sin exponer.

**Como se declara la condicion de activacion.** Es un predicado EJECUTABLE por sesion, nunca prosa.
Tres formas admitidas, de mas fuerte a mas debil, y el hueco declara exactamente una:

| forma | se declara asi | verdadera cuando | ejemplo |
|---|---|---|---|
| `comando` | linea de shell, exit 0 = presente | el comando lo dice | `git diff --name-only <rango> \| grep -q '\.py$'` |
| `evento` | `actor/event/outcome` de `evlog` | ese evento ocurrio en la sesion | `knowledge_first/knowledge_first_reminder/fired` |
| `atribucion` | nombre de skill | esa skill tuvo ≥1 episodio en la sesion | `nexus-extract` |

Reglas del contador, todas mecanicas:

1. Solo cuentan sesiones **posteriores** a la fecha de cobertura. Se usa
   `evlog.sesiones_observadas(repo, desde=<fecha_cubierto>)`, que ya recibe `desde` por la leccion
   W4-VENTANA-GLOBAL: un mecanismo nuevo no hereda la observacion de sesiones que no vivio.
2. Una sesion con la condicion **ausente** no suma **ni resta**: es no-informativa, no evidencia.
3. `consecutivas` se cuenta sobre las sesiones informativas, en orden.
4. Si tras `2*M` sesiones observadas la condicion nunca estuvo presente, el hueco NO se cierra: pasa a
   `no_observable`. Eso es un resultado, y dice algo — o el hueco se describio en terminos que no
   ocurren, o dejo de ser un hueco real.
5. Una reproduccion **reinicia el contador a cero**; no lo decrementa.

Un hueco cerrado por esta via se marca `[I]` en el registro y **nunca** se presenta como `[D]`. La
diferencia con la via fuerte no es de grado: la via 1 demuestra que el mecanismo funciona, la via 2
solo constata que el sintoma no volvio mientras alguien miraba.

**Enforcement:** `check_huecos.py` **corre las pruebas de no-reproduccion de los huecos cerrados**
en cada commit. Un hueco cuya prueba vuelve a fallar se reabre solo. Esto es la diferencia entre
un registro de estados y un ciclo cerrado.

---

## 6. Alternativas de diseno

**A1 — Donde vive la ficha.** (i) Extender `skills.yaml`. (ii) **Archivo generado aparte,
unido por `id`.** ← recomendada. `skills.yaml` es curado y append-only; un generador que lo
reescriba destruye declaracion humana en el primer bug. El costo de (ii) es un join que el check
debe validar; el costo de (i) es irreversible.

**A2 — Donde vive el hueco.** (i) Seccion nueva en `audit_ledger.yaml`. (ii) **Un archivo por
hueco, patron `nexus-bugs`.** ← recomendada. El ledger ya tiene 2,381 lineas y ya arrastro el
defecto de "resolved sin mover de lista". Un archivo por hueco se valida sin parsear todo, y
`git log` da el historial gratis. Costo: un directorio mas.

**A3 — Como se captura la activacion.** (i) **Lectura retroactiva de transcripts.** ←
recomendada: `[D]` ya funciona, cero instrumentacion, cubre sesiones pasadas. (ii) Hook
`PreToolUse` sobre el tool `Skill` (`[D]` aparece 184 veces como `tool_use`, es interceptable).
(ii) solo se justifica si se necesita el evento de **fin** de corrida (hueco H-A) — la
activacion ya esta cubierta por (i), y (ii) no puede ver el pasado.

**A4 — El resultado observado. DECIDIDO por el architect (2026-08-27):** el registro de "fue
util" por el propio LLM queda **descartado** — choca con C1 de `evlog`. Se va por proxies desde
transcript, en orden de costo. **Los tres son `[I]`, sin excepcion**: miden comportamiento
alrededor de la corrida, nunca su valor.

| # | Proxy | Evento que lo alimenta | Que afirma | Falso positivo — cuando miente |
|---|---|---|---|---|
| 1 | **fin de corrida** (completa / abandonada) | ultimo registro atribuido del episodio: ¿le sigue texto de entrega del assistant, o un turno `user` que corta, o el silencio del fin de sesion? | la corrida llego a producir algo | **la delegacion legitima**: `fix` termina pasando a `correct`, `design` a `build`. El handoff se ve identico a un abandono. Mitigacion: no marcar abandono si el episodio siguiente es una skill que la declara en su `QUE SIGUE` |
| 2 | **correccion del usuario** en los N turnos posteriores | turno `user` dentro de la ventana, contra una lista **cerrada** de marcadores ("no, ", "eso no", "te desviaste", "no era lo que ped") | la corrida requirio enmienda | **el usuario corrige el dominio, no la skill** ("no, el bug es otro") — la skill funciono y el proxy la castiga. Y el reves: una correccion educada sin marcador no se ve. Por eso va tercero en confianza aunque sea segundo en orden |
| 3 | **reinvocacion** de la misma skill en la misma sesion | ≥2 episodios de la misma skill, mismo `sessionId` | la primera pasada no basto | **el uso legitimamente iterativo**: `extract` corre una vez por flujo, `bugs` una vez por defecto. Sin conocer la unidad de trabajo de cada skill, iterar y fallar son indistinguibles. Solo es señal en skills declaradas de pasada unica |

Falso positivo que comparten los tres `[I]`: **la ventana movil de 30 dias** (§3.0). Un episodio
cuyo desenlace cae del otro lado del corte se lee como abandonado. El conteo solo es valido sobre
episodios con al menos un dia de transcript posterior.

Regla de uso, para que estos proxies no se vuelvan lo que reemplazaron: **ninguno califica una
skill por si solo.** Sirven para ORDENAR candidatos a revision humana. Un proxy con falso positivo
conocido que emite veredictos es peor que `no_computable`, porque `no_computable` no engaña.

Cuarto proxy disponible y barato, no pedido pero anotado: `AskUserQuestion` emitido durante el
episodio. No mide utilidad — mide **friccion**, cuantas veces la skill tuvo que detenerse a
preguntar. Es un dato de diseno util y sin la ambiguedad de los otros tres.

---

## 7. (e) Como se valida que esta capa sirve

**Baseline congelado y datado:** `AUDITORIA-USO-REAL.md` (2026-08-26) — 33 skills clasificadas
(27 VIVA / 3 DORMIDA / 3 MUERTA), 28 solapes declarados con 7 sin decidir, 3.8% de utilidad de
hooks. Esta en git y no se toca.

### 7.1 Backtest bidireccional — CORRIDO el 2026-08-27 `[D]`

`python nexus/tools/skill_metrics.py --hasta 2026-08-26` (101,566 registros en ventana).

**(a) ¿Reproduce las 3 MUERTAS?** Dos de tres, y la tercera la **refuta con evidencia**:

| skill | auditoria manual | sensor | veredicto |
|---|---|---|---|
| `nexus-impact` | MUERTA (0 usos) | 0 episodios | coincide |
| `nexus-trace` | MUERTA (0 usos) | 0 episodios | coincide |
| `nexus-rpe` | **MUERTA** (0 usos, "nada" producido) | **1 episodio, 23 registros, 2026-08-25** | **la auditoria se equivoco** |

El episodio de `rpe` fue uso real y sustantivo: leyo `.nexus/`, imprimio su banner, uso
`AskUserQuestion`, analizo `git log`, encontro dos commits que ya resolvian P-74 y lanzo un
subagente — **un dia antes** de que la auditoria la declarara muerta. La auditoria conto
invocaciones escritas en `history.jsonl` y `rpe` se activo **por descripcion**, sin `/nexus-rpe`.
El sensor ve lo que el conteo de comandos no puede ver.

**(b) Discrepancias inversas — las que el sensor NO ve.** Cuatro, y **todas tienen la misma
causa**, ninguna es una via alterna de activacion:

| skill | auditoria | sensor | por que |
|---|---|---|---|
| `nexus-health` | VIVA (21 usos, 63 reportes) | 1 episodio | **horizonte**: 61 de 63 reportes son de mayo-junio; 15 de 17 invocaciones escritas, tambien |
| `nexus-code-review` | VIVA (4 usos, 3 reportes) | 0 | **horizonte**: sus invocaciones son del 2026-05-28/29 |
| `atlas` | VIVA (2 usos, 2 docs) | 0 | **horizonte** + activacion por descripcion (tampoco hay `/atlas` en `history`) |
| `nexus-charter` | DORMIDA (1 uso) | 0 | **horizonte**: invocada el 2026-07-09. Veredicto igual en el fondo |

**Conclusion del backtest:** el sensor **no tiene un punto ciego de via** — no se le escapan las
skills que actuan por hook, por `CLAUDE.md` o como referencia, porque ninguna de las cuatro
discrepancias resulto ser eso. Tiene un **punto ciego temporal**: 30 dias (§3.0). Es una
limitacion mas benigna y con arreglo conocido (persistir agregados), pero invalida cualquier
comparacion contra una auditoria que miro 5 meses. **Las dos mediciones no eran comparables y
nadie lo habia notado.**

Lo que el sensor exige de todos modos, y el backtest no puede dar: la lista de vias por las que
una skill actua sin dejar atribucion (hook, `CLAUDE.md`, lectura como referencia, subagente) sigue
siendo `[H]` — el backtest mostro que ninguna de esas explico las discrepancias observadas, no que
no existan. El lector las declara en su docstring y en cada salida.

**Que se mide despues, contra ese baseline:**

| # | Metrica | Criterio de exito |
|---|---|---|
| 1 | **¿discrimina?** (Prueba 2 aplicada a la capa misma) | dice "no" alguna vez. Si todas las skills salen bien calificadas, decora |
| 2 | decisiones tomadas y **sostenidas** | ≥1 retiro/fusion/creacion que no se revierte a 30 dias |
| 3 | falsos positivos | skill declarada muerta que despues se usa. Hay precedente: `impact`/`trace` se retiraron el 2026-08-26 |
| 4 | huecos cerrados **con** prueba de no-reproduccion | > huecos cerrados sin ella. Si domina lo segundo, el criterio §5 es prosa |
| 5 | costo de la capa | `skill_metrics.py` se mide a si mismo; si su carga supera lo que ahorra, se retira |

**Criterio de fracaso, declarado por adelantado:** si a las N sesiones la capa no produjo ninguna
decision que la lectura manual no hubiera producido, se retira. Es la leccion de B2 — el aparato
metodologico no fue lo decisivo, el conocimiento persistente si — aplicada a este SPEC antes de
que cueste.

---

## 8. Lo que este SPEC deja abierto

- **[OQ]** N de la ventana de sesiones (§4.4, §5). Propuesta `[H]`: 5, por analogia con la
  ventana ya usada en `evlog`. Sin evidencia propia.
- **[OQ]** Hueco H-B (Prueba 3, quien consume la salida de quien). Declarado por la auditoria y
  no resuelto aca: exige un grafo de referencias cruzadas entre artefactos.
- **[OQ]** Hueco H-A (fin de corrida). Solo se abre si A3(ii) se aprueba.
- **[OQ]** Migracion del campo `revision:` a las 33 filas: quien pone la fecha inicial y con que
  evidencia. Lo mas honesto es sembrarlas todas con la auditoria del 2026-08-26 como `[D]`.
