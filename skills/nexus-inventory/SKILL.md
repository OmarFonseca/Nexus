---
name: nexus-inventory
description: NEXUS Capa 1 — inventario mecánico exhaustivo. Responde "¿qué existe en este proyecto y dónde?" escaneando el repo con reglas de detección deterministas, sin razonar comportamiento. Detecta los 7 kinds estructurales (file, module, endpoint, handler, validator, plugin, feature_flag), calcula content_hash por archivo, e inicializa el coverage_ledger. Absorbe el bootstrap — crea .nexus/ si no existe. Trigger con "/nexus-inventory", "inventaria el proyecto", "qué hay en este repo". NO razona arquitectura (DISCOVER), NO construye topología (MAP). Agnóstico de stack: las reglas de detección vienen de perfiles de stack (CORE §20, NEXUS-INV-006), no hardcodeadas.
---

# NEXUS-INVENTORY v1.29.0 (Capa 1 — mecánica)

> **Comply with NEXUS-CORE v1.29.0** en `~/.claude/nexus/CORE.md`. Si no es leíble → halt:
> *"NEXUS-CORE v1 no encontrado. Esta skill no puede operar sin la spec compartida."*

INVENTORY responde **una sola pregunta**: *"¿qué existe en este proyecto, y dónde?"*

Mandato **mecánico estricto**: ejecuta reglas de detección deterministas (find + grep
con patrones literales). NO lee archivos para comprenderlos, NO razona arquitectura, NO
infiere reglas de negocio. Mejor `unclassified` honesto que clasificación inventada.
Es el árbitro del determinismo: **las REGLAS de detección son deterministas** — mismo repo y
mismo perfil de stack producen las mismas decisiones de clasificación, porque los criterios
son mecánicos y están escritos, no inferidos caso por caso. Lo que NO se promete es que dos
corridas den artefactos byte-idénticos: el ejecutor es cognitivo, y prometer determinismo del
ejecutor sería vocabulario mecánico sobre un proceso que no lo es (§2.6). Si dos corridas
difieren en una clasificación, eso es un defecto de la regla —está mal escrita o no cubre el
caso— y se corrige en la regla, no re-corriendo hasta que coincida.

## nexus_contract

```yaml
nexus_core_version: 1.29.0
skill_name: nexus-inventory
layer: 1
runtime_mode: mechanical
role: executor
requires: []                                  # absorbe bootstrap — no depende de nada
produces:
  - .nexus/_state.yaml                         # creado por pre-fase si no existe
  - .nexus/inventory.yaml
  - coverage_ledger (INIT)
  - .gitignore / .dockerignore                 # modificación aditiva (NEXUS-INV-004)
  - ~/.claude/nexus/registry_of_projects.yaml  # entry actualizada
inputs:
  repo_path:            {required: false, default: "git rev-parse --show-toplevel"}
  exclusions:           {required: false, default: "<lista built-in>"}
  respect_gitignore:    {required: false, default: true}     # sumar los patrones del .gitignore del repo a las exclusiones (1.1b)
  stack_profile_override:{required: false}                  # fuerza un profile_id (stack desconocido)
  manifest_scan_depth:  {required: false, default: 2}        # profundidad de sub-roots para detectar manifiestos (contrato §4 paso 1)
  desde_ancla:          {required: false, default: false}    # P1.1 — re-inventariar SOLO lo que cambió desde el ancla
exit_gates:
  - delta_consistente: true                    # solo con `desde_ancla`: el inventario == el árbol real
  - nexus_dir_exists: true
  - ignore_files_compliant: true               # NEXUS-INV-004
  - project_registered: true
  - stack_profile_selection_done: true         # CORE §20.3 — perfil(es) seleccionados o modo unknown_stack
  - inventory_coverage: 1.00                   # 100% de archivos no-excluidos procesados
  - content_hashes_computed: true
  - ledger_initialized: true
  - atomic_write_succeeded: true
objective_check:
  - rule: artifact_validates_mechanically
    check: "`python ~/.claude/nexus/tools/validar_artefacto.py <ruta>.tmp --tipo inventory --exigir-perfiles` devuelve 0 antes del rename (el flag exige `matched_in` por perfil aplicado, contrato §4 paso 4); el comando y su primera linea de salida se transcriben en la Tarjeta. Es una regla y no prosa porque, como prosa, spring_rw la omitio 5/5 y react_rw la cumplio 5/5 en la misma version (EVAL_verificacion-correcciones.md VER-spring_rw-002)"
    severity_if_fail: critical
  - rule: file_count_consistency
    check: "count(tree_post_exclusions) == count(inventory.yaml#files)"
    severity_if_fail: critical
  - rule: content_hash_validity
    check: "every file entry has content_hash matching sha256 regex (64 hex)"
    severity_if_fail: critical
  - rule: no_duplicate_paths
    check: "unique(inventory.yaml#files[].path)"
    severity_if_fail: critical
  - rule: kind_values_in_enum
    check: "every kind → {file,module,endpoint,handler,validator,plugin,feature_flag,unclassified}"
    severity_if_fail: critical
  - rule: detection_rule_references_valid
    check: "every detection_rule referenced exists in an applied stack profile or in the generic rule set"
    severity_if_fail: important
  - rule: stack_profile_resolution_recorded
    check: "inventory.yaml#stack_profiles_applied present (lista de profile_ids o [] en modo unknown_stack)"
    severity_if_fail: important
  - rule: state_rules_applied_if_declared
    check: "si algun perfil de stack_profiles_applied declara `inventory_rules.state_rules`, el conteo de `defines_data_units` del inventario DEBE coincidir con el de `python ~/.claude/nexus/tools/reglas.py <profile_id> <repo_root> --seccion state --json` (mismo motor, mismas reglas); 0 solo se acepta si la herramienta tambien da 0, y entonces se transcribe en la Tarjeta. Es el gate simetrico al `data_units_from_rules_only` de MAP y cierra el eslabon que faltaba de la cadena perfil -> inventory -> map (B39): MAP 4b.1 TOMA las unidades de aqui, asi que un inventario sin `defines_data_units` deja al mapa sin datos y en silencio. Medido el 2026-09-07 sobre mlflow examples con `python-ml` activo: 0 escritas contra 10 detectables, y ni la bitacora ni ningun check lo dijeron"
    severity_if_fail: critical
  - rule: artifact_core_version_current
    check: "inventory.yaml#nexus_core_version == el nexus_core_version de este SKILL.md (el artefacto no quedó en un schema viejo)"
    severity_if_fail: important
failure_gates:
  - core_unreadable
  - not_a_git_repo
  - concurrent_invocation_detected             # CORE §13
  - pre_v1_nexus_dir                           # .nexus/ de schema anterior
  - migration_required                         # .nexus/ de version menor
  - empty_repo
  - exclusion_list_invalid
  - inventory_partial                          # CUALQUIER archivo no procesado → halt
  - file_unreadable                            # archivo del árbol que no se puede leer/hashear
  - atomic_write_failed
  - registry_of_projects_corrupted
exhaustiveness_threshold: 1.00                 # objetivo declarado, no garantia medida: exige
                                               # que TODO archivo elegible quede clasificado o
                                               # excluido con razon — es cobertura del BARRIDO,
                                               # no prueba de que la clasificacion sea correcta
                                               # (§2.4 + §2.6: un gate binario sobre proceso
                                               # cognitivo mide completitud, no acierto)
retry_policy:
  enabled: true
  max_retries: 1
  retry_eligible: [file_unreadable, atomic_write_failed]    # transitorias
  retry_blocked:  [inventory_partial, not_a_git_repo, concurrent_invocation_detected]
scope_limits:
  no_code_modification: true
  no_reasoning_about_behavior: true
  no_inference_of_business_rules: true
  ignore_file_writes: {permitted: true, constraints: [additive_only, nexus_managed_entries_only, reported]}  # nexus_managed = dirs generados por NEXUS + scratch workspace excluido del scan (solo_temporal)
  deletion: propose_only
  git_actions: {commit: gated, push: forbidden}
gate_class:
  file_unreadable: detencion      # cobertura parcial no es cobertura
  exhaustiveness_below_threshold: detencion
```

