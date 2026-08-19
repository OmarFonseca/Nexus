# DESIGN — Verificador independiente (track PROPIOCEPCIÓN, entrega 2)

**Estado: PROPUESTA. Sin código hasta que el architect apruebe.**
El gate que el architect impuso: sin (a) clase de afirmaciones no-mecanizables, (b) aislamiento
real con el límite mismo-modelo declarado, y (c) gatillo desde el log — no hay implementación.

---

## 0. El problema que intenta atacar

CORE §2.6 lo declara sin adornos: el reviewer pass es **adversarialismo estructurado, no
independencia**. Los seis sombreros, el kill-check y el reviewer los corre **el mismo modelo
que produjo la afirmación, en el mismo contexto**, y por lo tanto con los mismos puntos ciegos.
La única tierra externa es `architect_verified`, que es escaso por definición — depende de que
un humano mire.

Esta sesión dio la evidencia más clara de cuánto importa: **dos auditorías completas no vieron
la corrupción de caracteres ni el paso adversarial mal ubicado**, y el hallazgo que sí los
destapó vino de usar el framework, no de revisarlo.

---

## (b) Qué aislamiento REAL ofrece — el límite declarado COMO límite

Corrección del architect, aceptada: mi propuesta original vendía "contexto separado" como
independencia. **No lo es.**

| Nivel | Qué elimina | Qué NO elimina | Costo |
|---|---|---|---|
| Mismo contexto (hoy) | nada | contaminación de contexto + correlación de modelo | ~0 |
| **Contexto separado** | contaminación por contexto: el verificador no ve el razonamiento que generó la afirmación, solo la afirmación y el código | **correlación por modelo: los sesgos de familia viajan completos** | bajo |
| Modelo distinto | además, parte de la correlación de familia | sesgos compartidos por corpus de entrenamiento | medio |
| **Verificación mecánica** | todo lo anterior — no razona, ejecuta | solo cubre lo mecanizable | bajo, una vez escrito |

**El límite, dicho sin eufemismo:** contexto separado con el mismo modelo es un *segundo médico
del mismo hospital y la misma escuela*. Mejor que autodiagnóstico. No es segunda opinión.
Cualquier reporte que produzca debe declarar ese límite en su salida, no en un apéndice.

**Evidencia que ordena la escalera, y es dura:** `check_manifest.py` atrapó un falso ciclo
`correct↔debug` **en su primera corrida** — un defecto que ningún reviewer pass del año
encontró. Y `check_wiring` W4 diagnosticó correctamente el caso de H-02 que dos revisiones
humanas más un experimento manual habían diagnosticado mal primero.

### Regla derivada (esta es la parte que gobierna el diseño)

> **Todo lo mecanizable va a checks. El verificador LLM-en-contexto-limpio es SOLO para lo que
> no puede mecanizarse.**

Corolario incómodo pero honesto: **cada vez que se identifique una clase de afirmación
verificable por el verificador, primero hay que preguntarse si es mecanizable.** Si lo es, el
verificador pierde ese caso — y eso es una victoria, no una derrota del diseño.

---

## (a) Qué clase de afirmaciones verificaría, que NO sean mecanizables

Criterio de admisión: la afirmación debe ser **falsable pero no computable**. Si un script
puede decidirla, no entra.

### Entran (candidatas reales)

| Clase | Ejemplo concreto | Por qué NO es mecanizable |
|---|---|---|
| **Suficiencia de la causa raíz** | "el orden invertido en `_CANCEL_INPUT_HIERARCHY` explica el síntoma reportado" | Un check verifica que el `file:line` exista y que el excerpt coincida (ya lo hace el gate del ancla). Lo que no puede es juzgar si esa causa **basta** para producir ese síntoma — eso es razonamiento causal sobre el dominio. |
| **Correspondencia regla ↔ código** | "BR-116 dice orden canónico teléfono>placa, y este código lo implementa" | Comparar una regla en prosa contra una implementación exige entender ambas. Un check confirma que la evidencia apunta a un archivo vivo, no que el código *signifique* lo que la regla dice. |
| **Completitud de un alcance declarado** | "el `final_scope` de este fix cubre todo lo que el cambio toca" | El diff es mecánico; que el scope esté *completo* respecto de las consecuencias semánticas, no. Es el punto exacto que H-19 atacaba. |
| **Falsabilidad del ejemplo antes/después** | "con esta entrada, hoy pasa X y con el fix pasará Y" | Que el diff no sea vacío es mecánico. Que el ejemplo sea *el que discrimina* la hipótesis —y no uno que pasaría igual con o sin fix— es juicio. |

