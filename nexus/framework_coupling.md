# NEXUS — Manifiesto de acoplamiento del framework

**Fuente única de "si tocas X, actualiza Y".** Legible por el architect y por Claude.
Antes de agregar/editar/quitar algo del framework NEXUS (`nexus/`, `skills/nexus-*/`,
`hooks/`, los instaladores, este repo), consulta la sección que aplique.

**Dos capas de protección:**
- **Reactiva (el gate):** `hooks/pre-commit` corre `check-encoding.py` + `check-consistency.py`
  y **bloquea el commit** ante drift mecánico (C1-C6). Regenera el diagrama solo.
- **Proactiva (este manifiesto):** te dice *antes* qué sincronizar — incluido lo **semántico**
  que el gate NO puede ver. El gate es la red; esto es el mapa.

> Cuando descubras un acoplamiento nuevo, **agregalo acá**. Este archivo es la memoria
> del framework sobre sí mismo.

---

## Parte A — Acoplamientos MECÁNICOS (el gate los bloquea)

Enforced por `check-consistency.py` (C1-C6) + `check-encoding.py`. Si te olvidas, el commit
no pasa — pero saberlo antes evita el rebote.

| # | Si cambias… | Sincroniza… | Gate |
|---|---|---|---|
| A1 | La **versión de CORE** (`version:` en CORE.md) | `nexus_core_version` + título `# NEXUS-X vA.B.C` + "Comply with NEXUS-CORE vA.B.C" en **TODAS las skills canónicas** | C1 |
| A1b | La **versión de CORE** (sigue de A1) | los artefactos de gobernanza que declaran su propia `nexus_core_version` y que C1 **NO mira**: `audit_ledger.yaml` (+ su `last_updated`), `error_templates.yaml`, `INSTALL.md`, los `*.contract.md`, `framework_invariants.yaml`, `RULES.md`. **Solo la versión DECLARADA del artefacto** — las referencias históricas (qué versión tenía una skill cuando se la auditó, qué versión menciona un hallazgo viejo) NO se re-estampan: falsearían el registro | ninguno — se detecta midiendo, no por gate |
| A2 | **Agregas/quitas una skill canónica** | conteo de `CORE §5` (`# N SKILL.md`) + fila en `CORE §16.1/16.2` | C2, C2b |
| A3 | **Agregas/quitas cualquier dir `nexus-*`** (incl. companion/alias) | conteo de `CORE §5` | C2 |
| A4 | Una skill que va en **routing** | `CORE §24.1` (tabla) **Y** el template de `nexus-prepare §4.1` — deben tener el mismo set de `/nexus-*` | C3 |
| A5 | Mueves un schema a un **`*.contract.md`** referenciado en `CORE §5` | crear el archivo en `nexus/` | C5 |
| A6 | El **inventario de skills** (agregas/quitas) | el diagrama `NEXUS_diagrama_flujo.html` | C6 — **automático** (pre-commit lo regenera + stagea) |
| A7 | **Cualquier texto** en CORE/skills | sin comparadores Unicode `>= <= !=` (usar ASCII) | C4 |
| A8 | **Cualquier archivo** del framework | UTF-8, sin BOM, LF, sin mojibake/`U+FFFD` | encoding |
| A9 | **Cualquier `.ps1`** | ASCII puro — sin cajas, flechas, guiones largos ni acentos | encoding (los `.ps1` no se escaneaban: `is_operational` los excluía) |

---

## Parte B — Acoplamientos SEMÁNTICOS (el gate NO los ve — tu juicio)

Nada acá lo caza `check-consistency`. Es donde de verdad se rompe NEXUS sin avisar.

