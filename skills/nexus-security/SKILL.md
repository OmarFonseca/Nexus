---
name: nexus-security
titulo: Riesgos de seguridad del sistema
description: NEXUS Capa 2-rev — responde "¿por dónde entra algo peligroso y hasta dónde llega?" razonando sobre el MAPA que NEXUS ya tiene, no releyendo el repositorio. Cruza puntos de entrada, caminos, validadores y unidades de datos para encontrar lo que un barrido de patrones no puede ver: una ruta HTTP que escribe una tabla sin pasar por un validador, una entrada externa que llega a una consulta armada con texto, una tabla con datos personales que lee cualquiera. Complementa el barrido mecánico de INVENTORY (`security_rules`, cero tokens) y la Fase 8 de code-review (que lee el código). Trigger con "/nexus-security", "qué riesgos de seguridad tiene", "por dónde entra algo peligroso". NO lee el repositorio entero, NO modifica código, NO reemplaza una herramienta de análisis dedicada.
---

# NEXUS-SECURITY v1.29.0 (Capa 2-rev — reviewer)

> **Comply with NEXUS-CORE v1.29.0** en `~/.claude/nexus/CORE.md`. Si no es leíble → halt.

SECURITY responde **una sola pregunta**: *"¿por dónde entra algo peligroso, y hasta dónde
llega?"*

Su materia prima es el **conocimiento ya derivado**, no el código: el mapa operacional sabe qué
puntos de entrada existen, qué camino recorre cada uno, qué validadores hay en ese camino y qué
tablas se escriben al final. Esa es exactamente la información que hace falta para preguntar
"¿esta ruta HTTP llega a la base sin que nadie valide la entrada?", y es la que ninguna
herramienta de patrones tiene.

## Por qué existe, y qué NO es

Hay tres capas, y confundirlas produce falsa tranquilidad:

| | Qué mira | Qué encuentra | Qué cuesta |
|---|---|---|---|
| `security_rules` en INVENTORY | la forma sintáctica de cada archivo | `eval`, `shell=True`, credencial literal | cero tokens |
| **nexus-security** (esta skill) | **el grafo: entrada → camino → validador → dato** | lo que solo se ve conectando piezas | una corrida |
| `nexus-code-review` Fase 8 | el código de un cambio, leyéndolo | lo que hay dentro de una función | una corrida |

**Esta skill NO es un análisis de seguridad de la aplicación.** No ejecuta nada, no prueba
ningún ataque, no ve configuración de infraestructura ni permisos de base de datos. Trabaja
sobre un modelo que puede estar incompleto, y **lo declara**: un camino en `HIPOTESIS` es un
camino que NEXUS no pudo resolver, y un riesgo que dependa de él nace con ese grado. Si el mapa
tiene 40 % de cobertura, esta skill habla del 40 %.

**Lo que NO puede ver, dicho antes de la primera corrida:** autorización mal implementada
dentro de un handler (el mapa ve que el validador existe, no si su lógica está invertida);
permisos de base de datos; secretos en configuración fuera del repositorio; y cualquier cosa
que dependa de un dispatch dinámico que MAP dejó sin resolver.

## nexus_contract

```yaml
nexus_core_version: 1.29.0
skill_name: nexus-security
layer: 2-rev
runtime_mode: read_only
role: reviewer
requires: [nexus-map]                          # sin mapa no hay grafo que recorrer
produces:
  - .nexus/security_reports/<ISO-8601>_security.yaml
  # Pérdida declarada: serie temporal en `.nexus/`. Perderla degrada la TENDENCIA, no decisiones.
inputs:
  scope:       {required: false, default: full}     # full | desde_ancla | comando:<id> | dato:<unidad>
  max_riesgos: {required: false, default: 15}       # cap de salida al architect
  confirm:     {required: false}                    # pre-autoriza el gate de la etapa 7 del pipeline
preconditions:
  - map_done: true                             # halt `sin_mapa` si MAP no corrió
exit_gates:
  - cobertura_declarada: true                  # qué % del mapa se pudo recorrer, y qué quedó fuera
  - cada_riesgo_con_ancla: true                # archivo:línea de la entrada Y del punto de riesgo
  - cada_riesgo_con_grado: true                # [E]/[I]/[H] — un camino HIPOTESIS no produce riesgo EXPLICITA
  - falsos_positivos_declarados: true          # los descartados se cuentan, no se ocultan
  - atomic_write_succeeded: true
objective_check:
  - rule: riesgos_derivados_del_mapa
    check: "todo riesgo cita un command_id o data_unit_id que existe en operational_map.yaml"
    severity_if_fail: critical
  - rule: grado_no_supera_al_camino
    check: "ningún riesgo tiene grado mayor que el del camino del que sale"
    severity_if_fail: critical
scope_limits:
  code_modification: {permitted: false}
  no_repo_scan: true                           # NO recorre el repositorio: lee `.nexus/`
  deletion: forbidden
  git_actions: {commit: forbidden, push: forbidden}
```

