# stack_profile — Contrato canónico

```yaml
contract: stack_profile
nexus_core_version: 1.29.0
profile_schema_version: 2
status: active
referenced_by: CORE.md §20, NEXUS-INV-006
consumed_by: nexus-inventory, nexus-discover, nexus-map
```

> Contrato de los archivos del registry `~/.claude/nexus/stack_profiles/*.yaml`. Un
> Stack Profile declara cómo NEXUS **detecta** e **inventaría** un stack concreto
> (lenguaje + framework). Es el mecanismo que hace a NEXUS agnóstico de stack: las
> reglas de detección viven en perfiles, nunca hardcodeadas en una skill.

---

## 1. Principio — NEXUS-INV-006

NEXUS no asume el stack del proyecto piloto. Toda regla de detección — qué es un
endpoint, qué marca un módulo, qué archivo es generado, qué extensión es qué lenguaje —
vive en un Stack Profile declarativo. Una skill **lee** perfiles; nunca contiene
patrones de un lenguaje específico.

> **Soportar un stack nuevo = agregar un archivo de perfil, nunca modificar una skill.**

El perfil **traduce hacia el Modelo Operacional Universal** (CORE §1.1): mapea la
sintaxis de un stack hacia los conceptos universales — punto de entrada, handler,
validación, salida — y **nunca introduce un concepto nuevo** (CORE §1.2). Esa es la
regla anti-acreción: el vocabulario conceptual no crece, solo crecen sus traducciones.

`profile_schema_version` es independiente de `nexus_core_version`: el schema del perfil
puede evolucionar sin un bump de CORE.

---

## 2. Schema del perfil

```yaml
schema_version: 1
profile_schema_version: 2
artifact_type: stack_profile
nexus_core_version: 1.28.0
profile_id: <kebab-case — ej. python-fastapi>   # único en el registry
language: <python | javascript | typescript | ...>
framework: <fastapi | flask | express | null>   # null si el perfil es solo-lenguaje
status: active | deprecated | archived           # lifecycle (Regla 7)
composition: base | primary | additive           # §4 regla 3. Omitido = primary (perfiles previos a 2026-08-28)
last_updated: <ISO-8601>

# — DETECTION: cómo INVENTORY/DISCOVER identifican este stack (determinista) —
detection:
  manifest_files: [<archivo>…]          # presencia → candidato a este perfil
  manifest_dependency_names: [<paquete>…]  # nombre de la dependencia en el manifest
  signature_patterns: [<regex>…]        # imports/strings que confirman el framework
  priority: <int>                       # desempate si varios perfiles del mismo lenguaje matchean

# — INVENTORY_RULES: reglas mecánicas de la Capa 1 para este stack —
inventory_rules:
  language_extensions: {<.ext>: <language>…}   # extensión → lenguaje
  module_markers:                       # un directorio es `module` si matchea uno
    - marker_kind: file | declaration   # file: nombre de archivo (ej. __init__.py, package.json)
                                        # declaration: patrón dentro de los archivos del dir
                                        #   (ej. Go — '^package\s+\w+'; cada dir es un paquete)
      pattern: <nombre de archivo | regex>
  generated_patterns: [<glob>…]         # archivos marcados `generated: true`
  endpoint_rules:                       # detección de units kind: endpoint
    - rule_id: <RULE-EP-…>
      kind: endpoint
      classification_confidence: high | medium | low
      pattern: <regex>
  handler_hint_patterns: [<regex>…]     # heurística — candidatos a kind: handler (opcional)

# — DISCOVER_HINTS: señales para la fase cognitiva (opcional) —
discover_hints:
  dependency_manifests: [<archivo>…]    # archivos que DISCOVER parsea para dependencias
  dynamic_dispatch_signals: [<regex>…]  # patrones que sugieren dispatch dinámico

# — MAP_HINTS: patrones de enumeración de command kinds para MAP Fase 1 (opcional) —
# MAP lee estas secciones para enumerar comandos no-HTTP sin hardcodear sintaxis de stack.
# Ausencia de map_hints → MAP degrada a cognición bajo HVP (igual que unknown_stack).
map_hints:
  cli_patterns:                         # command_kind: cli — puntos de entrada CLI
    - rule_id: <MAP-CLI-…>              # identificador único dentro del perfil
      pattern: <regex>                  # patrón de detección en source
      confidence: high | medium | low   # confianza de clasificación
      notes: <texto libre — opcional>
  worker_patterns:                      # command_kind: worker — background workers
    - rule_id: <MAP-WRK-…>
      pattern: <regex>
      confidence: high | medium | low
      notes: <texto libre — opcional>
  scheduled_patterns:                   # command_kind: scheduled — tareas programadas / cron
    - rule_id: <MAP-SCH-…>
      pattern: <regex>
      confidence: high | medium | low
      notes: <texto libre — opcional>

notes: <texto libre — alcance y limitaciones conocidas del perfil>
```