| # | Si cambias… | Sincroniza… | Por qué |
|---|---|---|---|
| B1 | El **artefacto/schema que produce una skill** (p.ej. `operational_map.yaml` de MAP) | las skills **downstream que lo consumen** (pipeline: inventory→discover→map→extract→registry→audit; y consumidores de Capa K: `nexus-entrypoint`, `gen_project_graph.py`) — los ids **completos y con prefijo**, a proposito: esta fila nombraba `impact, trace` sin el `nexus-`, sobrevivio a su retiro del 2026-08-26 porque el barrido de referencias grepeaba `nexus-impact`, y quedo mandando a sincronizar dos skills que ya no existen | el consumidor parsea contra el schema viejo |
| B2 | Agregas un **hook de Claude Code** | cablearlo en el `WIRING` del instalador correcto (`hooks/install/install.py` para hooks de framework · `skills/<skill>/install/install.py` para hooks de skill) + su README; correr el instalador regenera `settings.json` | `settings.json` es local/gitignored — sin el instalador el hook no corre en otras máquinas |
| B3 | Agregas un **script nuevo en `hooks/`** o en `skills/*/hooks/` | verifica que `install.ps1`/`install.sh` lo distribuyan (hoy copian `hooks/` completo + el dir completo de cada skill) | si el instalador no lo copia, no llega por instalación-por-script |
| B4 | Las **prohibiciones `CORE §24.2`** o los **invariantes del template `§24.3`** | el template de `nexus-prepare §4.1` (Regla 2 / Regla 3 / tabla de artefactos / Regla de arranque) | `§4.1` es el productor único de la sección `## NEXUS` del CLAUDE.md de proyecto |
| B5 | Agregas una **regla de comportamiento en prosa** | registrala en `hooks/PROMOTION.md` (candidata); si se viola >= 2 veces (criterio `NEXUS-poe.md §5`), promovela a hook | evita que reglas nuevas se pierdan en prosa al 70% de cumplimiento |
| B6 | Agregas una **skill canónica** | debe declarar el contrato `§7.1` (`nexus_core_version`, `layer`, `runtime_mode`, `scope_limits`) y rendir la **Tarjeta de Skill `§22`** en todo outcome | `nexus-health` lo audita; una skill sin Tarjeta/contrato es no-compliant (§18) |
| B7 | Agregas una **companion skill** (fuera del pipeline) | fila en `CORE §16.3` + frontmatter **solo** `name`+`description` (sin `nexus_contract`) | `nexus-health` audita §16.3; una companion con contrato es un falso positivo |
| B8 | Un **`*.contract.md`** (schema de artefacto) | las skills que **producen y consumen** ese artefacto | el contrato es prescriptivo — las skills deben cumplirlo |
| B9 | Un protocolo de la **jerarquía de 4 niveles** (`NEXUS-ciclo-de-proyecto` / `NEXUS-poe` / `NEXUS-regla-cero` / Plan Vivo en `CLAUDE.md`) | las **referencias cruzadas** entre ellos + a CORE (`§22`, `§24`) | se referencian mutuamente; un cambio de nombre/sección deja punteros colgando |
| B10 | Las **reglas de detección/exclusión** de una skill (p.ej. exclusiones de `inventory §1.1`) | verifica que sea **fuente única** (grep del patrón); hoy inventory lo es | si estuviera duplicado, habría drift silencioso |
| B11 | El **enunciado de CORE §2.7** (el ambiente es configuración) | audit Fase 5.5 (check) + CORE §24.2 ítem 9 + template prepare §4.1 Regla 3 + fila candidata en `hooks/PROMOTION.md` | el principio tiene 4 puntos de operacionalización; cambiar el enunciado sin sincronizarlos deja detección/prohibición desalineadas |
| B12 | Agregas una **garantía de reconciliación** en un `*.contract.md` (p.ej. `operational_map` §12 / §12b) | el `objective_check` + el `failure_gate` + **la fase que la produce** en la skill productora | una garantía sin check es prosa. Y ojo con la forma: una garantía que compara el artefacto **consigo mismo** (`X_enumerated == X_total`) es autoconsistente y **no detecta deriva** — necesita un ancla EXTERNA (INVENTORY, el catálogo, el registry) |
| B13 | Escribes un **campo de identidad** en cualquier artefacto (`repo_hash_at_update`, `last_updated`, `run_id`) | que lleve un valor **resuelto** — nunca un placeholder | un literal `<git-head>` / `TODO` / vacío vuelve **insatisfacible** todo gate que lo compare contra un valor real: el gate deja de bloquear y **falla ABIERTO**, sin una sola señal (ADV: `<git-head>` neutralizó el gate P.3 de EXTRACT ~3 meses) |
| B14 | Agregas o cambias un **mecanismo de enforcement** (guard de pre-commit, hook, gate) | pregunta **cómo se activa en una máquina que no es la tuya** y cierra esa vía: doc de instalación (`INSTALL.md` §9) + red del lado del servidor (`.github/workflows/consistencia.yml`) | mecanismo versionado NO implica mecanismo activo. `core.hooksPath` vive en `.git/config` (local, no viaja); `settings.json` es local/gitignored; un archivo de raíz sin lista blanca en `.gitignore` ni siquiera se commitea. Tres ocurrencias en 2 días: quien clona commitea sin gate y sin enterarse. **El gate no puede detectar su propia ausencia** — ningún check lo atrapa, por definición |
| B15 | **`nexus/skills.yaml`** (el manifiesto de skills, F-M1) o el **inventario real de skills** | ambos entre sí: agregar/quitar/retirar una skill exige su fila (append-only; `estado: retirada` conserva la fila) **y** correr `nexus/tools/check_manifest.py` (cobertura disco↔manifiesto, solapes declarados, grafo de artefactos cerrado, aciclicidad). Si cambia qué artefacto produce/requiere una skill, actualiza su fila (y B1/B8 siguen aplicando) | el manifiesto describe el comportamiento ACTUAL; una fila desactualizada convierte el dispatcher/parte-de-guardia futuros en mapa que miente. `check-consistency` (C2/C2b) NO valida skills.yaml todavía — hasta F-M3 el check es a demanda, no gate |
| B16 | Un script en el `WIRING` de un instalador **cambia de evento** (p.ej. H-02: `reanchor.py` de `PostToolBatch` a `PostToolUse`) | verifica que la purga del instalador recorra **todos los eventos ya presentes en `settings.json`**, no solo los del `WIRING` vigente — si no, la entry vieja del evento anterior queda huérfana para siempre (nadie la vuelve a purgar porque ya no está en la lista que se itera) | medido en `hooks/install/install.py` y `skills/nexus-anclaje/install/install.py`: ambos purgaban `for event in {e for e,_,_,_ in WIRING}`, que solo cubre eventos VIGENTES. Fix: `for event in set(hooks) \| {e for e,_,_,_ in WIRING}` |
| B20 | Agregas un **artefacto nuevo dentro de `.nexus/`** | clasificalo: ¿responde *"qué sabemos del sistema"* (→ se versiona) o *"qué está haciendo esta persona ahora"* (→ al bloque de ignore de `nexus-inventory` P.5)? Y sincroniza los cuatro lugares donde vive esa lista: `NEXUS-INV-004`, `CORE §5`, `inventory` P.5 y la regla de `CLAUDE.md` | Ignorar de más es peor que de menos: el conocimiento que no se commitea no viaja, `git clean -fd` lo borra, y quien clona arranca de cero. Es el defecto que INV-004 tuvo hasta v1.27.0 — el invariante de "inocuidad" impedía el beneficio central del framework |
| B25 | Cambias la lista de lo que INV-004 ignora (agregas/quitas una excepción de caso-por-caso) | los MISMOS 6 lugares que la definen: `framework_invariants.yaml`, `CORE.md §5`, `nexus-inventory` P.5, `nexus-health`, `CLAUDE.md` del architect, y el `.gitignore` de cualquier proyecto YA migrado bajo la version anterior | v1.27.0 excepcionaba respaldos y `.nexus_preview/` shadow por juicio "ruido vs señal"; v1.28.0 lo revirtio el mismo dia porque el architect decidio que ese juicio no le toca a una skill. Un invariante que cambia de criterio DEJA HUERFANOS los repos ya migrados con el criterio viejo — no alcanza con cambiar la definicion, hay que re-aplicarla a lo ya migrado |
| B26 | Tocas **`nexus/lexico_prohibido.yaml`** (agregas/quitas una forma, o una excepción) | corre el fixture: `python nexus/tools/check_lexico.py nexus/tools/fixtures/lexico_rojo.md` debe seguir dando **exit 1**, y `python nexus/tools/check_lexico.py` sobre el framework debe seguir dando **exit 0**. Las dos puntas: si el fixture deja de tronar el check quedó ciego; si el framework se pone rojo, la forma nueva tiene falsos positivos o hay prosa sin barrer | El lexicón es DATO y el check es MECANISMO — por eso ampliarlo no toca código y no hay gate que lo mire. Una forma mal elegida rompe en silencio: `escribí`/`seguí` son voseo Y pretérito neutro de 1a persona a la vez, y `mira`/`será` comparten sufijo con el futuro. Agregar "por completitud" sin correr el fixture es exactamente cómo un check se vuelve ruido y deja de creerse |
| B33 | Tocas **cualquier pieza del ciclo «roto»** — `check_procedencia`, `feed_scope`, `scope_guard`, `parte_bug_guard`, la plantilla o la tabla §2b | corre `python nexus/tools/test_ciclo_roto.py` y lee **por clase**: **(A) camino feliz es bloqueante** —si falla, el ciclo está roto de forma trivial y (B)/(C) no se leen—, (B) son los gates, (C) la regresión de falsos positivos ya pagados. Está en el `pre-commit` y en el CI, así que en la práctica te lo corre él a ti: lo que hay que hacer es **leer el reporte**, no acordarse de ejecutarlo | Los fixtures prueban cada pieza por separado y estaban **todos verdes** cuando aparecieron los 4 falsos positivos del piloto: salieron de usarlas **juntas**. Y ojo con el modo de fallo del propio banco — en su primera corrida, de 3 fallos **uno era del ciclo** (`NO_REPRODUCIBLE` tratado como cierre) y **dos eran del runner** (casos mal construidos). Arreglar el ciclo por un caso mal construido degrada una garantía real: **diagnostica de qué lado está el fallo antes de tocar nada** |
| B32 | Cambias los campos de **§8** del parte-bug, o el nombre del campo `parte_bug` del contrato | `nexus/tools/feed_scope.py` **lee §8 y escribe el contrato**: es la ENTRADA del lazo, no un enforcement — el que bloquea sigue siendo `scope_guard`. Tocan lo mismo tres piezas: la plantilla (§8 `puntos[].archivo`), el feeder (`archivos_de_s8`) y `parte_bug_guard` (que resuelve el parte por `contrato["parte_bug"]`). Verifica con `feed_scope.py <parte> --dry-run`: debe listar los archivos de §8 | Nunca construyas un segundo guard "post-diff" para esto — sería el **B10** que el veredicto extensión-no-paralela prohíbe: dos mecanismos compitiendo por la misma responsabilidad, divergiendo al primer cambio. `scope_guard` ya bloquea fuera-de-scope, cableado y vivo; lo que faltaba era **encender el contrato**, no vigilar otra vez. Y el campo `parte_bug` no es cosmético: sin él el guard aceptaba el parte de *cualquier* bug — medido, el parte del piloto 1 dejaba mudo al guard durante el piloto 2 |
| B31 | Le das a una **puerta** una exigencia nueva (un guard que la lea), o renombras una de las cuatro | la puerta vive en **cuatro** lugares que deben decir lo mismo: el schema en `skills/nexus-anclaje/SKILL.md`, la tabla de `nexus/GUIA-PUERTAS.md`, el `puertas:` de cada skill en `nexus/skills.yaml` —de donde `nexus/tools/puerta_skill.py` la lee al anclar— y el guard que la consume (hoy `hooks/parte_bug_guard.py`, constante `PUERTA_VIGILADA`). Y el guard nuevo se cablea **en el evento donde va a terminar**, no en el que le basta hoy | Una puerta mal escrita en el contrato no da error: `parte_bug_guard` compara contra `"roto"` en minúsculas y cualquier otra cosa cae en `precondition_absent` — el guard queda silencioso y **parece sano**, con `passed` inexistente y ningún aviso. Es enforcement-fantasma por typo. Sobre el evento: nacer en `PostToolUse` y promover a bloqueo después obliga a migrar, y esa migración es la que deja residuos huérfanos (B16) |
| B30 | Agregas, quitas o renombras un campo de **`_task_contract.json`** | son **seis** lectores más su schema: `scope_guard`, `track_touched`, `reanchor`, `precompact_dump`, `sessionstart_reinject`, `poe_close`, `parte_bug_guard`, y el schema en `skills/nexus-anclaje/SKILL.md` (que es la fuente — el contrato lo escribe esa skill). Ningún gate lo verifica | El contrato es el artefacto más leído del framework y **no tenía fila en este manifiesto** hasta 2026-08-24: se le agregó `puerta` y hubo que buscar sus lectores con `grep` porque nadie los había anotado. Todos leen con `.get()` y siguen de largo si el campo falta, así que un rename no rompe nada — solo apaga en silencio al que dependía de él |
| B29 | Agregas, quitas o renombras un campo de `_parte-bug.yaml`, o cambias una `_clase` de sección | son **cuatro piezas acopladas**, y ninguna truena si se desincroniza: la plantilla (`skills/nexus-explorar/assets/_parte-bug.yaml`), la validación (`check_procedencia.verificar_parte_bug`, que nombra las secciones en `SECCIONES_L2/L3`), el render (`render_parte_bug.py`, con su lista `SECCIONES`) y los fixtures. Corre las dos puntas: `parte_bug_verde.yaml` debe seguir dando **exit 0** y `parte_bug_rojo.yaml` **exit 1** | El fixture verde fue el primer consumidor rico del gate y destapó **seis** clases de falso positivo que un parte simple no mostraba. La lección es sobre el modo de fallo, no sobre esos seis: un campo renombrado en la plantilla y no en el check deja de validarse **en silencio** — sin error, sin aviso, con el parte pasando en verde. Y una `_clase` puesta a `juicio` por comodidad exime a toda una sección de traer procedencia: es la forma más barata de desactivar el gate sin tocarlo |
| B34 | Renombras `repo_hash_at_update` en un artefacto de `.nexus/`, o cambias donde vive dentro del archivo | el **parte de guardia** lo lee de `flows.yaml`, `operational_map.yaml` y `coverage_ledger.yaml` para mostrar la distancia en commits del ancla (`hooks/nexus_map_sessionstart.py`, seccion «anclas de conocimiento»). Corre el hook contra un repo con `.nexus/` y verifica que la linea siga listando los TRES artefactos | Falla en silencio hacia «no lo muestro», nunca rompe la sesion — que es justo lo que lo vuelve traicionero: la linea desaparece y nadie se entera. Ya paso una vez en el diseño: la primera version leia solo los primeros 4000 bytes y **flows.yaml quedaba fuera**, porque pone el campo en la linea 10691. Se corrigio mirando las dos puntas del archivo. El dato importa: `flows.yaml` anclado a 74 commits tenia **41% de sus citas rotas** (adv, 2026-08-26) |
| B28 | Cambias la firma de `wiring_de`, `dir_de_hooks`, `actor_de` o `INSTALADORES` en `check_wiring.py` | **el parte de guardia los importa** (`hooks/nexus_map_sessionstart.py`, `_hooks_declarados`) para calcular el denominador del enforcement. Corre el hook y verifica que la línea siga diciendo "N de M declarados", no "denominador no legible" | El import es deliberado: reimplementar la resolución de actor en el hook dejaría dos lectores del `WIRING` que pueden divergir, y B27 sería cierto en uno y falso en el otro. El precio es este acoplamiento — declarado antes que descubierto. Falla en silencio hacia el formato degradado, nunca rompe la sesión: por eso hay que mirarlo, no esperar a que truene |
| B27 | Renombras un hook, o cambias el `_ACTOR` con que firma sus eventos | son DOS identidades distintas y `check_wiring` W4 cruza una contra la otra: el `WIRING` lo nombra por **archivo**, el log lo registra por **`_ACTOR`**. W4 resuelve el actor leyendo `_ACTOR` del script (`actor_de()`), con fallback al nombre. Si cambias uno, verifica que el otro siga apuntando al mismo hook, y que el `_ACTOR` no colisione con el de otro emisor | Derivar el actor del nombre del archivo produjo acusaciones falsas contra hooks **vivos**: medido 2026-08-24, `nexus_map_sessionstart.py` firma `map_sessionstart`, y `lexico_guard.py` firmaba `check_lexico` (ya corregido ese mismo día). Los dos tenían eventos y los dos fueron declarados ENFORCEMENT-FANTASMA. El fallback silencioso es lo que lo vuelve traicionero: no hay error, solo un actor que nunca aparece. Y un `_ACTOR` que coincide con el nombre de un **check** funciona hasta el día en que ese check se instrumenta — ahí las dos fuentes se mezclan **hacia atrás**, sin campo que las distinga: por eso se renombra en el mínimo de costo, no cuando duele. **Todo renombre emite `actor_renamed` con el conteo de huérfanos**, y esa costura no solo documenta: al llevar `outcome: fired` le da actividad al actor nuevo desde el instante cero, así que W4 no lo acusa por una discontinuidad que ya está explicada. El log **no** se reescribe |
| B24 | Copias archivos con `Get-ChildItem -Recurse` y `.Substring()` por longitud en un `.ps1` | calcula el prefijo con `(Get-Item $ruta).FullName`, nunca con la cadena interpolada (`"$Repo
exus"`) — mismo patrón ya usado para `$HooksRoot` | `$env:TEMP` puede resolver en 8.3 short-name (`MIXTLI~1.FON`) mientras `Get-ChildItem` devuelve `.FullName` en forma larga (`mixtli.fonseca`): son la misma ruta con distinta LONGITUD de texto. El `Substring()` corta por conteo de caracteres, así que el desajuste dejaba basura al inicio de cada ruta relativa — `nexus/CORE.md` se instalaba en `nexusus/CORE.md`, la instalación *parecía* completarse (32 skills, versión correcta) y `nexus/` quedaba vacío salvo 4 subdirs. Encontrado recien porque nunca se habia corrido el instalador de punta a punta en un sandbox real — parsear no es instalar |
| B23 | Tocas **`hook_command` / el intérprete** en un instalador de cableado | hacelo en **los DOS**: `hooks/install/install.py` y `skills/nexus-anclaje/install/install.py` son gemelos (mismo `hook_command`, `is_ours`, `entry_for`, `atomic_write`), distinto scope | El literal `python` estuvo en ambos: era una apuesta sobre el PATH que tendría Claude Code al disparar la hook, no sobre el que corrió el instalador. Cambiar uno solo deja la mitad de las hooks cableadas contra un comando que puede no existir. Ojo con lo que NO hay que tocar: `is_ours()` y el W2 de `check_wiring` matchean por **ruta del script**, no por el prefijo — por eso cambiar el intérprete no rompe idempotencia ni el check |
| B21 | Tocas **`install.ps1` / `install.sh`** o agregas un mecanismo de enforcement que el instalador deba encender | que el instalador lo **ejecute**, no que lo imprima como sugerencia; y que declare el **intérprete** que ese mecanismo necesita (hoy Python 3, abortando si falta) + `INSTALL.md` §7 | Un instalador que sugiere no instala. Hasta v1.27.0 los dos `install.py` de cableado se imprimían con `Write-Host`/`echo`: quien no los corría quedaba con las skills andando y las 10 hooks apagadas, sin una sola señal. Es B14 ocurriendo dentro del propio instalador |
| B22 | Escribes o editas **cualquier `.ps1`** | valida que **parsee**, no sólo que sea ASCII: `[System.Management.Automation.Language.Parser]::ParseFile(...)` | El gate A9 atrapa el no-ASCII, que es la causa que tuvimos — pero **no parsea**: un here-string mal cerrado o un paréntesis suelto pasan el encoding y revientan igual. `install.ps1` estuvo publicado y sin poder ejecutarse en Windows, y el error que tiraba ("falta el paréntesis de cierre") no señalaba la causa real |
| B19 | Agregas un **hook nuevo** o tocas uno existente | instrumentalo con `evlog.log(repo, actor, event, outcome, detail)` — `outcome` es uno de `fired`/`passed`/`precondition_absent`/`error`, **nunca un booleano**. **Y "instrumentar" significa que la RUTA DE EXITO registre, no que exista una llamada al logger**: recorre las salidas del hook una por una y verifica que cada una emita — incluidas las que permiten, y sobre todo **las escotillas/bypass, que deben emitir `fired` con motivo propio** (un bypass invisible del guard es peor que un bloqueo invisible). Cierra con **verificacion de vida por outcome**: un evento real de cada outcome que el hook pueda emitir, no solo del primero que se te ocurra probar. Sin instrumentar, `check_wiring` W4 no puede medir su actividad y el hook queda fuera del radar de enforcement-vivo | La distinción de tres estados es la lección de H-02 hecha código: "no disparó" NO implica "no corre" — puede ser precondición nunca dada. Un log que solo registre disparos reconstruye el diagnóstico falso, ahora automatizado. Y **solo hechos, nunca autoevaluaciones**: un LLM que registra sus propios éxitos reintroduce el punto ciego por la puerta del logging |
| B18 | Agregas, quitas o **cambias de evento** cualquier fila de un `WIRING` | corre `python nexus/tools/check_wiring.py` (W1 el script existe · W2 está cableado en tu `settings.json` · W3 no quedaron residuos huérfanos del evento viejo). Es la contraparte mecánica de B14, y la Fase 2b de `nexus-health` lo ejecuta | B14 dice "mecanismo versionado NO implica mecanismo activo" pero nadie lo verificaba: HEALTH no miraba `settings.json` en ninguna de sus 9 fases. **Ojo con lo que el check NO prueba:** que el evento *dispare*. Un contador quieto no prueba un evento muerto — H-02 diagnosticó un hook como "muerto 10 semanas" cuando en realidad salía temprano por su precondición (contrato inactivo); al activarla, disparó. Para ese grado de garantía: activar la precondición y medir |
| B17 | Un evento del `WIRING` pasa a tener **más de un script** (p.ej. H-02: `PostToolUse` ahora tiene `track_touched.py` Y `reanchor.py`) | confirma que la purga sea **por evento, una sola vez, ANTES de anexar** — nunca dentro del mismo bucle que agrega filas | si la purga ocurre fila-por-fila del `WIRING` (patrón viejo), la segunda fila del mismo evento purga —y pierde— la primera que ya se había anexado. Ya corregido una vez en `hooks/install/install.py` (comentario propio lo documenta) pero `nexus-anclaje/install/install.py` todavía tenía el patrón viejo hasta F-M2 |
| B35 | **`nexus/GUIA-DEPURACION.md`** — el núcleo compartido del protocolo E-I-A-C (handle de correlación, disciplina de evidencia, umbral anti-drift, contenido no confiable, discriminadores de hipótesis, los 4 gates, la doble pasada) | las **dos** skills que lo referencian: `skills/las-4/SKILL.md` y `skills/nexus-debug/SKILL.md`. Cambia **ahí**, nunca en una skill. Verifica las dos puntas: (a) `grep -c GUIA-DEPURACION` en ambos SKILL.md sigue siendo `>0`; (b) el texto del núcleo **no reapareció** copiado en ninguna. Si una skill necesita apartarse de la guía, que lo **declare con su razón** en el punto donde se aparta — ya hay dos precedentes: la consecuencia del handle faltante (§1) y la escala de confianza (§6.1) | Nacieron como el **mismo** protocolo escrito dos veces, ambas en uso (15 y 17 invocaciones), y **divergieron sin que nadie se enterara**: medido el 2026-08-26, `nexus-debug` exigía una "segunda pasada" cuyo procedimiento solo existía en `las-4`, y no tenía una sola línea sobre contenido no confiable en una fase cuyo trabajo es abrir logs y respuestas de API ajenas — ausencia de **seguridad**, no de estilo. Este acoplamiento **no estaba en este manifiesto**: la auditoría predijo el modo de fallo (*"cuando alguien corrija uno, el otro queda viejo y nadie se va a enterar"*) y la medición mostró que ya había ocurrido. Y ojo con el otro extremo: el diff también mostró **especialización legítima** (A-08 y la cláusula M2 exigen `fix_log` y `registry`, que `las-4` no puede suponer). Centralizar eso también hubiera roto las dos: la §7 de la guía es la lista explicita de lo que **no** se muda |
| B36 | El **protocolo de pruebas de skills** (`nexus/PROTOCOLO-PRUEBAS-SKILLS.md`) o cualquier material del **buzón sellado** (`Downloads/Pruebas_nexus/`) | **Nunca las dos cosas.** El protocolo es conocimiento firmado y vive **versionado en `nexus/`, en una sola copia**; la instrucción del constructor y el answer-key viven en el buzón y **no se versionan jamás**. Antes de mover un archivo entre los dos, aplica la pregunta de `§0-bis` del protocolo: *¿esto gobierna cómo se corre la prueba, o contiene lo que la prueba busca?* Lo primero al repo, lo segundo al buzón | Las dos direcciones rompen algo distinto, y ninguna avisa. **Versionar el sellado** pone las siembras al alcance de cualquier sesión de examen y **anula la corrida** por `§0` — el daño se descubre cuando ya no hay prueba válida. **Dejar el protocolo fuera del repo** lo saca de git: no viaja, `git clean -fd` lo borra, y una segunda copia «de trabajo» reproduce el S2 que este arco pagó (`las-4` ~ `nexus-debug`: el mismo documento en dos residencias, ambos en uso, divergiendo en silencio). Por eso el archivo del buzón quedó como **puntero y no como copia**: un puntero no puede divergir |
| B37 | Agregas, cambias o retiras un **perfil de stack** (`nexus/stack_profiles/*.yaml`), o una clave de su `detection:` (`check_perfiles.py` cruza las claves contra el §2 y la regla §4 del contrato: una clave que el contrato no conoce es un dato que ninguna skill lee — así quedó `path_signals` el 2026-09-05) | `stack_profiles/_index.yaml` (entrada con `composition`, **y quitar la familia de `unprofiled_families` si el perfil nuevo la cubre**: dejarla ahi hace que NEXUS declare como hueco algo que ya modela) + `stack_profile.contract.md` §7 (tabla de incluidos) + `CORE §20.6` (lista) + el umbral de `nexus-health` ("registry con >= N perfiles") si baja el conteo. Si cambias el **schema** del perfil (§2) o la **regla de selección** (§4): `nexus-inventory` 2.1/2.2 (quien selecciona y aplica) y `CORE §20.3` (quien lo enuncia); `nexus-discover`/`nexus-map` leen `stack_profiles_applied[]` como lista y no cambian | el instalador copia `stack_profiles/` completo, así que el archivo viaja solo; lo que NO viaja solo es el índice, la tabla y la lista, que son **tres copias de la misma verdad y ningún gate mecánico las cruza**. Medido el 2026-08-29: la ola que agrego `sql` y `dbt` actualizo el indice y olvido las otras dos, en la misma sesion en que escribia la fila B39 de este manifiesto. Un manifiesto se consulta al empezar y se olvida al terminar: la contramedida es cerrar con la pregunta "que otras copias de esto existen", o un check que las cruce. Medido el 2026-08-28: no había fila para perfiles y la regla "un perfil por lenguaje" vivía en el contrato e inventory, no en CORE |
| B38 | Una skill del pipeline cambia de **estado** un proyecto (`_state.yaml#pipeline.<skill>.status`) | `~/.claude/nexus/registry_of_projects.yaml#pipeline_status` de ese proyecto. Hoy SOLO `nexus-inventory` (alta) y `nexus-entrypoint` (`last_seen`) lo escriben: discover, map, extract, audit y sentinel lo dejan desfasado | el registry es la única vista multi-proyecto; con `discover: not_started` mientras `_state.yaml` dice `done` (medido el 2026-08-28 en `nexus_dwh`), todo consumidor del registry (frente 2: conocimiento centralizado) hereda el desfase. Pendiente P.9: decidir quién escribe (cada skill al cerrar, o PREPARE al promover) |
| B39 | El **schema v3 del perfil** (`state_rules`, `data_rules`, `dialect_detection`) o la seccion **`data_units`** | los cuatro puntos donde vive esa cadena: `stack_profile.contract.md` §2/§2.1 (schema y garantia), `operational_map.contract.md` §5b/§5b.1 (que recibe el mapa y como resuelve nombres), `nexus-inventory` 2.2 (quien aplica `state_rules` y asigna `defines_data_units`) y `nexus-map` Fase 4b + el objective_check `data_units_from_rules_only` (quien construye las aristas y quien impide inventarlas). Y un quinto punto que no se ve: **de que artefacto lee MAP la lista de perfiles activos** (`inventory.yaml#stack_profiles_applied`, no `project.yaml`, que se desfasa si DISCOVER no re-corrio). Si agregas un `state_kind` o un `edge_kind` nuevo, va en los cinco | la cadena perfil -> inventory -> map es la unica via por la que una tabla deja de ser un archivo. Romper un eslabon no rompe nada visible: el mapa simplemente vuelve a no tener tablas, y el ejecutor las improvisa (defecto medido en 3 data warehouses, 2026-08-29). El gate `data_units_from_rules_only` es lo unico que lo convierte en falla ruidosa |
| B40 | Agregas o cambias una **pausa que pide decision al architect** (Review Session, gate con opciones, halt recuperable) | las tres lineas de `CORE §22.5`: `recomendado`, `si eliges otra`, `reversible`; y traducir todo numero a su consecuencia sobre el proyecto de quien decide | medido el 2026-08-29 simulando a un usuario que conoce su repo y no el framework: de 7 pausas contesto 5 A CIEGAS. Una pausa sin recomendacion no protege al architect, lo obliga a firmar sin saber, y esa firma queda registrada como decision suya. El gate que lo detecta no existe todavia: hoy lo sostiene esta fila y la revision humana |
| B41 | Cierras una mejora, la descartas, o una corrida abre una nueva | la fila correspondiente en `nexus/MEJORAS.md` (estado + la evidencia que lo respalda) y, si toca, el ledger | el registro de mejoras es la unica vista de gestion de los tres frentes; un estado que no se actualiza convierte el control en una lista de deseos. Regla dura del propio archivo: una mejora pasa a `terminado` SOLO con una corrida que la mida, y lo descartado se marca, no se borra |
| B45 | Editas el TEXTO de una regla de doctrina que se adopto con un banco medido (hoy: la escalera de `CORE §2.8`, en `plantillas/claude-md-doctrina.md`) | o se re-mide el banco con el texto nuevo, o se declara en el `EVAL_` que la version instalada **ya no es la medida**. El sello del texto medido esta en `EVAL_escalera-banco.md` | el numero vale para el texto exacto que se le dio al modelo, no para la idea. Retocar una frase de la regla y conservar el "-30% y seguridad 3/6 a 6/6" es atribuirle a un texto el resultado de otro. La escalera se instala con el texto que se midio, literal, y eso se verifico al escribirla (2026-08-31). Es el mismo problema que el banco cerrado resuelve al sellarse antes de construir, corrido una vuelta mas: sellar el estimulo, no solo el criterio |
| B46 | Agregas o cambias un archivo que se INSTALA (cualquier cosa bajo `nexus/`, `skills/nexus*/`, `hooks/`) | nada a mano: `hooks/install/engine.py` enumera la instalacion sola. Pero si el archivo NO debe instalarse, agregar su regla a `DIRS_EXCLUIDOS`/`SUFIJOS_EXCLUIDOS`, y si es estado de la maquina, a `ESTADO_DE_MAQUINA` | la enumeracion vive en un solo lugar a proposito: hasta 2026-09-02 estaba duplicada en `install.ps1` e `install.sh`, y la copia de Windows se corrigio dos veces sin que la de POSIX se enterara. Un archivo de estado que entre al manifiesto produce deriva permanente en `verify`, y un `verify` que siempre esta en rojo se ignora |
| B47 | Agregas un hook al `WIRING` de `hooks/install/install.py` | el script tiene que existir en `hooks/` (lo verifica W1 de `check_wiring`), y hay que **correr el instalador** en cada maquina: declararlo no lo cablea. `engine.py verify` lo reporta como `hooks_rotos` hasta que se corre | un hook declarado y no cableado es ENFORCEMENT-FANTASMA por definicion: el mecanismo promete enforzar y no esta enchufado. Es exactamente lo que W2 llama falla, no aviso |
| B48 | Cambias como se resuelve el interprete de los hooks (`python_command()`, en los DOS instaladores) | los dos gemelos a la vez (`hooks/install/install.py` y `skills/nexus-anclaje/install/install.py`), y **volver a correr ambos** en cada maquina. `check_wiring` W5b caza el cableado viejo que quedo atras | medido el 2026-09-02: la correccion del `4ec3026` (2026-08-19) estaba en el codigo de los dos instaladores y aun asi los 5 hooks de anclaje seguian cableados con `python` pelado en la maquina del architect, porque ese instalador no volvio a correr. El codigo corregido no corrige la maquina: hay que ejecutarlo |
| B49 | Agregas una skill al framework | su nombre en el pack que corresponda de `nexus/packs/` (el nucleo, o el rol que la usa). Ademas del catalogo y el manifiesto que ya piden B4 y A5 | una skill que no esta en ningun pack se publica en el `.zip` de `core` y en ninguno de rol, o al reves: existe en el repo y no llega a nadie. El pack es lo que decide que se instala por rol desde 2026-09-02 |
| B50 | Agregas un archivo en la RAIZ del repo | su entrada en la lista blanca del `.gitignore` (la primera linea es `/*`: todo lo de la raiz se ignora salvo lo que se nombre) | medido el 2026-09-02 al escribir `.gitlab-ci.yml`: el archivo existia en disco, `git status` no lo mostraba, y el pipeline del equipo nunca habria existido sin que nada avisara. Es el modo de falla que no avisa, en su forma mas barata de prevenir |
| B51 | Tocas `install.ps1` o `install.sh` | que sigan siendo ENVOLTORIOS: prerequisitos, clone y una llamada a `hooks/install/engine.py install`. Toda logica de instalacion va al motor, no al script. Lo verifica B7 del banco (`hooks/install/bench/`), que corre en el CI y busca las huellas que solo el motor debe conocer | los dos scripts eran gemelos con la misma logica duplicada, y la copia de Windows se corrigio dos veces sin que la de POSIX se enterara (nombre corto 8.3, `--settings` explicito). Desde 2026-09-02 hay una sola implementacion y los dos scripts producen instalaciones identicas byte a byte -- medido comparando sus manifiestos. El guard existe porque la divergencia no se ve: cada script funciona, y solo difieren en la maquina del otro |
| B52 | Cambias las etapas del pipeline (CORE §5, `_state.yaml#pipeline`) o la forma de la Tarjeta (CORE §22) | `nexus/tools/bitacora.py` (la lista `ETAPAS` y los `status` que cuentan como hechos), y el texto de CORE §22.2 regla 5 y de `nexus-prepare` que lo invocan | el avance que ve el architect al arrancar sale de esa lista: una etapa nueva que no este ahi no cuenta, y el porcentaje miente hacia abajo sin que nadie lo note. Pedido tras la primera instalacion real del equipo (T-25, 2026-09-02) |
| B53 | Cambias qué puede ser **objetivo de EXTRACT** (`flow_target_kind`: path o `DATA:` unidad de datos) o el schema de `data_semantics` en `flows.yaml` | `nexus-extract` P.5 (quién resuelve el objetivo), 2.5 (qué se extrae de una unidad) y el schema; `nexus-entrypoint` 2.2b (la alerta de unidades escritas sin modelar cuenta por `map_linkage.data_unit_ids`) y su bloque de "cuando preguntan por el negocio"; CORE §24.1 (la fila de extract nombra `DATA:`); `nexus-registry` congela `business_logic` sin mirar el tipo de objetivo, así que NO cambia, y hay que decirlo al tocar esto. Aguas arriba, B39: sin `data_units` en el mapa, EXTRACT hace halt, no inventa | es la única vía por la que una tabla llega al registro como reglas (clave, versionado, deduplicación). Antes de 2026-09-02 no existía: el mapa conocía 178 tablas con quién las escribe y flows.yaml solo podía tener flujos de plataforma; el primer compañero que preguntó por los términos del negocio de su almacén recibió 19 flujos de infraestructura y ninguna regla del modelo (F1-13). Medido el mismo día sobre `dwh.dim_anio_vehiculo`: 12 reglas candidatas con `archivo:línea` que resuelven, 2 conflictos reales entre cargas |
| B54 | El **esquema del índice de máquina** (`nexus/indice.contract.md` §2) o la normalización de búsqueda (§3.5, §3.5b) | las TRES copias de la misma verdad: el contrato, `nexus/tools/indice_consulta.py` (`SCHEMA_ESPERADO` y `normaliza()`), y el indexador de NEXUS Desktop (`src-tauri/src/indice/esquema.rs`), más `nexus/tools/tests/fixture_indice.py` que reproduce el DDL. `check_indice.py` cruza las tres primeras; el indexador de la app NO lo ve ningún gate de este repo | el modo de fallo es silencioso: se agrega una columna en el indexador, el contrato queda viejo, y una consulta devuelve vacío sin que nadie sepa por qué. Y si la normalización diverge entre el que indexa y el que consulta, la búsqueda deja de encontrar lo que sí está indexado: medido el 2026-09-02, sin prefijo desde 4 letras «normaliza texto» encontraba `fn_normaliza_texto` y no `normalizar_texto`, que es exactamente el caso que el reuso viene a resolver |
| B55 | **CORE §12.5** (la vía sancionada de reuso) o **NEXUS-INV-001** | `nexus-design` P.3b y la subsección «Entre proyectos» de su plantilla; la fila «Project Isolation» de la tabla de guardarraíles de CORE; la lista de prohibiciones de CORE §18; `framework_invariants.yaml#NEXUS-INV-001` (description y enforced_by); `nexus/indice.contract.md` §1 y §6; la guía del equipo (B43) | es la única excepción que el aislamiento de proyectos ha tenido desde que existe, y se sostiene sobre una distinción fina: el índice es un derivado con ancla, no el repositorio ajeno. Si esa distinción se afloja en uno solo de los seis lugares, la excepción se lee como permiso general para leer `.nexus/` de otros proyectos, que es justo lo que INV-001 previene |
| B56 | Los **nombres de los pasos para personas** (`nexus/tools/bitacora.py#NOMBRES`) o las etapas de `ETAPAS` | la línea de avance que el arranque de sesión imprime, el parte de la corrida de `nexus-prepare`, la vista Corridas de NEXUS Desktop y la columna `corridas.paso` del índice. Y B52, que ya cubre la relación entre `ETAPAS` y CORE §5 | los nombres son la capa de lectura del pipeline: si el parte dice «Flujos» y la app dice «extract», la persona cree que son dos cosas. Nacieron de la primera prueba con alguien del equipo, que no podía decir en qué paso iba (2026-09-02) |
| B57 | La forma de la **Tarjeta de Skill** (CORE §22) o el formato de `.nexus/bitacora.md` | `derivacion.rs` del indexador de la app, que deriva `corridas.hallado`, `.hecho` y `.decision` de las líneas 1 a 3 de la Tarjeta, y §4.4 de `DESIGN_conocimiento-vivo.md` que lo especifica | la Tarjeta es prosa con estructura implícita: nadie declara que la línea 1 es «qué hice». Si cambia el orden, el índice sigue llenando las columnas y su contenido pasa a ser otro, sin error visible |
| B58 | El **routing hacia el indice** (que una sesion consulte en vez de barrer): el texto de `hooks/indice_sessionstart.py#texto()`, la **Regla 0** del template de `CLAUDE.md` en `nexus-prepare` 4.1, y la fila del indice en **CORE §24.1** | los tres dicen lo mismo en tres lugares y los tres tienen que decirlo IGUAL: el hook cubre el arranque de cualquier sesion, la Regla 0 viaja con el repo, y CORE §24.1 es la fuente canonica. Ademas `nexus/indice.contract.md` §6 (consumidores) y el cableado en `settings.json`, que no esta versionado | medido el 2026-09-04 (`EVAL_promesa-de-nexus.md` §9): una version que solo DESCRIBIA la via se ignoro por completo (24 llamadas, cero consultas); la que funciono es una REGLA con disparador y el comando ya armado. Si una de las tres copias vuelve al tono descriptivo, o queda con un placeholder sin sustituir, la sesion deja de consultar y nadie lo nota: el conocimiento sigue ahi, intacto y sin uso |
| B59 | La **clase de cada gate** (`pregunta` / `detencion`): el `gate_class` de las 6 skills del pipeline, la tabla de `nexus-prepare` «Gates: preguntas que se difieren, detenciones que paran», su paso 1.5, y **CORE §22.6** | los cuatro dicen la misma clasificacion. Ademas el cuestionario de cierre (prepare 1.0e) solo tiene sentido si hay preguntas diferidas, y el aviso (1.7) solo si hay detenciones: `app.exe --avisar` en el repo de la app | un gate mal clasificado falla hacia el lado peor en las dos direcciones. Marcado `pregunta` cuando es detencion, el pipeline sigue sobre conocimiento falso y nadie se entera; marcado `detencion` cuando es pregunta, vuelve el defecto que esto arregla: el pipeline se queda esperando y el proyecto nunca llega al final (medido: 168 unidades sin linaje, cero flujos, cero reglas) |
| B60 | La **validacion mecanica de artefactos**: `nexus/tools/validar_artefacto.py` y el bloque «Validacion mecanica del artefacto» de las 5 skills del pipeline (inventory, discover, map, extract, audit) | las 5 skills invocan el MISMO comando antes de su `rename`, con el `--tipo` que le corresponde a cada artefacto. Si se agrega una skill que escribe un artefacto de `.nexus/`, agrega tambien su llamada; si el validador cambia de nombre o de contrato de salida (codigo != 0 = invalido), las 5 quedan mudas a la vez | medido el 2026-09-05 (`EVAL_cobertura-universal.md` C6): el paso «validar» existia como prosa en las 5 skills y ninguna lo ejecutaba. El `inventory.yaml` de crewAI-examples salio con una lista separada de su clave, y el proyecto entero quedo ilegible para el indice sin que ninguna verificacion declarada lo notara. Una validacion que no se ejecuta no valida |
| B61 | Las **formas que el indice acepta por campo**: `nexus/indice.contract.md` §2.2 y las structs de `src-tauri/src/indice/lectura.rs` (`Comando.route`, `Arista`, `Declaracion`, `AristaFk`, `Mapa.data_units`) | la tabla del contrato es la lista cerrada de lo que el lector tolera. Una forma nueva medida en un artefacto real se agrega PRIMERO a la tabla y despues al codigo; si el codigo acepta algo que la tabla no dice, nadie sabe que ya es soportado y el proximo cambio lo rompe | medido el 2026-09-05 (`EVAL_cobertura-universal.md` C1): tres campos distintos, tres proyectos, la misma perdida muda. 878 unidades de datos y todo el grafo de llamadas de Java existian en los artefactos y no llegaban al indice porque el tipo no coincidia. El detector de perdida (parcial y total) avisa cuando aparece la cuarta forma |
| B62 | El **texto de la Regla 0** (disparadores, comandos ofrecidos, orden, aviso de vigencia) | vive SOLO en `nexus/tools/regla_cero.py`; `hooks/indice_sessionstart.py` y la plantilla de CLAUDE.md de `nexus-prepare` (`{REGLA_0_COMANDOS}`) lo llaman. Si cambia lo que el índice puede responder (una tabla nueva en el esquema), cambia `comandos()` ahí y nada más; `test_regla_cero.py` fija las tres salidas y `check_routing.py` falla si alguna copia vuelve a escribir los comandos a mano | medido el 2026-09-05 (VER-react_rw-003): la regla vivía en el hook y en la plantilla; se corrigió el hook (P.2) para ofrecer `--usos` y no `DATA:` sin datos, y el CLAUDE.md de react_rw salió con `--tabla DATA:esquema.tabla` para un frontend sin una sola tabla. Una copia se corrige; dos se desincronizan |
| B43 | Agregas o cambias una **capacidad que el equipo va a usar**: un perfil de stack, una fase de skill, un gate que pregunta, un comando, una seccion de artefacto | `nexus/docs/nexus-overview.html` (la guia del equipo: seccion del tema + fila del catalogo + fecha) **y republicar el artefacto**, que es una copia aparte del archivo local | medido el 2026-08-30: la guia local se actualizo y se dio por entregada; el equipo seguia viendo la version publicada tres dias antes, porque el archivo en disco y el artefacto publicado son **dos verdades distintas** y solo se actualizo una. Actualizar el HTML sin republicar no entrega nada. La guia es la unica puerta por la que alguien que no conoce NEXUS entiende que hace: si queda vieja, la capacidad nueva **no existe** para el equipo |
| B44 | Agregas un archivo o directorio nuevo bajo `nexus/`, `skills/` o `hooks/`, o cambias que se copia al instalar | verificar que el instalador lo lleva (hoy `nexus/` se copia recursivo, pero `health_reports/`, `probe_history/` y `*.bak_*` estan excluidos, y `skills/` filtra por `nexus*`: `atlas/` y `las-4/` existen y **no se instalan**) + el mapa de `nexus/INSTALL.md` §2 | medido el 2026-08-31 sobre una instalacion limpia: el mapa de §2 declaraba "10 archivos de spec" cuando se instalan 215, listaba 3 perfiles cuando son 8, decia 12 hooks cuando son 15, y anunciaba dos skills que el filtro deja fuera. Un mapa de instalacion desactualizado es peor que no tenerlo: se consulta para decidir y responde de una version que ya no existe |
| B42 | NEXUS empieza a escribir en un archivo que **no es solo suyo** (un `CLAUDE.md`, un `.gitignore`, un `.dockerignore`, cualquier config compartida) | el bloque se envuelve en firma `NEXUS:BEGIN id=<id> v=<version> gestiona=<quien>` / `NEXUS:END id=<id>`, con la sintaxis de comentario del formato; el archivo se agrega a `MIXTOS_HOME` o `MIXTOS_REPO` de `nexus/tools/check_firmas.py`; si el formato **no admite comentarios** (JSON), va a `SIN_FIRMA_POSIBLE` y se declara como excepcion, nunca se disimula | medido el 2026-08-31 sobre esta maquina: los cuatro archivos mixtos tenian **apertura sin cierre o ningun marcador**. Sin cierre no se sabe donde termina lo del framework, no se puede desinstalar limpio, y nadie detecta que alguien edito adentro. El `~/.claude/CLAUDE.md` era el peor caso: 7 de 10 reglas hablaban de NEXUS y no habia una sola marca. La firma lleva version a proposito: un bloque escrito por una version vieja es deuda visible, no invisible |