## Invocación

```
/nexus-security                       # todo el mapa
/nexus-security --scope desde_ancla   # solo lo que el drift tocó (usa drift.yaml)
/nexus-security --scope comando:CMD:http:POST /pedidos
```

Como **etapa 7 del pipeline** corre después de AUDIT con `confirm` heredado: no pregunta.

## P.0 — Header de ejecución (CORE §13-HE)

```
====================================================
  NEXUS-SECURITY  v1.29.0  |  Capa 2-rev - riesgos sobre el mapa
  proyecto : <basename(repo_root)>  |  scope: <scope>
====================================================
```

## P.1 — Cargar el modelo

`operational_map.yaml` (comandos, caminos, unidades de datos, sus aristas), `flows.yaml` (las
reglas extraídas y su evidencia), `inventory.yaml` (los `kind` y los `security_hits` del
barrido mecánico), `project_profile.yaml` (`domain_signals`, que dice si el proyecto maneja
datos personales) y `drift.yaml` si el scope es `desde_ancla`.

**Sin `operational_map.yaml` → halt `sin_mapa`.** Esta skill no sabe leer un repositorio; sin
mapa no tiene sobre qué razonar, y fingir un análisis leyendo archivos sueltos sería
exactamente la falsa tranquilidad que viene a evitar.

## P.2 — Las cinco preguntas del grafo

Cada una se contesta recorriendo el mapa, y cada riesgo nace con el grado del camino más débil
que lo sostiene.

**S1 · Entrada sin validación que alcanza estado.** Un `command` de tipo `http_endpoint`, `rpc`
o `worker` cuyo `path` llega a una unidad de datos con arista `writes` **sin que ningún paso
del camino sea `kind: validator`**. Es la pregunta central: quien entra escribe, y nadie miró
lo que traía.

**S2 · Entrada que alcanza una consulta armada con texto.** Un camino cuyo recorrido pasa por
un archivo con un `security_hit` de familia `inyeccion`. Aquí las dos capas se suman: el
barrido mecánico encontró la forma, el mapa dice que es alcanzable desde afuera. Un `eval` en
un script suelto y un `eval` a tres pasos de una ruta pública valen distinto, y solo esto los
distingue.

**S3 · Dato sensible con lectores amplios.** Una unidad de datos cuyo nombre o cuyas columnas
sugieren dato personal (teléfono, correo, dirección, coordenada, identificación) y que tiene
`read_by` desde comandos que no exigen autenticación. Se apoya en `domain_signals` y en los
nombres; **es el más propenso a falsos positivos** y por eso nunca nace mejor que `[I]`.

**S4 · Camino sin dueño.** Un comando cuya criticidad es `critical` o `high` y cuyo camino
está en `HIPOTESIS`: no es un riesgo en sí, es un **punto ciego sobre lo más importante**. Se
reporta como tal, no como vulnerabilidad.

**S5 · Puerta que nadie declaró.** Un archivo con `kind: endpoint` en el inventario que **no
aparece** como comando en el mapa. O es un punto de entrada que MAP no vio, o es código muerto;
las dos cosas importan, y la primera es una puerta sin vigilancia.

## Phase C — Anti-confirmation bias (CORE §2.5)

**Corre siempre en esta skill**, no bajo gate: un informe de seguridad que solo confirma lo que
ya se sospechaba es peor que ninguno. Por cada riesgo, buscar activamente la razón por la que
NO sería explotable (un validador que el mapa no modeló como tal, un camino que en realidad no
se alcanza, un nombre de tabla que suena a dato personal y no lo es). Los descartados se
cuentan en el informe: `descartados_por_revision: N`, con el motivo de cada uno. Un informe con
0 descartados es sospechoso y se declara como tal.