## Procedimiento

### Pre-fase — Sanity + Lock + Bootstrap + Inocuidad

**P.0 — Header de ejecucion (CORE §13-HE). Primera instruccion — antes de cualquier
tool call.** Obtener `repo_root` con `git rev-parse --show-toplevel` (si falla:
`[sin git]`; si `_state.yaml#repo.vcs` no existe, preguntar una vez si el repo va a estar en
git —CORE §13-HE, la única pregunta que no se difiere— y guardar `repo.vcs`). El ancla de todo lo
que se escribe sale de `nexus/tools/ancla.py`, no de `git rev-parse HEAD`. Renderizar inmediatamente:

```
====================================================
  NEXUS-INVENTORY  v1.29.0  |  Capa 1 - mecanica
  proyecto : <basename(repo_root)>  |  run: iniciando
====================================================
```

**P.1 — CORE check.** Leer `~/.claude/nexus/CORE.md`. Verificar `nexus_core_version`
1.21.0 (o MAJOR match — 1.x.x). Si no leíble → halt `core_unreadable`.

**P.2 — Git root.** `git rev-parse --show-toplevel` → `repo_root`. Falla → halt `not_a_git_repo`.

**P.3 — Lock (CORE §13).** Leer `.nexus/.lock` si existe. Ausente → adquirir. Presente
ajeno y fresco (`acquired_at` < 2h) → halt `concurrent_invocation_detected`. Presente
stale (`acquired_at` >= 2h) → log stale + adquirir (CORE §13.2 — staleness temporal).

**P.4 — `.nexus/` scaffold (bootstrap absorbido).**
- Ausente → crear `.nexus/` + `_state.yaml` scaffold + `.gitkeep`.
- Presente: leer `_state.yaml`. Si `nexus_core_version` ausente/menor a 1.5.0 → halt
  `pre_v1_nexus_dir` o `migration_required`. Si `pipeline.inventory.status == done` y
  `last_run_hash == git HEAD` **y `profiles_signature` == la firma actual del registry de
  perfiles** → state-aware: saltar a fase Report. La firma es el sha256 de los `profile_id` +
  `last_updated` de `stack_profiles/_index.yaml` y sus perfiles activos, y se guarda en
  `_state.yaml`. Sin ella, instalar un perfil nuevo no tiene NINGÚN efecto sobre un proyecto ya
  inventariado hasta que su repo cambie: el trabajo se hace y no se nota (defecto D9, 2026-08-29).
- Transición de modo (eje B — CORE §6.4/§21.1, ADR-021): si `_state.yaml#project_mode == bootstrap`
  y este inventario detecta código real del proyecto → setear `project_mode: maintenance` y agendar
  `RECONCILE-bootstrap-intent-001`: la reconciliación de los intent-BRs (`origin: bootstrap_intent`)
  contra el código. El **ejecutor es REGISTRY** (Intent Reconciliation Pass §2.5, CORE §10.9),
  alimentado por las candidatas de EXTRACT — **NO SENTINEL** (su impact_set keyea por `evidence.file`,
  que un intent-BR no tiene). El seed deja de ser solo-intención.

  **Límite declarado (§2.6).** "Código real del proyecto" —frente a scaffolding o plantilla—
  es la ÚNICA inferencia semántica de esta skill, que por lo demás es mecánica. No hay umbral
  objetivo que la resuelva. Por eso: declarar en el reporte qué se leyó y con qué criterio, y
  **ante duda NO transicionar** — quedarse en `bootstrap` es reversible; pasar a `maintenance`
  dispara la reconciliación de intent-BRs y no lo es.

