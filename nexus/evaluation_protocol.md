# NEXUS — Protocolo de Evaluación Estructurada

```yaml
contract: evaluation_protocol
nexus_core_version: 1.29.0
status: active
referenced_by: CORE.md §9 (Reviewer pass)
```

> Protocolo de **evaluación multi-perspectiva** (método de los seis sombreros,
> adaptado). Lo usan las skills y pasos de NEXUS que **evalúan o deciden** — NO es
> universal. Su propósito: que una evaluación no refleje un solo sesgo (racional,
> emocional o cognitivo); analizar como un equipo, no como una mente.

---

## Cuándo se aplica — y cuándo NO

| Usa este protocolo | NO lo usa |
|---|---|
| `nexus-audit` — análisis multi-ángulo de un proyecto | `nexus-inventory` — es mecánico, no evalúa |
| **Reviewer pass** (CORE §9) — revisar un artefacto shadow | `nexus-discover` / `nexus-map` / `nexus-extract` en su fase de producción — su anti-sesgo es la disciplina de evidencia |
| `nexus-forge` (diferida) — evaluar un refactor propuesto | skills de gobernanza puras (prepare, sentinel, entrypoint, health) |
| `nexus-rule-validator` — juzgar si una regla candidata merece ser contrato (Fase 1, seis sombreros por regla) | `nexus-refine-hu` — extrae candidatos y los flaguea, no los juzga |

Regla: el protocolo aplica donde hay un **juicio** (¿es riesgoso? ¿conviene? ¿está
bien?). Las skills que solo *documentan lo que el código hace* no lo necesitan — su
guardrail contra el sesgo ya es CORE §4 (confidence) + §8 (evidencia).

---

## Las 6 perspectivas — adaptadas a NEXUS

Cada perspectiva se aplica **secuencialmente y sin mezclarse** — una a la vez, con su
propia lógica. No contaminar una perspectiva con otra.

| Perspectiva | Qué hace en NEXUS | Mapeo |
|---|---|---|
| **Blanco — hechos** | solo evidencia objetiva y verificable (`file:line`). Qué se sabe, qué falta saber. Prohibido opinar. | CORE §4 confidence · §8 evidence |
| **Rojo — intuición** | el riesgo o malestar *percibido* aún sin probar. Se expone como `HIPOTESIS`, no se afirma. Sin justificar — solo nombrarlo. | CORE §4 `HIPOTESIS` |
| **Negro — riesgo** | qué puede fallar, escenarios donde la decisión sale mal, consecuencias negativas. | `audit_dimension`: `riesgo_operacional` + `fragilidad` |
| **Amarillo — beneficio** | qué puede salir muy bien, oportunidades, valor si funciona. Obligatorio — evita evaluaciones puramente negativas. | — |
| **Verde — alternativas** | ideas no evidentes, enfoques distintos. Sin filtrar — expandir opciones. | — |
| **Azul — síntesis** | organiza las 5 anteriores, elimina contradicciones, propone la conclusión consciente. | el output de la evaluación |

---

## Reglas de rigor

1. **Secuencial** — blanco → rojo → negro → amarillo → verde → azul. No saltear.
2. **Sin mezclar** — cada perspectiva mantiene su lógica; el negro no opina de
   beneficio, el amarillo no minimiza riesgo.
3. **Azul integra, no decide por el architect** — el sombrero azul produce una
   *conclusión razonada con visión completa*; las decisiones que requieren Architect
   Authority (CORE §3) siguen siendo del architect. El protocolo mejora la calidad del
   pensamiento, no delega la decisión.
4. **El rojo es HIPOTESIS** — la intuición se nombra pero nunca se afirma como hecho
   (CORE §2.3 HVP). Si la intuición se quiere sostener, debe pasar a evidencia (blanco).
5. **El negro respeta la taxonomía de AUDIT** — las 5 dimensiones de `audit_dimension`
   son mutuamente excluyentes (CORE §21.2). El negro no etiqueta deuda como fallo
   funcional: `deuda_arquitectonica` ≠ `incoherencia_funcional` ≠ `fragilidad`.
6. **El amarillo nunca queda vacío sin justificación** — "no hay nada bueno" no es
   justificación; si el amarillo está vacío, la evaluación no está completa.

---

## Output

Una evaluación con este protocolo produce, por perspectiva: hechos · intuiciones ·
riesgos · beneficios · alternativas · síntesis. El azul cierra con la conclusión
integrada.