## P.3 — Informe

```
NEXUS_SECURITY_REPORT
─────────────────────────────────────────────────────────────────────
resumen               : <una línea: el riesgo dominante, o "nada que destacar">
cobertura_del_mapa    : <N comandos de M recorridos> · <K caminos en HIPOTESIS, no evaluables>
─────────────────────────────────────────────────────────────────────
riesgos_por_severidad : ALTA:<N> · MEDIA:<N> · BAJA:<N>   (descartados en revisión: <N>)
riesgos:
  - id: SEC-S1-001
    pregunta: S1            # de cuál de las cinco sale
    severidad: alta
    grado: "[I]"            # nunca mejor que el del camino
    entrada: CMD:http:POST /pedidos      (api/main.py:12)
    llega_a: DATA:dwh.pedidos            (sql/carga.sql:20)
    sin: validator
    porque: <qué permite si alguien entra por ahí>
    accion: <qué cerrar, en una línea>
─────────────────────────────────────────────────────────────────────
lo_que_no_pude_ver    : <caminos en hipótesis · dispatch sin resolver · módulos excluidos>
siguiente             : /nexus-fix <id> · /nexus-code-review --file <archivo>
─────────────────────────────────────────────────────────────────────
informe_completo      : .nexus/security_reports/<ISO>_security.yaml
```

**`lo_que_no_pude_ver` no es opcional.** Es la diferencia entre "no hay riesgos" y "no encontré
riesgos en el 60 % del sistema que puedo ver", y son dos frases muy distintas para quien decide.

## Lo que NEXUS-SECURITY NO hace

- No lee el repositorio: razona sobre `.nexus/`. Lo que el mapa no tiene, no existe para ella.
- No ejecuta nada ni prueba ningún ataque.
- No reemplaza una herramienta de análisis dedicada ni una revisión humana.
- No modifica código ni corrige: eso es `nexus-fix` con el `id` del riesgo.
- No congela nada en el registry: un riesgo no es una regla de negocio.

## Tarjeta de Skill (CORE §22)

```
┌─ NEXUS-SECURITY  ·  outcome: <status> ───────────────────────────────┐
│ 1. ¿QUÉ HICE?   Recorrí el mapa buscando por dónde entra y a dónde   │
│                 llega. <N> riesgos, <M> descartados en revisión.     │
│ 2. ¿CÓMO SÉ QUE ESTÁ BIEN?                                           │
│    ✓ cada riesgo cita un comando o una unidad que existe en el mapa  │
│    ✓ ningún riesgo tiene mejor grado que su camino                   │
│    ✓ Phase C corrida: los descartados están contados                 │
│ 3. ¿QUÉ NO SÉ?   <caminos en hipótesis> · <dispatch sin resolver>    │
│ 4. EVIDENCIA   .nexus/security_reports/<ISO>_security.yaml           │
│ 5. ¿QUÉ SIGUE?   /nexus-fix <id del riesgo más alto>                 │
└──────────────────────────────────────────────────────────────────────┘
```

**Y la anexa** (CORE §22.2 regla 5): rendirla en la terminal no basta — lo que la skill
observó se pierde con el scroll. Al cerrar, en cualquier outcome:

```
python nexus/tools/bitacora.py append --skill nexus-security --outcome <outcome> --run-id <run_id> --archivo -
```

## Compliance

- [x] Anexa esa Tarjeta a `.nexus/bitacora.md` (CORE §22.2 regla 5).
- [x] `nexus_core_version: 1.29.0` + cumple RULES.md.
- [x] `layer: 2-rev`, `runtime_mode: read_only` — contrato §7.1 completo.
- [x] Requiere MAP: sin grafo hace halt en vez de fingir un análisis leyendo archivos.
- [x] Todo riesgo con `archivo:línea` y grado; el grado nunca supera al del camino (INV-003).
- [x] Declara su cobertura y lo que no pudo ver (§2.6): "no encontré" nunca se rinde como "no hay".
- [x] Phase C siempre, con los descartados contados.
- [x] No modifica código, no commitea, no pushea (§3, §18.1).
- [x] Rinde la Tarjeta de Skill al architect (CORE §22).