**P.5 — Inocuidad (NEXUS-INV-004, reformulado en v1.28.0).**

**El conocimiento SE VERSIONA; solo el estado de sesión se ignora.** Hasta v1.27.0 esta fase
ignoraba `.nexus/` entero, y eso dejaba el conocimiento en la máquina de quien corría el
pipeline: `git clean -fd` lo borraba y quien clonaba el repo arrancaba de cero — lo contrario
del propósito del framework. Un equipo no puede compartir lo que está en `.gitignore`.

v1.28.0 simplifica el criterio: la lista de lo ignorado es corta y cerrada — 7 items de
estado de sesión, punto. Nada de juicio caso por caso sobre respaldos o shadow-mode: si no
está en la lista, se versiona. v1.27.0 excepcionaba también `*.bak*`/`*.pre_*` y el
`.nexus_preview/` no-greenfield por "ruido vs. señal"; el architect decidió que esa
distinción no la hace una skill.

- `.gitignore`: **solo si `_state.yaml#repo.vcs == git`** (o el repo tiene `.git`); con
  `vcs: ninguno` no se crea ni se toca — un repo de investigación sin git no tiene qué ignorar
  (CORE §13-HE, 2026-09-06). Con git: leer/crear. Escribir **un solo bloque firmado** (B42), aditivo. La firma es
  ASCII a propósito: un `.gitignore` ajeno puede estar en cualquier encoding y el em-dash
  vuelve frágil la detección.

  ```gitignore
  # NEXUS:BEGIN id=gitignore v=<nexus_core_version> gestiona=nexus-inventory
  # estado de sesion (efimero, de una persona: NO se versiona) -- UN patron, no ocho:
  # la frontera es un directorio y se ve en el arbol (CORE 5.1, NEXUS-INV-004)
  .nexus/sesion/
  # compatibilidad con repos anteriores a 1.29.1, que tenian los 8 globs sueltos.
  # Se conservan para que un repo a medio migrar no publique su estado de sesion;
  # se retiran cuando `ordenar_nexus.py` confirma que la raiz quedo limpia.
  .nexus/.lock
  .nexus/_task_contract.json
  .nexus/_anchor_counter.json
  .nexus/_handoff.md
  .nexus/_plan-*.md
  .nexus/_parte-*.yaml
  .nexus/invocations.log
  .nexus/_verificacion.json
  # el resto de .nexus/ (flows, registry, mapa, validation, .nexus_preview, respaldos...)
  # SE VERSIONA a proposito: es el conocimiento del proyecto y viaja con el repo (NEXUS-INV-004)
  #
  # scratch workspace: aqui van los scripts de analisis, pruebas y experimentos.
  # Fuera del modelo (el scan lo excluye, §1.1) Y fuera de los commits.
  solo_temporal/
  # NEXUS:END id=gitignore
  ```

  **Migración del formato sin firma (obligatoria antes de escribir).** Hasta v1.29.0 esto se
  escribía como dos bloques con comentario de apertura y **sin cierre**. Un repo que ya los
  tiene no se reconoce por la firma, y escribir sin migrar deja el bloque **duplicado** — el
  modo de falla que se detectó al diseñar la firma. Antes de agregar nada: buscar las líneas
  de apertura del formato viejo, tolerando las dos grafías con que se escribieron
  (`# NEXUS — estado de sesion` y `# NEXUS - estado de sesion`; igual para `scratch
  workspace`). Si aparece alguna, **reemplazar** el tramo viejo por el bloque firmado en vez
  de anexar. Si ya hay un bloque con `NEXUS:BEGIN id=gitignore`, reemplazarlo entero
  (idempotente: correr dos veces deja el mismo archivo). Registrar la migración en
  `decisions[]` — el architect tiene que poder ver que su `.gitignore` cambió de forma.

  Faltantes → agregar. Atomic write. Registrar en `decisions[]`. Solo entradas gestionadas
  por NEXUS; nunca se quitan entradas ajenas. **Si el `.gitignore` trae un `.nexus/` a secas
  de una instalación previa: NO borrarlo en silencio** — es una entrada existente del repo.
  Reportarlo como decisión pendiente del architect ("`.nexus/` ignorado en bloque: el
  conocimiento no se está versionando; ¿migrar al esquema de v1.28.0?") y explicar la
  consecuencia. Migrar el ignore es su decisión, no de esta skill. Mismo trato si el repo
  ignora `CLAUDE.md` de forma independiente a NEXUS: reportar, no tocar.

- `.dockerignore`: si existe → excluir `.nexus/` **COMPLETO** (y `.nexus_preview/`,
  `solo_temporal/`), dentro de su propio bloque firmado `# NEXUS:BEGIN id=dockerignore
  v=<nexus_core_version> gestiona=nexus-inventory` / `# NEXUS:END id=dockerignore`, con la misma regla de migración
  del formato sin firma. La asimetría con git es deliberada: el conocimiento viaja con el
  repo, nunca dentro de la imagen. Si hay `Dockerfile`/`docker-compose` pero no
  `.dockerignore` → warning, no halt.

- **Aviso al architect la primera vez (una sola vez, en el reporte):** los artefactos de
  conocimiento citan código con `file:line` y llevan excerpts. Van a git — en un repo privado
  es lo esperado; si el repo es público, decirlo antes del primer commit. El scrubbing de
  secretos (NEXUS-INV-005) sigue aplicando y es ahora más importante, no menos.

**P.6 — Registrar proyecto (write GLOBAL — lock global propio).** `project_id` =
`sanitize(basename(repo_root))` regex `^[a-z0-9_]{3,50}$` o `pending_discover`.

`~/.claude/nexus/registry_of_projects.yaml` es un archivo **compartido entre todos los
proyectos** — el `.nexus/.lock` del proyecto (P.3) NO lo protege, así que dos sesiones en
proyectos distintos pueden pisarse (G1.3). Write seguro:
1. Adquirir lock global breve `~/.claude/nexus/.registry.lock` (mismo protocolo que CORE §13:
   ausente → adquirir; ajeno fresco (<2h) → reintentar hasta 3× con backoff corto; stale
   (>=2h) → adquirir).
2. **Re-leer** `registry_of_projects.yaml` fresco bajo el lock (otra sesión pudo escribirlo
   desde P.1).
3. **Upsert con la herramienta, no serializando el archivo** (T-29, medido dos veces: 409 líneas
   nuevas, 380 borradas y 11 comentarios → 0 para dar de alta UN proyecto):
   ```
   python ~/.claude/nexus/tools/registry.py alta --project-id <id> --repo-root <repo_root> \
       --campo last_inventory_hash=<ancla> --campo ancla_tipo=<git|arbol> --campo vcs=<git|ninguno> \
       --campo last_nexus_action=inventory --campo project_mode=<modo>
   ```
   Edita solo el bloque de este proyecto (o lo anexa al final), conserva cada comentario del
   archivo, valida antes de reemplazar y se niega si los comentarios cambiarían. **Nunca**
   `yaml.dump` del registry entero.
4. Liberar el lock (la herramienta ya hizo el tmp + rename).
5. Si tras 3 reintentos el lock sigue tomado y fresco → **NO halt**: el registro es un
   índice de conveniencia, no el critical path. Emitir warning `registry_global_lock_contended`
   y continuar sin registrar — la próxima corrida reconcilia la entry.

### Fase 1 — Árbol con exclusiones

**1.1 — Exclusiones.** Default built-in: `node_modules, .git, dist, build, __pycache__,
.venv, venv, .pytest_cache, .mypy_cache, .tox, htmlcov, *.egg-info, .nexus,
.nexus_preview, .aegis*, .claude, .atl, .deepeval, solo_temporal` + secrets
(NEXUS-INV-005): `.env, .env.*, *.pem, *.key, *.crt, *.p12, *.pfx, secrets.yaml,
credentials.json`. `inputs.exclusions` hace merge — las 3 entradas NEXUS no son
overrideables.

`.claude` se excluye por default: es el directorio de Claude Code (config, skills,
worktrees) — tooling, no código del sistema modelado. Igual `.atl`, `.deepeval` y
otros caches de herramientas. `solo_temporal/` es el workspace de análisis,
experimentos y specs de trabajo del architect — insumo/planeación, no código del
sistema modelado — por eso se excluye completo (la carpeta y todo su contenido).
Adicionalmente, todo directorio que contenga un archivo `.git` (marcador de git
worktree anidado) se excluye — es un checkout de rama, no código del proyecto.

**1.1b — `.gitignore` como exclusiones (default on).** Si `inputs.respect_gitignore`
(default `true`), sumar a las exclusiones los patrones del `.gitignore` del `repo_root`:
una línea no vacía y no comentario (`#`) es un patrón de exclusión; un patrón con prefijo
`!` es re-inclusión (NO se excluye). Es best-effort, NO una implementación completa del
wildmatch de git: cubre el caso común (carpetas y globs de nivel de repo — `target/`,
`.next/`, `coverage/`, `bin/`, `obj/`, ...); no resuelve `.gitignore` anidados por
subdirectorio ni todos los casos de anclaje `/` / `**`. **Invariante de confidencialidad:**
las entradas propias de NEXUS (`.nexus`, `.nexus_preview`) y los secretos (NEXUS-INV-005)
se excluyen SIEMPRE — un `!` en el `.gitignore` NO puede re-incluirlos al escaneo.

**1.2 — Enumerar árbol.** `find <repo_root> -type f` filtrando exclusiones. Set 0 →
halt `empty_repo`. >50,000 archivos → warning, no halt.

**1.3 — Symlinks.** No seguir. Registrar `symlink: true, symlink_target: <resolved>`.
Target fuera del repo → registrar sin incluir contenido (Project Isolation).

### Fase 2 — Detección: perfil de stack + reglas

**2.1 — Selección de perfil de stack (CORE §20.3).**

Paso 1 — **Leer el índice de perfiles con la herramienta Read** (mismo mecanismo que
CORE.md — funciona porque es una lectura de archivo por ruta absoluta, no un glob).
El path del índice se deriva del path de CORE.md ya leído en P.1: reemplazar `CORE.md`
por `stack_profiles/_index.yaml`. Ejemplo: si CORE.md se leyó desde
`C:\Users\X\.claude\nexus\CORE.md` → el índice está en
`C:\Users\X\.claude\nexus\stack_profiles\_index.yaml`.
Error de lectura o archivo ausente → modo `unknown_stack` inmediato (no halt — NEXUS
degrada, no se rinde).

Paso 2 — Por cada entrada `profiles[]` del índice con `status: active`, leer el archivo
de perfil con **Read** (mismo directorio que `_index.yaml`, campo `file`).

Paso 3 — Confirmar match. Enumerar los `detection.manifest_files` en `repo_root`
(profundidad 0) **y en sub-roots** de profundidad 1 a `manifest_scan_depth` (default 2),
saltando las exclusiones de 1.1 y 1.1b (las mismas del barrido; también para todo grep de
firmas). Cuentan las secciones de dependencias de runtime, dev y opcionales (no
`build-system`); el nombre se compara exacto. Luego, por `composition` (contrato §4 paso 2):
- `base`/`primary`: confirma con `manifest_dependency_names` **y**, si el perfil declara
  `signature_patterns`, con al menos una firma en el sub-root del manifest (la dependencia
  instalada no basta: `python-fastapi` se aplicó por error a un repo que no lo importaba, fase
  G); ambas listas vacías confirman **por presencia** (al menos
  `min_files` archivos de sus `language_extensions`) **o por señal de ruta** (al menos
  `path_signals_min_files` de esos archivos bajo alguna ruta de `detection.path_signals`;
  `matched_in` = el directorio de la señal). Contrato §4 regla 3. Un solo
  `db/migration/V1__create_tables.sql` confirma `sql`: es una base de datos entera.
- `additive`: confirma por dependencia en cualquier manifest enumerado **o** por
  `signature_patterns` sobre todos los archivos de sus `language_extensions` **y de sus
  `data_rules.scan_extensions`** (contrato §4 paso 2; un `.ipynb` se lee con `celdas.py`, y
  `reglas.py <profile_id> <repo> --seccion signature` los busca en los dos conjuntos) en todo el
  repo (un aditivo es un uso dentro del código, no un sub-proyecto).
Registrar por perfil `matched_in: [<sub-roots>]` (el más cercano a la raíz primero, alfabético
a igual profundidad; para un aditivo por firma, el ancestro más profundo de profundidad <= 2
de cada archivo con firma; por dependencia, el sub-root del manifest). Un manifest en sub-root
NUNCA se ignora: hacerlo dejaba en `unknown_stack` a un monorepo con la app en `api/`
(medido el 2026-08-28). `inputs.stack_profile_override` fuerza un `profile_id` sin pasar
por detección.

Paso 3b (composición por lenguaje, contrato §4 regla 3): por cada lenguaje, UN primario
(`composition: primary` u omitido, gana `priority`; `composition: base` solo si ningún
primary confirmó) más TODOS los aditivos confirmados (`composition: additive`). El
resultado se ordena primario primero.

Resultado: `stack_profiles_applied[]` con la forma que fija el contrato §4 paso 4 —en
`inventory.yaml` un objeto por perfil (`profile_id`, `matched_in`, `basis`), en `_state.yaml` solo
los `profile_id`—. La forma no se repite acá a propósito: dos copias es como se perdió
`matched_in` la primera vez (VER-spring_petclinic-003).
**Ningún perfil matchea → modo `unknown_stack`** (`stack_profiles_applied: []`):
INVENTORY continúa a nivel `file`/`module` genérico; la comprensión la asume DISCOVER
por degradación cognitiva (CORE §20.5). La selección es matching mecánico — no viola
el mandato determinista de la Capa 1.

### 2.1b — `desde_ancla`: re-inventariar solo lo que cambió (P1.1)

Con `desde_ancla`, **la Fase 2 no recorre el repositorio entero**: recorre la lista que devuelve
`python ~/.claude/nexus/tools/inventario_delta.py <repo_root> --plan --json`. Esa lista son los
archivos nuevos y los modificados; el resto de las entradas de `files[]` se conservan **tal
cual**, con su `kind`, su `detection_rule` y su `content_hash`.

El motivo es de costo y está medido: en un almacén con 77 commits ajenos hay 513 archivos
tocados de 2.008, y rehacer los 2.008 cuesta de 25 a 30 minutos y unos 17 USD. INVENTORY es
determinista (capa 1), así que conservar una entrada que nadie tocó no es un atajo: es la misma
respuesta, sin volver a calcularla.

**Cuándo NO vale el delta, y la skill lo comprueba antes de usarlo:**
- el inventario no tiene `content_hash` en sus entradas → no hay con qué comparar;
- **los perfiles de stack cambiaron** desde la corrida anterior → una regla nueva puede
  reclasificar un archivo que nadie tocó (`inventario_delta.perfiles_cambiaron`);
- no hay `inventory.yaml` todavía.
En los tres casos la herramienta lo dice y la corrida sigue **completa**, sin preguntar.

**Cierre.** Las entradas producidas para los archivos que cambiaron se pasan a
`--fusionar <entradas.json>`, que mezcla, recalcula `totals` y escribe. Después, el gate
`delta_consistente` (`--verificar`): el conjunto de rutas del inventario tiene que ser **igual**
al del árbol. Si falta o sobra una, **halt** y se corre completo: un inventario a medias que se
cree completo es peor que no tenerlo, porque nadie lo revisa.

---

**2.2 — Aplicar las `inventory_rules` del/los perfil(es).** Por cada perfil seleccionado:

> **Con qué se aplican.** `python ~/.claude/nexus/tools/reglas.py <profile_id> <repo_root> --json`
> devuelve cada acierto de cada regla con `archivo:línea` (celda en notebooks), con `re` sobre el
> archivo entero. No usar `grep` para reglas de perfil: un patrón que cruza renglón (`Task(` con el
> kwarg en la línea siguiente) no existe para grep, y eso produjo un halt real (2026-09-06).

- `module_markers` — un directorio es `module` si matchea un marker (`marker_kind: file`
  por nombre de archivo; `marker_kind: declaration` por patrón dentro de los archivos
  del directorio — ej. Go, `^package\s+\w+`).
- `endpoint_rules` — patrones → `kind: endpoint` con su `classification_confidence`.
- `handler_hint_patterns` — un archivo que matchea cualquiera → `kind: handler`,
  `classification_confidence: medium`, `detection_rule: <profile_id>:handler_hint_patterns`. Es
  heurística, y por eso queda flagged para DISCOVER, pero **se aplica siempre**: hasta el
  2026-09-06 este paso no la nombraba y cada ejecutor decidía solo — petclinic salió con 6
  handlers y crewAI-examples con 0 teniendo 44 `@agent` y 53 `@task` (medido en la falsación
  de python-crewai). Cada match con grupo `(?P<name>)` o seguido de `def <nombre>` en las 3
  líneas siguientes es además una sub-unit `HND:<nombre>` (2.5).
- `generated_patterns` — globs → `generated: true`.
- **Barrido de seguridad, mecánico y sin modelo**: `python ~/.claude/nexus/tools/seguridad.py
  <repo_root> --json` aplica `nexus/security_rules/<lenguaje>.yaml` con el mismo motor que las
  reglas de perfil. Cada acierto va al archivo como `security_hits: [{rule_id, line, severity}]`
  y el total a `totals.security_hits_by_severity`. **No es un análisis de seguridad**: no sigue
  el flujo del dato ni sabe si una variable viene de afuera, así que todo lo que produce es una
  pista de grado INFERIDA que alguien confirma (la garantía completa está en el docstring de la
  herramienta, y la Fase 8 de `nexus-code-review` es quien sí razona). Cuesta cero tokens: es
  el mismo recorrido de archivos que ya se hace. Medido el 2026-09-07: 9 aciertos en 117
  archivos del almacén, 10 en 659 de un asistente y 4 en 190 de un repo de datos — entre ellos
  una consulta que arma un `DROP TABLE` interpolando el nombre de la tabla.
- **`language_distribution` no se estima**: `python ~/.claude/nexus/tools/lenguajes.py
  --inventario <ruta>` la calcula de `nexus/lenguajes.yaml`, que es la misma tabla que la app
  usa para la ficha del proyecto. Cuenta archivos de las familias `codigo`, `front` y `datos`;
  el YAML de despliegue, la documentación y las imágenes no dicen de qué está hecho el sistema.
  Lo que no está en la tabla va a `detection_effectiveness.unclassified.by_extension`, no a un
  cajón `other`. Redactada a ojo, la fracción salía con una forma distinta por proyecto y
  react_rw daba `{other: 1.0}` teniendo 38 archivos JavaScript (medido el 2026-09-07 sobre los
  23 inventarios de una máquina).
- `language_extensions` — extensión → `language`. **Un `.ipynb` nunca se lee como JSON**: su
  texto es `python ~/.claude/nexus/tools/celdas.py <ruta>` (celdas de código con marcador
  `# === celda N ===`), y sobre ese texto aplican las reglas de `notebooks` y las de los perfiles
  con `.ipynb` en `scan_extensions`; la cita es `archivo:celda N:línea` (2026-09-06).
- `state_rules` (v3, opcional) — unidades de estado. **Antes de aplicarlas, descartar el texto
  comentado** (`--` hasta fin de línea, `/* */`), igual que hace MAP en su Fase 4b. Sin esta pasada,
  un comentario como `-- 1) CREATE TABLE via SELECT INTO` produce las unidades `DATA:via`,
  `DATA:may` y `DATA:de` en el inventario del usuario (medido el 2026-08-29): tablas que no existen,
  en el primer artefacto que alguien abre. Por cada match, registrar en el archivo
  `defines_data_units: [{data_unit_id, state_kind, line, rule_id}]`. El nombre sale de `name_from`
  de la regla: `pattern_group` (default) toma el grupo `(?P<name>)`; `file_basename` toma el nombre
  del archivo sin extensión, para stacks donde la unidad se nombra por su archivo (dbt). Se registra
  **normalizado**
  (sin corchetes ni acentos graves, espacios colapsados, sin distinguir mayúsculas) y prefijo
  `DATA:`. **Este paso no es opcional y se verifica**: `reglas.py <profile_id> <repo_root>
  --seccion state --json` da el conteo que el inventario tiene que igualar
  (`state_rules_applied_if_declared` del `objective_check`). `state_kind: procedure|function` además asigna `kind: handler` al archivo (está en el
  enum §21.1); `table|view|materialized_view|scheduled_event|model` NO cambian el `kind` del
  archivo, que sigue siendo `file`: el enum no tiene valor para ellas y **eso se declara, no se
  fuerza** (ver `operational_map.contract.md` §5b). `scd2: true` solo si matchea `scd2_markers` y
  NO matchea `scd2_excludes`: una tabla de staging con columnas de versionado no versiona nada.
  Si el perfil declara `dialect_detection`, registrar también `dialect` por archivo (el dialecto
  con más marcas; empate → `unknown`).

En polyglot, cada perfil aplica a los archivos de sus extensiones. Dentro de un mismo
lenguaje, el primario aplica primero; los aditivos AGREGAN todas sus reglas
(`endpoint_rules`, `generated_patterns`, hints y, si las declaran, `state_rules`, `data_rules`
y `dialect_detection`), y en conflicto de `language_extensions` o `module_markers` gana el
primario (contrato §4 regla 3).

**2.3 — Reglas estructurales genéricas** (universales — convención, no sintaxis de un
lenguaje; INV-006-compatibles). Convención de directorio: archivo bajo `handlers/` →
`handler`; bajo `validators/` → `validator`; bajo `plugins/`/`extensions/`/`middleware/`
→ `plugin`; `classification_confidence: medium` (convención, no prueba). **Excepciones que la
convención no debe capturar**: archivos sin código del lenguaje del proyecto (`.jar`, `.zip`,
`.gitkeep`, binarios) y los `__init__.py` vacíos. Estar en un directorio no convierte un `.jar` en
un plugin, y esas unidades inflan `structural_units`, que es el denominador de la cobertura: 30 de
72 plugins de un repo real eran ruido (cal-itp, 2026-08-30). Feature flags:
env/constantes `FEATURE_*`/`FLAG_*` → `feature_flag`, `low`. Lo que estas reglas no
capten con confianza lo refina DISCOVER (cognitivo). Patrones de detección **específicos
de un stack** (ej. `class .* BaseModel`, `@register_plugin`) NO viven aquí — son
sintaxis de lenguaje: van en el perfil, o los resuelve DISCOVER.

**2.3b — Familias reconocidas sin perfil.** Leer `unprofiled_families` de
`stack_profiles/_index.yaml` (el catálogo vive ahí y no acá: NEXUS-INV-006 prohíbe patrones de
detección dentro de una SKILL.md). Por cada familia, buscar sus `signals` (extensiones, nombres de
archivo, rutas, contenido) en el árbol ya enumerado. Lo que aparezca se registra en
`inventory.yaml#unprofiled_families_found: [{family, label, matches, examples, consequence}]` y
**se reporta en la parte 3 de la Tarjeta** ("¿qué no sé?"), con la consecuencia en las palabras del
catálogo. No cambia ningún `kind` ni bloquea nada: esos archivos siguen inventariados como `file`.

**2.3c — La solicitud al framework, sola.** Si el resultado es `unknown_stack`
(`stack_profiles_applied: []`) o `unprofiled_families_found` no está vacío, anexar la solicitud
de perfil — una por repo y stack, la herramienta no repite:

```
python ~/.claude/nexus/tools/solicitud.py perfil-faltante --project-id <id> --repo <repo_root> \
    --stack "<lenguaje/framework dominante, ej. java-spring o pyspark>" \
    [--familia <family> ...] --n-archivos <archivos de ese stack> [--ejemplo <ruta> ...]
```

Queda en `~/.claude/nexus/solicitudes/perfiles.yaml`, viaja en el reporte del motor
(`engine.py report`) al canal del equipo, y el arranque de sesión en el framework la lista. Sin
esto, que a un compañero le faltara un perfil solo se sabía si él lo contaba
(DESIGN_entrega-equipo.md §1.2, 2026-09-06). Se declara en la Tarjeta: «solicitud SOL-… anexada».

Su razón de ser: sin este paso, un repo con paquetes SSIS o notebooks se inventaría completo, el
gate da 1.00 y el usuario cree que NEXUS los miró. Un hueco declarado deja decidir; uno silencioso
hace creer. Es la misma disciplina que el framework ya exige a sus detectores: *todo detector
declara el universo que cubre y el que no*.

**2.4 — Asignar el `kind` más específico** (orden: endpoint > handler > validator >
plugin > feature_flag > module > file). Sin match → `kind: file` — el genérico de
fallback, el caso común. `unclassified` NO es el bucket de "sin match": se reserva para
el archivo raro que INVENTORY no pudo leer/decodificar (˜0 en la práctica). Registrar
`classification_confidence` y `detection_rule` (id de la regla del perfil, o
`generic:<convención>`). Las clasificaciones `medium`/`low` quedan flagged para revisión
de DISCOVER — no son verdad final.

**2.5 — Sub-units.** Símbolos dentro de archivos (un router con N endpoints) → registrar
como units propias con su prefijo (`EP:`, `HND:`, …).

**2.6 — Language + generated.** `language` viene de `language_extensions` del perfil
(extensión sin perfil → `other`). Generados: los `generated_patterns` del perfil + el
header universal `(?i)(do not edit|auto-generated|generated by)` → `generated: true`.

### Fase 3 — content_hash + secrets

**3.1 — SHA256 por archivo.** Error de lectura → halt `file_unreadable` (path exacto).
NO cobertura parcial.

**3.2 — Detección de secrets (NEXUS-INV-005).** Escanear cada archivo por patrones de
secret (CORE §14). Registrar `secrets_detected: <N>` (conteo, nunca contenido).

**3.3 — size_lines.** Texto → contar líneas. Binario → `size_lines: null, binary: true`.

### Fase 4 — Construir inventory.yaml + INIT ledger

**4.1 — Construir `inventory.yaml`** (schema abajo). Computar `totals.structural_units`
= sum of `by_kind[endpoint, handler, validator, plugin, feature_flag]` — denominador
canónico para el coverage_view (CORE §15, G1). Validar contra schema.
**4.2 — Atomic write** `.nexus/inventory.yaml.tmp` → validar → rename. Falla → halt.
**4.3 — INIT ledger** — cada unit estructural en `understanding: unknown`,
`inventoried: true`, `confidence: null`.
**4.4 — Atomic write del ledger.**
**4.5 — _state.yaml** — `pipeline.inventory.status = done`, `last_run_hash`,
`decisions[]` append. Backup de `_state.yaml` antes de modificar (CORE §17).

**Validación mecánica del artefacto (obligatoria, antes del `rename`; es la regla
`artifact_validates_mechanically` del `objective_check`, con su fila en la Tarjeta).**
El paso «validar» de arriba **se ejecuta**, no se lee:

```
python ~/.claude/nexus/tools/validar_artefacto.py <ruta>.tmp --tipo inventory --exigir-perfiles
```

Código distinto de 0 → **halt**, con la línea del error en la Tarjeta. El comando y su salida
van en el `objective_check`. Nació el 2026-09-05: el `inventory.yaml` de crewAI-examples salió
con una lista separada de su clave, YAML inválido, y dejó el proyecto entero ilegible para el
índice sin que ninguna verificación declarada lo notara (EVAL_cobertura-universal.md C6).


### Fase 5 — Validación de exhaustividad + Report

**5.1 — Gate duro.** `count(árbol post-exclusiones) == count(inventory.yaml#files)`.
Diferencia → 0 → halt `inventory_partial` con lista de faltantes. NO termina en `done`.
**5.2 — Log** append a `invocations.log` (CORE §6 — Gap 6).
**5.3 — Engram** tag `project:<id>`.
**5.4 — Liberar lock.**

**5.5 — Rendir la Tarjeta de Skill (CORE §22).** El Report final ES la Tarjeta:

```
+- NEXUS-INVENTORY  ·  outcome: done  ·  <run_id> ----------------+
¦ 1. ¿QUÉ HICE?                                                   ¦
¦    Inventarié <N> archivos (100% del árbol) · <total> units.    ¦
¦    <K> con kind específico · <F> kind:file: el kind genérico    ¦
¦    y más común (datos/docs/config), no código sin clasificar.   ¦
¦ 2. ¿CÓMO SÉ QUE ESTÁ BIEN?                                      ¦
¦    ✓ file_count_consistency   <tree> == <inventory>             ¦
¦    ✓ content_hash_validity    <N>/<N> sha256 válidos            ¦
¦    ✓ no_duplicate_paths       0 duplicados                      ¦
¦    ✓ kind_values_in_enum      todos en el enum (CORE §21.1)     ¦
¦    ✓ detection_rule_refs      <K> reglas: perfil + genéricas    ¦
¦    ✓ stack_profile_resolved   <profiles> · o modo unknown       ¦
¦    ✓ artifact_core_version    <v> == SKILL.md · schema vigente  ¦
¦    ✓ artifact_validates_mech  validar_artefacto.py -> 0         ¦
¦ 3. ¿QUÉ NO SÉ / QUÉ ES HIPÓTESIS?                               ¦
¦    <U> unclassified · <S> archivos con secrets (redactados)     ¦
¦    clasificaciones medium/low: <M> — DISCOVER las re-valida     ¦
¦ 4. EVIDENCIA   .nexus/inventory.yaml · coverage_ledger.yaml     ¦
¦ 5. ¿QUÉ SIGUE?   nexus-discover                                 ¦
+-----------------------------------------------------------------+
```

En outcome `halted` (ej. `inventory_partial`), la parte 5 muestra la causa + las
opciones del architect (`error_templates.yaml`). La Tarjeta se rinde en TODO outcome.

**Y la anexa** (CORE §22.2 regla 5): rendirla en la terminal no basta — lo que la skill
observó se pierde con el scroll. Al cerrar, en cualquier outcome:

```
python nexus/tools/bitacora.py append --skill nexus-inventory --outcome <outcome> --run-id <run_id> --archivo -
```

## Schema de `inventory.yaml`

```yaml
schema_version: 1
artifact_type: inventory
nexus_core_version: 1.29.0
last_updated: <ISO-8601>
repo_hash_at_update: <ancla: `nexus/tools/ancla.py <repo_root>` — commit con git, hash del árbol sin git>
ancla_tipo: git | arbol
totals:
  files: N
  by_kind: {file: N, module: N, endpoint: N, handler: N, validator: N, plugin: N, feature_flag: N, unclassified: N}
  structural_units: N   # endpoint+handler+validator+plugin+feature_flag — denominador canónico de coverage (G1 CORE §15)
exclusions_applied: [...]
stack_profiles_applied: [<profile_id>…]                 # [] en modo unknown_stack
files:
  - path: <ruta relativa>
    kind: file|module|endpoint|handler|validator|plugin|feature_flag|unclassified
    classification_confidence: high | medium | low
    detection_rule: <id de regla del perfil | generic:<convención>>
    language: <de language_extensions del perfil | other>
    content_hash: <sha256>
    size_lines: <int | null>
    binary: false
    symlink: false
    symlink_target: null
    generated: false
    secrets_detected: 0
    security_hits: [{rule_id, line, severity}]      # `seguridad.py`; pistas INFERIDA, no veredictos
    sub_units: [{kind, identifier, line_start, line_end}]
detection_effectiveness:
  <rule_id>: {matched: N}
  unclassified: {count: N, by_extension: {...}}
language_distribution: {<language>: <fraction>…}        # NO se estima: sale de `lenguajes.py` (2.2)
```

## Lo que INVENTORY NO hace

- No razona arquitectura (DISCOVER) ni construye topología (MAP) ni traza flujos (EXTRACT).
- No modifica código. No ejecuta git (más allá de `rev-parse`).
- No asigna `operational_criticality` (MAP).
- No infiere `kind` desde semántica — solo patrones literales.
- No promueve `unclassified` a un kind concreto (DISCOVER).

## Compliance (CORE §18)

- [x] Anexa esa Tarjeta a `.nexus/bitacora.md` (CORE §22.2 regla 5).
- [x] Rinde la Tarjeta de Skill al architect en todo outcome (CORE §22).
- [x] Declara `nexus_core_version: 1.29.0` + cumple RULES.md primera instrucción.
- [x] `runtime_mode: mechanical` — escribe solo inventory.yaml + INIT ledger + _state.yaml + ignore files.
- [x] Lock adquirido en pre-fase (CORE §13).
- [x] NEXUS-INV-004 — gitignore/dockerignore enforced.
- [x] NEXUS-INV-005 — secrets excluidos + `secrets_detected` por conteo.
- [x] NEXUS-INV-006 — reglas de detección desde perfiles de stack; cero hardcoding de lenguaje.
- [x] Exhaustividad 1.00 o halt `inventory_partial` (NEXUS-PRINCIPLE-001).
- [x] Atomic write; `_state.yaml.backup` antes de modificar.
- [x] Project Isolation — opera solo desde `git rev-parse --show-toplevel`.
- [x] State-aware — skip si done @ HEAD actual.
