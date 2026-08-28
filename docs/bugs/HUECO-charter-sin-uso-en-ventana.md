---
id: HUECO-charter-sin-uso-en-ventana
tipo: hueco
ambito: framework
titulo: nexus-charter no se activa desde antes del horizonte del sensor
estado: registrado
clase: ninguna_aplico
skills: [nexus-charter]
familia: mecanismo-completo-sin-adopcion
severidad: baja
detectado:
  fecha: "2026-08-27"
  por: skill_metrics
  evidencia: >-
    nexus-charter: 0 sesiones, 0 episodios, sin registro en la ventana de 30 dias que ve el
    sensor. Su unica invocacion escrita en history.jsonl es del 2026-07-09, anterior al horizonte
    de los transcripts. Es una de las 5 skills sin registro, junto con atlas, code-review, impact
    y trace — y de esas, dos ya estan retiradas.
verificador: python nexus/tools/progreso.py --charter-sin-uso
verificador_clase: unitario
fallo_registrado:
  fecha: "2026-08-27"
  sha: 0cb42d0
  salida: "nexus-charter: 0 sesiones / 0 episodios en la ventana; ultima invocacion escrita 2026-07-09"
precondiciones:
  - {cmd: "python nexus/tools/skill_metrics.py --guardia --dias 7", razon: "sin sensor vivo, el cero no significa nada"}
condicion_activacion:
  forma: atribucion
  valor: nexus-charter
---

## Por que es una ficha aparte y no la misma que el 1-de-9

Son dos hechos distintos con la misma familia. `HUECO-charter-instanciado-1-de-9` mide el
**resultado**: existe un charter de nueve posibles. Esta mide el **uso**: la skill que los
produce no corre. Una podria ser falsa sin la otra —el charter podria instanciarse copiando la
plantilla a mano, o la skill correr y no terminar en artefacto—, y separarlas permite que cada
una tenga su propio verificador.

## El limite que esta ficha declara de entrada

`0 episodios` **no significa "muerta"**: el sensor mira una ventana movil de 30 dias, y la unica
invocacion conocida es anterior a esa ventana. Por eso la precondicion exige que el guardia del
sensor este en verde antes de creerle al cero — con el sensor mudo, toda skill parece sin uso, y
eso no es un hallazgo sino la ausencia de medicion.

## Cobertura

La misma que la ficha hermana: la iniciativa `puerta-de-entrada`. Si el nivel iniciativa se
adopta y el charter queda para lo que ya cubre (L1-L2 donde existe), esta ficha se cierra por lo
que decida el architect sobre la skill, no por hacerla correr a la fuerza.

Se estampa `cubierto` con la version de `puerta-de-entrada` cuando esa iniciativa cierre.

## Historial

- **2026-08-27** — detectada al medir el uso real de skills. `registrado` con verificador y
  fallo registrado el mismo dia.