`endpoint_rules` reemplaza las reglas `RULE-EP-*` que en v1.0.0 estaban hardcodeadas en
`nexus-inventory`. `module_markers` reemplaza el `__init__.py` hardcodeado.

---

## 3. El registry

```
~/.claude/nexus/stack_profiles/
  python-fastapi.yaml
  python-flask.yaml
  node-express.yaml
  <stack-nuevo>.yaml       # extensible
```

El registry es **framework knowledge** — global, viaja entre proyectos, vive fuera de
cualquier `<repo>/.nexus/`. Agregar o modificar un perfil cae bajo `framework_authority`
(CORE §3): es decisión explícita del architect. `nexus-health` valida que cada perfil
parsee y cumpla este contrato.

---

## 4. Selección de perfil

INVENTORY, en pre-fase, selecciona de forma **determinista** — matching mecánico, sin
razonamiento cognitivo, compatible con el mandato de la Capa 1:

1. Enumerar los `detection.manifest_files` presentes en el repo root **y en sus sub-roots**:
   la raíz es profundidad 0 y se barren directorios de profundidad 1 y 2, saltando las
   exclusiones built-in de INVENTORY 1.1 (fuente única; este contrato no las repite).
   Cada match registra en qué sub-root ocurrió (`matched_in`: lista, el más cercano a la
   raíz primero; a igual profundidad, orden alfabético). Motivo: un monorepo con la app en `api/` y la raíz vacía quedaba
   `unknown_stack` aunque el perfil existiera (medido el 2026-08-28 sobre un data
   warehouse: la API FastAPI fue vista e ignorada).
2. Confirmación. Cuentan las secciones de dependencias de runtime, dev y opcionales del
   manifest (en `pyproject.toml`: `[project].dependencies`, `optional-dependencies`,
   `dependency-groups`, `tool.poetry.*`; NO `[build-system].requires`); el nombre se
   compara exacto, sin prefijos. Todo grep de firmas respeta las mismas exclusiones que el
   barrido del árbol (INVENTORY 1.1 y 1.1b).
   - `composition: base` o `primary`: confirma por manifest. Un perfil cuyo manifest
     matchea confirma con `manifest_dependency_names` y/o `signature_patterns` acotado al
     sub-root de ese manifest. Ambas listas vacías (caso del base): la presencia del
     manifest basta.
   - `composition: additive`: describe un USO dentro del código del lenguaje, no un
     sub-proyecto desplegable, así que confirma por `manifest_dependency_names` en
     cualquier manifest enumerado **o** por `signature_patterns` sobre todos los archivos
     de las `language_extensions` del lenguaje, en todo el repo; `matched_in` = por cada
     archivo con firma, su ancestro más profundo de profundidad <= 2 (sin duplicados);
     si confirmó solo por dependencia, el sub-root de ese manifest. Motivo: Airflow con el
     core provisto por la imagen Docker y solo providers en `requirements.txt`, y los
     DAGs en un directorio sin manifest, no confirmaba por manifest (medido el
     2026-08-28); la evidencia de que se usa un orquestador son sus DAGs.