---

## Parte C — Conocimiento (no enforced, pero se hace)

| # | Si… | Haz… |
|---|---|---|
| C1 | Tomas una **decisión de diseño / arreglas un bug / descubres un gotcha** del framework | `mem_save` (engram) + si es durable, línea en `MEMORY.md` |
| C2 | Escribes un **artefacto estructurado** (YAML/JSON) | valida el parse **post-write** (CORE §17) — un artefacto malformado deja a NEXUS no confiable |
| C3 | Agregas **un acoplamiento nuevo** que no está acá | agregalo a este manifiesto (Parte A o B) |

---

## Doctrina — el ciclo de vida de todo mecanismo de NEXUS

Un mecanismo del framework no está terminado cuando funciona. Atraviesa cuatro estados, y
**cada salto revela defectos que el anterior no podía ver**:

**declarado → implementado → instrumentado → auto-diagnosticado.**

*Declarado* es una promesa en prosa; *implementado*, código que existe; *instrumentado*, código
que registra qué hace cuando corre; *auto-diagnosticado*, un check que lee ese registro y
concluye por sí mismo. La distancia entre el primero y el segundo la cubre el gate mecánico
(A1–A8). La distancia entre el segundo y el cuarto es la que el framework ignoró durante meses,
y donde vivieron sus peores defectos: los que nadie podía ver porque nadie miraba.