- `nexus-audit` (standalone) lo escribe a `audit.yaml#findings[].six_hats_evaluation`.
- `nexus-audit` (Reviewer pass) lo adjunta a `_state.yaml#promotion_requests[].reviewer_findings`.
- `nexus-forge` (diferida) lo incluiría en su propuesta.

---

## Verificación

Antes de cerrar una evaluación:

- ¿Se analizó desde las 6 perspectivas, secuencialmente, sin saltar ninguna?
- ¿El rojo se nombró como `HIPOTESIS`, sin afirmarse como hecho?
- ¿El amarillo tiene contenido real?
- ¿El negro respetó la taxonomía de las 5 dimensiones?
- ¿El azul integra y equilibra todo lo anterior, sin inflar el amarillo ni minimizar
  el negro?

Si alguna respuesta es "no" → la evaluación no está completa. Este check es parte del
`objective_check` de `nexus-audit` (`six_hats_complete`).

---

# F-G0 — Diseño de bancos de evaluación

> **Residencia de F-G0.** Se citaba como regla vinculante sin estar escrita en ninguna
> parte (verificado por grep, 2026-08-24: cero ocurrencias en el repo). Una regla que
> gobierna cómo se evalúa pero vive en la memoria de quien la enuncia es el mismo modo de
> fallo que el track de exploración combate: mapa hablado sin territorio escrito.
>
> **Cualquier evaluación de una herramienta, técnica o cambio con costo-de-error alto cita
> este protocolo.** Los seis sombreros de arriba gobiernan el JUICIO; F-G0 gobierna la
> MEDICIÓN que alimenta ese juicio.

## La regla fundadora

**Una prueba única, elegida por quien ya conoce la respuesta, no es evidencia.**

Es el sesgo más barato de cometer y el más caro de detectar: quien evalúa elige —sin
mala fe— el caso que sabe que va a funcionar. El resultado es verdadero y la conclusión
falsa.

## Las 6 exigencias de un banco válido

1. **Cerrado antes de correr.** Casos, verdad-base, criterio y consecuencia se fijan y se
   escriben ANTES de instalar la herramienta o ejecutar la primera prueba. Un banco que se
   completa mientras se corre se acomoda al resultado.

2. **Multi-clase, mínimo 3 preguntas por clase.** Una clase es un TIPO de pregunta, no un
   caso. Si la herramienta puede fallar por razones distintas, cada razón es una clase.

3. **Verdad-base `[D]`, derivada por comando.** La población real de cada caso se establece
   ejecutando, no recordando. Si la verdad-base sale de la memoria del operador, el banco
   mide memoria.

4. **Criterio bidireccional, fijado antes.** Qué cuenta como GANA y qué cuenta como PIERDE,
   ambos explícitos. «Gana si funciona» no es criterio: no tiene condición de derrota.

5. **Línea base declarada.** Contra qué se compara — el método actual, con su costo real.
   Sin línea base, cualquier resultado positivo parece suficiente.

6. **Consecuencia comprometida antes del resultado.** Qué se hace si gana y qué si pierde,
   escrito antes de saberlo. Sin esto, un resultado negativo se reinterpreta hasta que
   deje de serlo.

## Las cinco lecciones que este protocolo incorpora

Las dos primeras salieron de la evaluación de Graphify (2026-08-24); **L3 y L4** de la
evaluación de `codegraph` y **L5 de la PRUEBA-A**, las tres el 2026-08-26. Las cinco son
correcciones permanentes:

### L1 — Prohibido promediar entre clases

**Un veredicto único sobre clases heterogéneas no describe a ninguna.**

Caso resuelto: el banco de Graphify declaró 3 casos bajo el rótulo «familias» y los
promedió a **1/3**. Los 3 pertenecían a dos clases distintas de pregunta. Por clase el
resultado real era **100%** (destino estructural compartido) y **0%** (repetición de
patrón). El promedio llevó a concluir que una predicción registrada había fallado, cuando
la predicción era sobre la clase que dio 100%.

**Regla:** el veredicto se reporta **por clase**, con su recall contra verdad `[D]`. El
promedio entre clases queda prohibido. Si se necesita un número único, se justifica por
qué las clases son comparables — y si no se puede justificar, no hay número único.

### L2 — Control positivo obligatorio

**Todo banco incluye al menos un caso que la herramienta DEBE resolver.**

