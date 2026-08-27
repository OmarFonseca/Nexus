---
id: HUECO-health-sin-corrida-no-avisa
tipo: hueco
ambito: framework
titulo: El instrumento de salud del framework no corre solo, y su desactualizacion no avisa
estado: detectado
clase: ninguna_aplico
skills: [nexus-health]
severidad: media
detectado:
  fecha: "2026-08-27"
  por: matriz_de_cobertura_P1_P8
  evidencia: >-
    El health report mas reciente (health-e5dba9f-62.yaml) es del 2026-08-13 y estampa
    nexus_core_version 1.25.0. Esa era la version correcta ESE dia: CORE subio a 1.28.0 el
    2026-08-19 (c7acdcf). O sea que no hay error de estampado — hay 14 dias y 3 versiones de
    CORE sin una sola corrida de health, y nada lo dijo. La matriz de cobertura lo encontro
    de casualidad, leyendo el reporte por otro motivo.
verificador: null
verificador_clase: unitario
fallo_registrado: null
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

## Por que `verificador: null` hoy

No hay todavia un comando que falle cuando este hueco esta presente. Escribirlo es parte de
cubrirlo, no de detectarlo. La forma probable —comparar la fecha del ultimo `health_reports/*.yaml`
y su `nexus_core_version` contra `CORE.md`, y avisar en el parte de guardia— es exactamente la
clase de aviso que el parte ya emite para el mapa operacional viejo. Sin ese comando, este hueco
solo puede cerrarse por la via 2 (observacion, `[I]`), nunca por la via fuerte.

## Historial

- **2026-08-27** — detectado. Estado: `detectado`. Sin cubrir.