Tres casos propios, cada uno del salto siguiente:

- **H-02 — implementado no basta.** Un hook se declaró muerto diez semanas leyendo su contador
  congelado. Estaba vivo: salía temprano porque su precondición estaba apagada. El diagnóstico
  se corrigió recién al instrumentarlo — y lo confirmó el instrumento, no una persona.
  *Lección: sin registro, la ausencia de señal se lee como ausencia de mecanismo.*
- **W4 / `resumen()` — una política nueva alcanza a sus consumidores.** Al adoptar rotación
  con rollup, el check seguía leyendo solo el crudo: habría perdido toda la historia en cada
  rotación. *Lección: cambiar una política sin alinear a quienes la consumen deja la coherencia
  a medias, y el hueco aparece recién cuando el caso ocurre.*
- **W4 / ventana — todo detector necesita dimensión tiempo.** El check acusó de fantasmas a
  ocho hooks cuyo evento del harness aún no había ocurrido: la versión automatizada del error
  que existía para impedir. *Lección: "todavía no ocurrió" y "no corre" solo se distinguen con
  una ventana de observación declarada.*

### Qué define el peldaño *auto-diagnosticado*: la terna del lazo cerrado

El último peldaño no lo define la calidad del sensor sino **el lazo que lo rodea**. Un mecanismo
está en *auto-diagnosticado* solo si cumple **las tres, juntas**:

1. **Corre sin humano** — algo lo dispara: un hook, un gate, el parte de guardia. Si depende de
   que alguien se acuerde de invocarlo, no corre.
2. **Su hallazgo muta el veredicto o bloquea** — cambia un exit code, tiñe un check de rojo,
   deniega una edición. Si solo imprime, no decide nada.
3. **Deja rastro** — registra que corrió y qué concluyó. Sin rastro no se puede reconstruir
   después si avisó, y *"¿avisó y nadie leyó?"* deja de ser una pregunta contestable.

**Un sensor que falla cualquiera de las tres está en *instrumentado*, aunque sea correcto.**
Declararlo más arriba es el mismo defecto que la escalera ya nombra, aplicado un peldaño después.

- **W2 — el caso fundador, y el más incómodo: correcto en las tres detecciones, inútil por las
  tres propiedades.** Detectó `lexico_guard` declarado y no cableado, lo dijo textual, y el
  hallazgo murió ahí. No corría solo (`check_wiring` no estaba en pre-commit ni en CI, solo en
  una fase manual de `nexus-health`); su hallazgo era `aviso` y no tocaba el exit code, así que
  el caso cerraba en **VERDE** con el defecto adentro; y no dejaba rastro, porque el check no
  está instrumentado — la pregunta *"¿el aviso salió y no se leyó?"* solo se pudo contestar
  **reproduciendo** el estado desde un backup, nunca consultando un registro. El defecto se
  descubrió construyendo, no midiendo. *Lección: un sensor correcto dentro de un lazo que no se
  cierra produce exactamente el mismo resultado que no tenerlo.*