Sin control positivo, un banco que da 0% en todo no distingue entre «la herramienta no
sirve» y «el banco está mal construido». El control positivo es el falsador del
instrumento de medición, no de la herramienta.

Si el control positivo falla, **el banco se descarta y se rediseña** — no se reporta el
resultado.

### L3 — La condición de victoria debe ser ganable por construcción

**Un criterio que ningún candidato posible puede cumplir mide al criterio, no al candidato.**

Caso resuelto: la condición de adopción de F-G1 exigía «costo por consulta **menor**» contra
una línea base cuyo costo de contexto es el **mínimo posible** — la salida cruda de un `grep`
(124 tokens `[D]` en el caso C2.1). Toda herramienta que devuelva *más* información —tipo de
nodo, línea exacta, símbolo contenedor, profundidad transitiva— cuesta más que eso. La
condición era inganable: ningún candidato concebible la satisface, y por lo tanto **no
discrimina entre candidatos**.

**Corrección permanente — la condición se enuncia así:**

> **Costo comparable a información equivalente.** El costo del candidato se compara contra lo
> que costaría obtener **la misma información** con el método actual: el `grep` **más** la
> interpretación **más** las consultas adicionales necesarias para armar la respuesta
> estructurada. Nunca contra la salida cruda de un comando que responde una pregunta más
> pobre.

Comparar contra la salida cruda es comparar dos respuestas distintas y llamarlas la misma.

**Trayecto (append-only, patrón H-02).**
*Estado 1 — condición original:* «C1 y C2 en recall ≥ tu línea base **con costo por consulta
menor**», escrita en la instrucción de F-G1 y firmada antes de correr.
*Estado 2 — lo que la reveló:* la corrida de `codegraph` midió 179 tokens en su formato más
barato contra 124 del regex versionado — factor 1.44 — y el criterio la reprobó. Pero las dos
salidas no contestaban lo mismo: el `grep` devuelve rutas; `codegraph callers` devuelve el
símbolo llamador, su `kind`, su archivo y su línea.
*Estado 3 — diagnóstico:* el defecto no estaba en el candidato ni en la elección de casos, sino
en **la condición de victoria**. Es el mismo defecto de forma que L1 y L2 corrigieron, en un
lugar donde nadie lo había buscado.

### L4 — El control positivo no contiene el reto discriminante de otra clase

**Un control positivo que carga el caso duro de otra clase no puede falsar el instrumento.**

L2 exige un control positivo; no decía **cómo elegirlo**. Caso resuelto: el control positivo de
F-G1 (clase C1, llamadores) usó los wrappers de `evlog`, y uno de sus 13 miembros
—`reanchor.py:94`— obtiene la función **por valor** (`ev = _evlog()`, tras un `return log`) en
vez de llamarla. Eso es **flujo de valores de función**: pertenece a la clase C3, donde la
pérdida estaba prevista y declarada.

El resultado fue 12/13, y el criterio mandaba **detener el banco por instrumento inválido**. La
evidencia refutó esa premisa: el archivo estaba indexado, el símbolo estaba indexado, y 12 de
13 salieron — el instrumento funcionaba. Aplicar L2 al pie de la letra habría descartado un
banco sano y tirado las mediciones de las otras cinco clases.

**Corrección permanente:** al construir un banco, **cada control positivo se verifica contra los
discriminantes de todas las demás clases**. Si contiene alguno, o se reclasifica a la clase a la
que pertenece —donde su resultado suma evidencia en vez de contaminarla— o se reemplaza por un
caso puro de la clase que debe controlar.

**Corolario que L2 no daba:** un control positivo que falla obliga a **distinguir por
evidencia** entre instrumento roto y pérdida real, antes de aplicar la consecuencia. Si el
corpus está indexado y la mayoría del caso resuelve, el instrumento no está roto.

### Taxonomía de auditoría de citas — la clase que ningún auditor debe resolver por criterio propio

Cuando una evaluación audita **afirmaciones ancladas a código** (`archivo.py:NNN`), las clases
son: `vigente` · `rota_por_movimiento` · `rota_por_renombre` · `rota_por_eliminacion` ·
`nunca_fue_cierta` · `no_concluyente`. Y una distinción que **se aplica por regla, no por
juicio individual**:

> **Presencia textual ≠ vigencia semántica.**
>
> Que el string que la cita nombra **aparezca** en la línea citada no la hace vigente. La
> afirmación completa tiene que sostenerse. Si el string está en un contexto que **no hace** lo
> que la cita afirma —dentro de un mensaje de texto, de un comentario, de un reporte generado—
> la cita **no es vigente**, por más que el `grep` la encuentre.

