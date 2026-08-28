---
# PLANTILLA — plan de nivel INICIATIVA. Copiar a `.nexus/_plan-<nombre>.md` y reemplazar.
# Nivel TAREA (pasos con [ ] [>] [x]) sigue siendo lo normal: ver GUIA-PLAN-VIVO. Esta plantilla
# es para lo que cruza el umbral, y no se usa "por las dudas" — un plan de tres pasos con stages
# y DoD es ceremonia, y la ceremonia se abandona.
#
# REGLA DE FORMA que cuesta cara si se ignora: NINGUN valor puede contener la marca de cierre
# del front-matter (tres guiones). El lector corta ahi y el plan queda ilegible sin dar error.
# Paso dos veces al escribir el plan de `puerta-de-entrada`, con el YAML aparentemente sano.

iniciativa: <nombre-en-kebab>
objetivo: "<que queremos lograr, en una frase que se pueda contrastar>"     # L1
inicio: "<YYYY-MM-DD>"
baseline: "<contra que se compara el resultado: un archivo, una medicion, un estado datado>"

# L2 — lo que NO incluye, declarado ANTES de ejecutar. No es una lista de deseos: cada entrada
# lleva su por_que, porque un fuera-de-alcance sin motivo se reabre en la primera discusion.
fuera_de_alcance:
  - que: "<lo que queda afuera>"
    por_que: "<por que queda afuera>"

stages:
  - id: S0
    nombre: Definición
    peso: 10                      # los pesos de stages suman 100
    entrada: null                 # S0 no tiene entrada: es el arranque
    salida: "<que existe cuando S0 termina>"
    checkpoints:                  # los pesos de checkpoints suman 100 DENTRO del stage
      - id: S0.1
        nombre: "Objetivo y fuera_de_alcance declarados en el plan"
        peso: 50
        verificador: 'grep -q "^objetivo:" <ruta-del-plan> && grep -q "^fuera_de_alcance:" <ruta-del-plan> && echo OK'
      - id: S0.2
        nombre: "<lo que el architect tiene que decidir para que S0 cierre>"
        peso: 50
        verificador: manual
        evidencia: null           # {fecha, quien, artefacto} — sin los tres, NO suma

  - id: S1
    nombre: <nombre>
    peso: 30
    entrada: "S0 al 100%"         # una entrada no cumplida NO oculta el stage: lo marca
    salida: "<condicion de salida, verificable>"
    checkpoints:
      - id: S1.1
        nombre: "<lo que solo puede volverse cierto EJECUTANDO este stage>"
        peso: 100
        verificador: pendiente    # `pendiente` = el comando no existe todavia. Vale 0 y se
                                  # muestra distinto de NO_VERIFICABLE (existe y no pudo correr)

scope_changes: []                 # lo que aparece fuera del objetivo: se registra, no se absorbe
                                  # decision: registrado | absorbido:<stage> | diferido | descartado
                                  # `absorbido:` exige ademas `checkpoint: <id>` que lo cite

dod:                              # L7 — cuando los criterios pasan, se para
  - id: D1
    criterio: "<como sabemos que funciona, no que esta escrito>"
    verificador: pendiente
  - id: D2
    criterio: "<el criterio de ADOPCION: que alguien lo use sin que se lo pidan>"
    verificador: manual
    evidencia: null
---

## Narrativa

Qué se está haciendo y por qué, en prosa. Aquí van las mediciones (porcentajes de medición sí;
porcentajes de progreso no — esos los calcula `progreso.py` corriendo los verificadores).

### Reglas del formato, en corto

- **Ningún porcentaje de progreso se escribe a mano.** `python nexus/tools/progreso.py --plan <ruta>`
  lo calcula ejecutando los verificadores. Un plan que declara su propio avance mide el optimismo
  de quien lo escribe.
- **Todo verificador se acepta con su prueba en ambas direcciones** (doctrina C5): pasa contra lo
  real y falla contra su ausencia. Una sola dirección no distingue un verificador que mide de uno
  que siempre dice lo mismo.
- **Un verificador por comando debe emitir salida al pasar** (de ahí el `&& echo OK`): `rc 0` sin
  salida es NO_VERIFICABLE, porque no distingue "se cumple" de "el comando no corrió".
- **`manual` sin `evidencia` completa no suma.** Fecha, quién y artefacto: los tres.
- **Un checkpoint mide lo que solo puede volverse cierto ejecutando su stage.** Si pasa antes de
  que el stage empiece, es un insumo: va a la condición de entrada, no a los checkpoints.
- **Nada de `---` dentro de un valor del front-matter** (ver la nota de arriba).