### Detectar existencia no es detectar operación

La clase que atraviesa casi todos los defectos de arriba, y la más barata de cometer: **se mide
que algo *esté* y se concluye que *funciona*.** Son preguntas distintas, y la primera es siempre
la fácil de responder — por eso se la sustituye sin notarlo.

Dos instancias `[D]`, ambas propias, separadas por meses y en capas distintas:

- **H-02** — un contador *congelado* se leyó como hook **muerto**. El contador existía y se
  consultó correctamente: lo que no se midió fue si el hook llegaba a incrementarlo. Salía
  temprano por su precondición.
- **W4-string** — la *presencia* del texto `"evlog"` en un archivo se leyó como instrumentación
  **viva**. `track_touched.py` importaba evlog, definía `_ev` y nunca lo llamaba.

Son la misma sustitución en los dos sentidos: existencia leída como operación (W4), y ausencia
de señal leída como ausencia de mecanismo (H-02). **Lo que ninguna de las dos midió fue el acto.**

**Regla:** cuando escribas un detector, nombra en una frase qué evento observable prueba la
operación. Si la respuesta es "el símbolo está definido", "el archivo lo menciona" o "el
contador existe", estás detectando existencia.

**El fix de W4 y su escalón intermedio.** El fix completo —AST: buscar una invocación a
`log`/`_ev` alcanzable desde `main`— es más caro que el resto de W4 junto y espera autorización
con gatillo manual. Pero hay un escalón de **una línea** que no exige esa decisión: buscar la
**invocación** (`_ev(` / `log(`) en vez del **import** (`"evlog" in texto`). No prueba
alcanzabilidad —una llamada en código muerto sigue pasando— pero convierte el error de
**sistemático** (todo hook que importe evlog pasa) en **raro** (solo el que llama desde una rama
inalcanzable). El costo decide cuál se toma; la opción queda escrita para que la decisión no
tenga que redescubrirla.

