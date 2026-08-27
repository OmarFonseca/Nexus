---
id: HUECO-health-sin-corrida-no-avisa
tipo: hueco
ambito: framework
titulo: El instrumento de salud del framework no corre solo, y su desactualizacion no avisa
estado: registrado
clase: ninguna_aplico
skills: [nexus-health]
familia: skill-con-historico-que-deja-de-correr
severidad: media
detectado:
  fecha: "2026-08-27"
  por: matriz_de_cobertura_P1_P8
  evidencia: >-
    El health report mas reciente (health-e5dba9f-62.yaml) es del 2026-08-13 y estampa
    nexus_core_version 1.25.0. Esa era la version correcta ESE dia: CORE subio a 1.28.0 el
    2026-08-19 (c7acdcf) y a 1.29.0 el 2026-08-27. O sea que no hay error de estampado — hay
    14 dias y cuatro versiones de CORE sin una sola corrida de health, y nada lo dijo. La matriz
    de cobertura lo encontro de casualidad, leyendo el reporte por otro motivo.
verificador: python nexus/tools/progreso.py --frescura "nexus/health_reports/*.yaml" --dias 14 --contra-core
verificador_clase: unitario
fallo_registrado:
  fecha: "2026-08-27"
  sha: "6d1bc16"
  salida: "health-e5dba9f-62.yaml: se produjo contra CORE 1.25.0, hoy es 1.29.0"
precondiciones: []
condicion_activacion:
  forma: comando
  valor: "test -f nexus/CORE.md"
---

## Por que es un hueco y no un bug

`nexus-health` no esta rota: cuando corre, corre bien (63 reportes, verdict HEALTHY el ultimo).
El hueco es que **nadie la corre y nadie se entera**. Es la clase `ninguna_aplico`: existe la
skill, existe el artefacto, y aun asi el framework paso 14 dias sin que su propio instrumento de
salud dijera nada.

Agrava el caso que sea justamente el instrumento de medicion: `audit_ledger.yaml` ya tiene escrita
la leccion —*"el instrumento de medicion tambien acumula drift, y nadie lo audita salvo que se lo
audite a proposito"*— y este es el mismo defecto una capa mas afuera. El ledger se desactualizo y
alguien lo noto; health se desactualizo y lo noto una matriz que buscaba otra cosa.

## El verificador, y por que mide DOS cosas

`progreso.py --frescura <glob> --dias N --contra-core` responde dos preguntas distintas sobre el
ultimo artefacto de una skill:

- **antiguedad** — cuantos dias hace que se produjo;
- **version** — contra que `nexus_core_version` se produjo, comparado con el CORE de hoy.

La segunda es la que atrapa este caso. El reporte del 2026-08-13 estampa 1.25.0 y **era correcto
ese dia**: no esta mal estampado, esta viejo. Confundir "estampa mal" con "nadie la corrio" fue
exactamente el error que se cometio al leerlo por primera vez, y el verificador separa las dos
cosas en su salida en vez de dejarlas al criterio de quien lo lea.

Probado en las tres direcciones que importan (doctrina C5):

| caso | salida | rc |
|---|---|---|
| health, hoy | `se produjo contra CORE 1.25.0, hoy es 1.29.0` | 1 |
| artefacto reciente | `al dia (0 dias, 1 artefactos)` | 0 |
| glob sin artefactos | `la skill nunca produjo, o su salida cambio de ruta` | 1 |

El tercer caso importa tanto como los otros dos: "nunca produjo" es un diagnostico DISTINTO de
"esta vieja", y un verificador que los colapsara mandaria a correr una skill cuando el problema
real es que su salida cambio de ruta.

## A que otras skills aplica esta misma ficha

El verificador es generico a proposito. Del catalogo, las que dejan historico fechado y por lo
tanto lo admiten:

| skill | artefacto | ¿deberia tener ficha? |
|---|---|---|
| `nexus-health` | `nexus/health_reports/*.yaml` | **si — esta ficha** |
| `nexus-sentinel` | `.nexus/drift_history/*` | por evaluar. Su serie es la mejor evidencia de que el framework funciona (score de 0 a 443 siguiendo el estado real del proyecto), y por eso mismo que se quede quieta es senal |
| `nexus-audit` | `.nexus/audit.yaml` + historicos | por evaluar |
| `nexus-code-review` | `.nexus/code_review_reports/*` | por evaluar |
| `nexus-testing` | `.nexus/testing_reports/*` | por evaluar |

**No se crean las cuatro fichas restantes en esta pasada.** Cada una necesita su propio umbral
—`sentinel` deberia correr mucho mas seguido que `audit`— y un umbral inventado produce avisos
que nadie cree, que es como se muere un tablero. Se declara el patron; los umbrales los decide el
architect skill por skill.

## Cobertura propuesta

Que el aviso llegue solo: el parte de guardia ya emite el aviso de mapa operacional viejo, y este
es de la misma forma. Mientras eso no exista, el hueco se detecta solo si alguien corre el
verificador a proposito — que es la mitad del problema que la ficha describe.

## Historial

- **2026-08-27** — detectado por la matriz de cobertura.
- **2026-08-27** — `registrado`. Verificador generico escrito y probado en tres direcciones; el
  patron queda declarado para las otras cuatro skills con historico, sin inventarles umbral.