### NO entran (mecanizables — van a checks, y varios ya existen)

- Evidencia que resuelve · excerpt que coincide → **ya lo hace** el gate del ancla de REGISTRY.
- Cobertura del manifiesto, grafo cerrado, ciclos → **ya lo hace** `check_manifest`.
- Enforcement declarado vs instalado vs vivo → **ya lo hace** `check_wiring` W1–W4.
- Consistencia de versiones, encoding, vocabulario → **ya lo hace** `check-consistency`.
- "¿La suite de tests pasó?" → lo ejecuta CORRECT; no necesita opinión.

---

## (c) Gatillo — qué evento del log lo dispara

Un verificador sin gatillo es un reviewer pass más caro. Nunca corre "por si acaso": lo
dispara un **evento del log de instrumentación**, y por eso esta entrega depende de la 1.

| Gatillo (evento) | Por qué ESE momento | Frecuencia esperada |
|---|---|---|
| `fix` cierra con `root_cause_confidence: [E]` **sin** haber pasado por `debug` | Es la combinación de máximo riesgo: se declara certeza sin runtime. Exactamente lo que M3 acota | baja |
| `registry` va a congelar una BR `system_wide` | Contamina todo análisis posterior si está mal (§15.2 la carga siempre). Es donde el architect ya decidió exigir sello humano — el verificador **precede**, no reemplaza | baja |
| `correct` propone `candidate_resolved` cubriendo >1 step | Declarar saldada deuda ajena con alcance amplio; H-19 acotó quién confirma, no cuánto se afirma | media |
| 3 hipótesis muertas seguidas en un mismo FIX | Señal de que el marco de análisis puede estar equivocado, no solo las conjeturas | baja |

**Presupuesto:** si el gatillo dispara en más del ~10% de las corridas, el gatillo está mal —
se recorta, no se acepta el costo. Medible con el propio log (condición C2).

---

## Diseño mínimo, si se aprueba

- **Un subagente**, contexto limpio, **sin acceso al razonamiento** que produjo la afirmación.
  Recibe: la afirmación, el `file:line` citado y el código. Nada más — ver el razonamiento
  reintroduce la contaminación que justifica el mecanismo.
- **Su tarea es refutar**, no evaluar: *"encontrá por qué esta afirmación es falsa"*. Devuelve
  `refuta` / `no_puede_refutar` / `insuficiente`. Nunca "aprueba": no puede.
- **Su salida es un evento del log**, no una autoridad. No bloquea. Alimenta el ledger y, si
  refuta, degrada la confianza declarada — que es lo que el framework ya sabe manejar.
- **Declara su límite en cada salida:** "mismo modelo, contexto aislado — reduce contaminación
  de contexto, no correlación de modelo".

## Qué mediría su valor (para poder retirarlo)

Igual que B2 mató al aparato adversarial por default, esto debe poder morir: **tasa de
refutación**. Si en N disparos refuta ~0, o refuta cosas que un check habría atrapado más
barato, se retira. Y si refuta cosas reales, el paso siguiente **no** es usarlo más: es
preguntarse si esa clase ya se volvió mecanizable.

---

## Recomendación

**Construirlo solo después de que la entrega 1 tenga N sesiones de datos.** Razón: los
gatillos propuestos son `[H]` — están derivados de dónde *creo* que está el riesgo, no de
dónde el log muestre que está. Implementarlo antes sería elegir gatillos por intuición en un
framework cuya tesis es que la intuición no basta.