### Los cuatro estados de la instrumentación

"Instrumentado" y "sin instrumentar" no agotan el espacio. Entre los dos viven dos estados que
esta casa produjo, ambos `[D]`, y que **se comportan como "sin instrumentar" mientras se
declaran como "instrumentado"** — la peor combinación posible:

| Estado | Qué pasa | Caso `[D]` |
|---|---|---|
| **sin instrumentar** | no hay llamada a evlog | honesto: W4 lo dice y no acusa |
| **presente-y-muerta** | el emisor está definido y **nunca se invoca** | `track_touched.py`: `_ev` definido, cero llamadas |
| **presente-e-inalcanzable** | la llamada existe, con el outcome bien elegido, pero **su rama no se alcanza** | `proyecto_gate.py` (**corregido**: hoy pasa `root` en sus 8 de 8 call sites y tiene 13 `passed` reales) · `scope_guard.py` (**segunda instancia, 2026-08-26** — ver abajo) |
| **instrumentado (vivo)** | emite, y hay evento que lo prueba | el resto |

**W4 hoy no distingue los cuatro:** colapsa los tres primeros según si el string `"evlog"`
aparece, y a los dos del medio los manda a la rama "instrumentado y sin eventos" — donde se los
acusa de **ENFORCEMENT-FANTASMA**. El diagnóstico no queda impreciso: queda **invertido**, porque
señala el síntoma opuesto a la causa. La tabla existe para que el fix futuro tenga el mapa
entero y no arregle solo la casilla que se vio primero.

#### `scope_guard` — la segunda instancia, y por qué importa más que la primera

`[D]` **La clase estaba nombrada, su caso fundador corregido, y su gemelo intacto.** `skills/nexus-anclaje/hooks/scope_guard.py` comparte con `proyecto_gate.py` el idioma exacto —`out_allow(root=None, motivo=...)` que emite solo `if root`— y quedó sin barrer: de sus 9 call sites, **8 omitían `root`**. Los 5 de contrato activo se corrigieron el 2026-08-26 (verificación de vida: 2 eventos `passed` reales bajo contrato activo). **Siguen sin registrar**: `out_deny` en sus **5 de 5** call sites — el guard que bloquea no puede reportar que bloqueó— y las dos escotillas de reparación de contrato (L121, L148), que son justamente los bypass que más conviene tener registrados.

**El nombre del lado del registro: INSTRUMENTO-CIEGO.** `presente-e-inalcanzable` describe el defecto en el código; *instrumento ciego* describe **cómo se ve desde el log**, que es donde se lo encuentra: una serie larga de evaluaciones con cero actividad. Son la misma familia vista desde dos lados, y hace falta el segundo porque **el cero de un instrumento ciego es indistinguible del cero de un guard muerto** — y la acción natural ante un guard muerto (apagarlo) es la peor posible si estaba funcionando. La auditoría de uso del 2026-08-26 lo reportó como *"1,489 evaluaciones · 0 actuó · 0% utilidad"*: no era una afirmación sobre el guard, era una lectura de su logger.