3. **Composición por lenguaje.** Por cada lenguaje con perfiles confirmados se aplica UN
   perfil **primario** más TODOS los **aditivos** confirmados:
   - `composition: primary` (o campo omitido): candidatos a primario; si hay varios
     confirmados, gana el `detection.priority` más alto.
   - `composition: base`: primario de respaldo. Se aplica solo si ningún `primary` del
     mismo lenguaje confirmó. Trae extensiones, `module_markers` y hints genéricos; no
     trae `endpoint_rules`.
   - `composition: additive`: nunca compite por primario. Agrega sus `endpoint_rules`,
     `discover_hints` y `map_hints` a las del primario. En conflicto de
     `language_extensions` o `module_markers`, gana el primario.
   Sin esta regla, framework + orquestador + worker del mismo lenguaje no podían coexistir
   (un solo perfil por lenguaje) y "cobertura del espacio" era imposible por composición.
4. El/los perfil(es) seleccionado(s) se registran en `project.yaml#stack_profiles[]`,
   primario primero y aditivos después, cada uno con su `matched_in`.

DISCOVER, después, **refina**: confirma el framework exacto, detecta dispatch dinámico,
y puede escalar si la evidencia contradice la selección mecánica de INVENTORY.

---

## 5. Polyglot

Manifests de más de un lenguaje → más de un perfil. NEXUS **no aborta**: carga todos
los perfiles que matchean y los aplica por sus `language_extensions`. El
`coverage_view.scope` (CORE §15) refleja el alcance: `full`, `<profile_id>_subset` o
`polyglot`. Ningún componente queda sin declarar — lo no modelado va con `modeled: false`.

---

## 6. Stack sin perfil — degradación cognitiva

Si ningún perfil matchea, NEXUS **no se rinde**: degrada a comprensión cognitiva
(CORE §1.2 modo 2, §20.5). INVENTORY produce el inventario a nivel `file` (enumeración
mecánica — nunca falla en seco); DISCOVER intenta identificar los conceptos del UOM por
evidencia estructural, bajo el HVP — lo así detectado queda `INFERIDA` / `HIPOTESIS`,
nunca `EXPLICITA`. Solo si la cognición no resuelve un punto crítico, DISCOVER halt
`unsupported_stack` y escala al architect (perfil nuevo o input).

La detección cognitiva **no es exclusiva de los stacks sin perfil.** Ciertos idioms —
la concurrencia (goroutines, threads, `async`), el cableado dinámico de dependencias —
no se capturan con regex ni siquiera en un stack conocido. Por eso un perfil declara
`discover_hints.dynamic_dispatch_signals` como pistas, pero la resolución final de esos
idioms es cognitiva. El perfil es el camino rápido y barato; la cognición es la red
universal — ambos son de primera clase.

---

## 7. Perfiles incluidos (profile_schema_version: 2; composición desde 2026-08-28)

| profile_id | language | framework | composition | manifest principal |
|---|---|---|---|---|
| `python` | python | null | base | `requirements.txt` / `pyproject.toml` / `setup.py` / `Pipfile` (2026-08-28) |
| `python-fastapi` | python | fastapi | primary | `requirements.txt` / `pyproject.toml` / `Pipfile` |
| `python-flask` | python | flask | primary | `requirements.txt` / `pyproject.toml` / `Pipfile` |
| `python-airflow` | python | airflow | additive | `requirements.txt` / `pyproject.toml` con `apache-airflow` (2026-08-28) |
| `node-express` | javascript | express | primary | `package.json` |

---

## 8. Garantías

- **Cero hardcoding de stack en skills:** `nexus-health` falla si un SKILL.md contiene
  patrones de detección de un lenguaje (NEXUS-INV-006). Cubre INVENTORY, DISCOVER y MAP.
- **Extensible sin tocar código:** un stack nuevo es un archivo de perfil. Soporte CLI/
  workers/scheduled para un stack nuevo = agregar `map_hints` al perfil, nunca modificar
  `nexus-map`.
- **Detección determinista:** la selección por manifest es mecánica y reproducible —
  INVENTORY no razona sobre el stack.
- **Falla honesta:** sin perfil que matchee, NEXUS declara `unsupported_stack`, nunca
  produce un inventario confiado-pero-falso.
- **Polyglot sin aborto:** múltiples perfiles coexisten; el scope se declara explícito.
- **Degradación cognitiva de MAP:** si un perfil activo no declara `map_hints`, o si
  ningún perfil matchea, MAP degrada a cognición bajo HVP — enumera CLI/workers/scheduled
  por evidencia estructural; resultados quedan `INFERIDA`/`HIPOTESIS`.