**Caso fundador (PRUEBA-A, cita #33).** Un artefacto afirmaba que el evento
`command_validator_shadow` **tiene un consumidor real y por eso no se puede retirar**, y citaba
un archivo de test. El string estaba exactamente en la línea citada. Pero estaba dentro de un
`lines.append("acumular \`event=command_validator_shadow\`...")` — texto de la sección
«próximo paso recomendado» de un **reporte generado**. El test corre una batería offline contra
un JSON de casos: **no lee el evento, no lo acumula, no lo consume**. La cita se sostenía por
coincidencia de `grep`, no por consumo.

**Tercera instancia de la misma clase** en este framework: *existencia no es operación*. Un
símbolo que existe no está cableado; un hook instalado no está disparando; **un string presente
no está siendo consumido**. La distinción se enuncia acá para que un auditor futuro la aplique
como regla —y quede obligado a mirar el contexto de ejecución— en vez de descubrirla por
criterio propio cada vez, que es como se pierde.

**Cuarta instancia, y la que le agrega una cara nueva a la clase (2026-08-26).** Un guard puede estar *operando* y aun asi no dejar rastro de que opero. `scope_guard` acumulo 1,542 evaluaciones con cero actividad registrada, y una auditoria de uso lo leyo como 0% de utilidad: la rama que emite `passed` era **inalcanzable**, porque de sus 9 call sites 8 no le pasaban el `root` que `_ev()` necesita. El cero no era del guard, era de su logger. Del lado del codigo la clase ya tenia nombre en `framework_coupling.md` —**presente-e-inalcanzable**, con `proyecto_gate.py` como caso fundador **ya corregido**—; del lado del registro, que es donde un auditor la encuentra, se llama **INSTRUMENTO-CIEGO**.

> **Para un auditor, la regla operativa es esta:** antes de leer el cero de un instrumento como un hecho sobre el mundo, **verifica que ese instrumento pueda emitir el valor que no estas viendo**. Un detector que nunca emitio `passed` no te esta diciendo que nada paso; te esta diciendo que no sabe decirlo. La distincion importa porque los dos ceros piden acciones opuestas: uno justifica retirar el mecanismo, el otro justifica arreglarlo — y confundirlos apaga guards vivos.

Y la leccion de arriba, en su forma mas incomoda: la clase **ya estaba escrita** cuando esto paso. Lo que fallo no fue nombrarla sino **barrer la familia** — el fix se detuvo en el archivo donde se descubrio y el gemelo siguio mintiendo. Una clase de defecto no esta cerrada por tener su caso fundador resuelto.

### L5 — El instrumento se mantiene constante, o la línea base se re-audita

**Una re-medición que cambia el objeto Y el instrumento a la vez no mide ninguno de los dos.**

Caso resuelto: la **PRUEBA-A** corrigió el conocimiento de `adv` y re-midió. Pero la línea base
la había auditado el operador leyendo un dossier, y la re-medición la auditó un agente
independiente que **verificaba cada cita por comando** y rechazaba coincidencias parciales. Dos
cambios simultáneos, un solo delta.

**Lo que se creyó, y lo que midió el control.** Al detectar el defecto se estimó la magnitud
del confound por aritmética: «nunca fue cierta» bajó 102 y «rota» subió 163, así que **~61
citas** parecían atribuibles al cambio de auditor. Después se corrió el control —el auditor
nuevo sobre la muestra **original**, mismo prompt, mismo commit— y el efecto real fue de
**3 citas de 48**.

`[D]` **La estimación erró por un factor de 20.** El error no fue de cuentas sino de método:
se compararon dos muestras **distintas** y se atribuyó al instrumento todo el residuo que el
muestreo no explicaba. Un residuo entre muestras distintas es varianza **más** efecto, sin
separar.

**Ese es el filo de la lección, y es peor que «no se puede separar»:**

> Un confound sin control corrido **no tiene tamaño**, y un confound sin tamaño se usa —sin
> querer— para explicar cualquier resultado incómodo. La estimación a ojo no es una
> aproximación: en el caso fundador fue 20 veces la magnitud real.

**Regla, en cualquiera de sus dos formas — las dos valen:**

1. **Instrumento constante:** la re-medición usa el mismo auditor, el mismo procedimiento y el
   mismo nivel de exigencia que la línea base; o
2. **Línea base re-auditada:** si el instrumento cambia —y a veces debe cambiar, porque el
   nuevo es mejor— **la línea base se vuelve a medir con el instrumento nuevo antes de
   comparar**. Una pasada más del auditor separa lo que ninguna aritmética separa.

La segunda es casi siempre barata: la muestra original ya está identificada y el instrumento ya
existe. En el caso fundador el control costó **una corrida de agente**; la conclusión errónea
habría costado un re-extract completo del pipeline, justificado sobre una comparación que no
significaba lo que se dijo que significaba.

**Y el control paga aunque confirme el confound:** acá lo redujo de sospecha grande a 3 citas, y
con eso **fortaleció** el veredicto adverso en vez de debilitarlo — ya no se podía atribuir el
resultado a un instrumento más duro.

**Corolario:** un instrumento **mejor** no arregla la comparación — la rompe igual. La mejora
del instrumento y la mejora del objeto se miden por separado o no se miden.

## Limitación que casi siempre aplica, y se declara

**El juez ciego rara vez es posible.** El experimento B2 usó etiquetado X/Y/Z y un juez
que no sabía qué condición miraba. Un operador solo no puede replicarlo.

Mitigaciones aceptables, en orden de fuerza:
1. Casos tomados de artefactos declarados **antes** de la evaluación (`familias.yaml`,
   `fix_log`), no de hallazgos de la sesión en curso.
2. Procedimiento de consulta pre-registrado, mecánico e idéntico para todos los casos.
3. Clases de precisión —falsos positivos— que el operador no puede desear.

Sin juez ciego, el resultado vale como **coherencia interna, no como eficacia probada**.
Ese es el mismo veredicto que el ledger dio al dogfood de `nexus-rpe`. Se declara en el
reporte, no se omite.

## Verificación de un banco (antes de correrlo)

- ¿Está cerrado y escrito antes de ejecutar la primera prueba?
- ¿Tiene >=2 clases y >=3 preguntas por clase?
- ¿Cada verdad-base se derivó por comando y está marcada `[D]`?
- ¿El criterio dice qué es perder, no solo qué es ganar?
- ¿Hay línea base con su costo real?
- ¿Hay control positivo? (L2)
- ¿El control positivo está libre de los discriminantes de las demás clases? (L4)
- ¿La condición de victoria es ganable por algún candidato concebible? (L3)
- Si es una re-medición: ¿el instrumento es el mismo que el de la línea base, o la línea base
  se re-auditó con el instrumento nuevo? (L5)
- ¿La consecuencia de ganar y de perder está comprometida por escrito?
- ¿Se declaró la ausencia de juez ciego y su mitigación?

Una respuesta «no» → el banco no está cerrado. Correrlo produce un número, no evidencia.

## Casos resueltos bajo este protocolo

| Evaluación | Reporte | Veredicto |
|---|---|---|
| Graphify (grafo de conocimiento) | `EVAL_graphify-reporte-formal.md` | RETIRO con resultado negativo declarado |
| `ast-grep` (búsqueda estructural) | `EVAL_ast-grep-banco-cerrado.md` | banco cerrado, pendiente de correr |
| PRUEBA-A (corregir el conocimiento de adv y re-medir) | `EVAL_prueba-A-reporte.md` · criterios: `EVAL_prueba-A-criterios-sellados.md` (sello `278f981`) | **CORRECCIÓN INSUFICIENTE**. C-A3 y C-A4 pasan (fabricación 147→23 ambiguas); C-A1 y C-A2 fallan (vigencia 34% contra >=80%). Causa: el remedio quirúrgico preserva la línea y la rotura dominante **es** de línea. Hallazgo mayor: **ancla a símbolos, no a líneas interiores** — `familias.yaml` (cita definiciones) 100% vigente contra `flows.yaml` (cita líneas interiores) 23% |
| `codegraph` v1.6.0 (capa computada del atlas) | `EVAL_codegraph-reporte.md` · banco: `EVAL_codegraph-banco-cerrado.md` | **ADOPTA**, con C3/C4/C5 como NO-CUBRE declarado. Trayecto: RETIRO firmado con el criterio original → objeción **posterior a la firma** (L3 condición inganable · L4 control positivo contaminado) → re-medición única con regla firmada antes de medir → C1.2 `classify_plugin` **16/16, cero fantasmas**, a **2,020 tokens contra 12,087** del método actual |