**La lección no es sobre `out_allow`, es sobre el barrido.** Una clase de defecto nombrada con su caso fundador arreglado **no está cerrada hasta que se barrió la familia**. El fix se detuvo en el archivo donde se descubrió, y el gemelo siguió mintiendo cuatro meses. Es exactamente lo que `nexus-explorar` existe para impedir — *el testimonio localiza, jamás delimita*— aplicado a un defecto del framework en vez de a uno de producto.

**Regla:** ningún parte declara *"instrumentado"* sin **evento vivo que lo respalde**. Es la
misma verificación-de-vida que ya se aplica a los hooks cableados —*cableado ≠ vivo*, la escalera
no se sube por haber corrido el instalador— aplicada un nivel más abajo: **código presente ≠
código que corre**. Sin un evento en el log, "instrumentado" es una lectura del fuente, no una
medición.

### Todo detector declara el universo que cubre — y el que no

> **Texto canónico de la familia** (adoptado 2026-08-27). Hay dos maneras de que un sensor
> del framework mienta, y **son familias distintas que piden acciones opuestas**:
> 
> **INSTRUMENTO-CIEGO** *(equivalente en el código: `presente-e-inalcanzable`)* — **no puede
> reportar, y calla.** Su cero es del registro, no del comportamiento.
> 
> **UNIVERSO-EQUIVOCADO** — **reporta bien sobre el universo equivocado, y afirma.**
> 
> **La segunda es peor, y esa es toda la doctrina: una afirmación cierra la investigación que
> un silencio habría abierto.** Ante un silencio uno sospecha; ante un `[D]` con su comando
> citado y su salida pegada, uno cierra el caso. Por eso el detector ciego cuesta tiempo y el
> detector de universo equivocado cuesta decisiones.

**Cinco instancias `[D]`, todas propias, en cinco capas distintas.** No es anecdota: es el modo de fallo mas repetido del framework, y el mas barato de cometer porque **produce un resultado con toda la papeleria en regla** — comando citado, salida pegada, conclusion derivada.

| # | Detector | Universo que creia cubrir | El que cubria de verdad | Que produjo |
|---|---|---|---|---|
| 1 | `grep -rn "adv" registry_of_projects.yaml` | ¿a que repo apunta el proyecto adv? | las lineas que contienen la cadena `adv` | un hallazgo `[D]` de severidad **alta**, falso, commiteado y pusheado. La linea que lo refutaba (`repo_root: .../asistente-voz`) no contiene `adv` |
| 2 | `check_wiring` W4, version por string | ¿este hook esta instrumentado? | si el texto `"evlog"` aparece en el archivo | `track_touched.py` declarado instrumentado: importaba evlog, definia `_ev` y **nunca lo llamaba** |
| 3 | barrido de referencias a skills retiradas | ¿quien nombra a `nexus-impact`? | las menciones **con** el prefijo `nexus-` | la fila **B1 de este mismo archivo** quedo mandando a sincronizar dos skills retiradas, porque las nombra `impact, trace` |
| 4 | `gen_skill_diagram.signature()` | ¿el diagrama esta al dia? | los `SKILL.md`, no `skills.yaml` | cambiar el `estado` de una skill no movia la firma: `--check` respondia **CURRENT** sobre un diagrama que ya mentia |
| 5 | discriminador «¿la sesion edito codigo?» (USO-009) | ¿esta sesion edito? | las sesiones **posteriores** al cableado del hook, que fue en fechas distintas por campo | reporto «no edito» sobre las 2 sesiones mas largas del corpus. La respuesta correcta era `indeterminado`. **Cometida y cazada el mismo dia en que se escribio esta regla**, por la regla misma |

La regla ya estaba enunciada para el caso 1 (`GREP-DE-LA-CADENA-EQUIVOCADA-PRODUCE-D-FALSO` en el ledger): *la salida de un comando solo delimita si el comando cubre el universo de la pregunta*. Los otros tres muestran que no es una regla sobre `grep`: es sobre **detectores**.

> **Regla de diseno.** Todo detector —check, gate, firma de staleness, barrido, consulta que sostenga un `[D]`— **declara en su docstring cual es el universo que su entrada cubre y cual queda fuera**. Dos frases: *"cubre X"* y *"NO cubre Y"*. Sin la segunda no vale: un detector que solo declara lo que ve invita a leer su silencio como ausencia.

**Precedente, anterior a la regla:** `check_lexico.py` ya declaraba su no-cubierto en el docstring (*HONESTIDAD DE GARANTIA — QUE NO VERIFICA*). Era el único check del framework que lo hacía, y sirve de molde.

**Y la mejor evidencia de que la regla hace falta es la instancia 5:** se escribió esta sección y, diez minutos después, un discriminador nuevo la violó en el mismo trabajo. No se corrigió por revisión ni por suerte: se corrigió porque **la regla obligó a preguntar qué universo cubría**, y la respuesta fue «solo las sesiones posteriores al cableado». Una regla que caza a su propio autor el día que se escribe está validada.

### Las tres reglas de construcción de un guard

Salieron de construir `parte_bug_guard` (2026-08-24) y aplican a **todo** guard posterior. Se
escriben aquí para que no haya que redescubrirlas una por una, que es como se descubrieron.

**1 · El evento se elige por el destino final, no por la primera versión.**
Un guard que hoy avisa y mañana bloqueará se cablea **desde el inicio** en el evento donde va a
bloquear (`PreToolUse` para una edición). Nacer en `PostToolUse` «porque hoy solo avisa» obliga
a **migrar de evento** al promoverlo — y esa migración es exactamente la que deja entradas
huérfanas en `settings.json`, el bug **B16** que W3 tuvo que aprender a cazar. El costo de
elegir bien es cero; el de elegir cómodo se paga en una migración con residuos.

**2 · Enforcement solo con daño documentado.**
Una exigencia nueva se agrega cuando hay evidencia de que su ausencia **dolió**, nunca por
simetría ni por completitud. Caso fundador: de las cuatro puertas, **solo `roto` tiene
exigencia**; `construir`, `entender` y `revisar` quedaron **declaradas vacías**. Dar a las tres
un guard «para que estén parejas» sería fricción sin causa — y la fricción sin causa es cómo se
desactivan los guards que sí importan, incluido el que sí tenía razón. Una casilla vacía
declarada es información; una llena sin motivo es deuda.

**3 · El sensor y la alarma son cosas distintas.**
El **evento** se emite siempre —es la medición, y de ella sale la evidencia que decidirá la
promoción—; el **texto** se muestra con parsimonia (una vez por tarea, sellado contra la
identidad de la tarea). Confundirlos rompe el instrumento en cualquiera de las dos direcciones:
silenciar el evento para no molestar deja al guard sin datos para justificarse, y repetir el
texto en cada operación lo vuelve ruido — y «ignorado por ruidoso» **contamina justamente la
evidencia que estaba juntando**, porque un aviso desatendido por fatiga se cuenta igual que uno
desatendido por desacuerdo.

**Regla operativa:** al agregar un mecanismo, pregunta en qué estado lo estás dejando. Dejarlo
en *implementado* es legítimo si se declara; creer que está en *auto-diagnosticado* cuando está
en *implementado* es cómo se llega a un enforcement que se cree activo y no corre. Para el último
peldaño, la pregunta no es *"¿el sensor acierta?"* sino **las tres de la terna** — y basta que
falle una para que el mecanismo esté un peldaño más abajo de donde se lo cree.

---

## Árbol rápido — "¿qué toqué?"

- **Versión de CORE** → A1 (todas las skills).
- **Una skill nueva/borrada** → A2, A3, A6 + B6/B7 (contrato/Tarjeta o companion). Si rutea: A4.
- **Solo el contenido de una skill** (sin versión/catálogo/routing) → normalmente **nada más** (verifica B1 si cambiaste su output).
- **Un hook** → B2, B3; si lo agregas al `WIRING` → B47; si tocas el interprete → B48.
- **El motor de instalacion o algo que se instale** → B46; una skill nueva → B49; un archivo en la raiz → B50; los instaladores → B51.
- **Las etapas del pipeline o la Tarjeta** → B52.
- **Un artefacto nuevo de `.nexus/` o el validador** → B60; **una forma nueva de un campo que el indice lee** → B61.
- **Routing / template de proyecto** → A4, B4.
- **La Regla 0** (qué comandos ofrece, en qué orden, con qué disparadores) → B62 (una sola fuente: `regla_cero.py`).
- **Un schema/contract** → A5, B1, B8.
- **Un perfil de stack** (archivo, schema o regla de selección) → B37; si tocas v3 (estado/linaje) → B39; si la skill cambia estados de proyecto → B38.
- **Cualquier edición** → A7, A8 siempre.
