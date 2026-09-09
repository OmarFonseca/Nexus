# Promoción de reglas de comportamiento a hooks (item 4 de la cadena §6)

Una regla de comportamiento en prosa se cumple ~70%; un hook determinista, ~100%. Este
documento es el **registro vivo + procedimiento** para decidir cuándo y cómo una regla deja
de ser "confianza" y pasa a "enforcement".

**Criterio (fuente única): `NEXUS-poe.md` §5** — una regla violada **≥2 veces** (misma o
distintas sesiones) es candidata a hook. No se re-enuncia acá.

> **Límite honesto (Regla Cero):** el conteo de violaciones es **juicio humano**, no está
> automatizado. Detectar de forma confiable "esta regla se violó 2 veces entre sesiones"
> requeriría un clasificador de intención sobre transcripts que sería flaky — y un detector
> flaky que promueve o no promueve al azar es peor que este registro manual. El architect (o
> Claude, al notar el patrón) tacha la violación acá; al llegar a 2, se ejecuta el procedimiento.

---

## Procedimiento de promoción (patrón probado — gate PROYECTO.md, sesión 2026-07-08)

1. **Script** en `~/.claude/hooks/<nombre>.py` — fail-safe (excepción → exit 0 sin salida,
   nunca entorpece la sesión) y, si bloquea, **fail-open ante la duda** (un guard con muchos
   falsos-positivos se desactiva por frustración = 0% de confianza).
2. **Batería de pruebas** en scratchpad — casos deny + allow + robustez (stdin inválido,
   artefacto ausente/ilegible). No se cablea hasta 100% verde. Las pruebas atrapan los bugs
   reales (ej.: `"" in "-=<"` da True; regex sin `\s+`).
3. **Cablear** vía el WIRING de `hooks/install/install.py` (no editar `settings.json` a mano:
   es local/gitignored; el instalador se versiona y es idempotente/no-destructivo).
4. **Re-correr el instalador** y verificar idempotencia (correr 2× no duplica) + preservación
   de hooks ajenos.
5. **Prueba viva** end-to-end con JSON real por stdin (deny/allow/no-brick).
6. **Documentar**: mover la regla de "prosa" a "hook" en el registro de abajo + nota en el
   protocolo de origen.

---

## Registro de reglas de comportamiento

### Ya promovidas a hook (enforced)

| Regla | Hook | Evento | Origen |
|---|---|---|---|
| NEXUS antes que el código en proyectos `.nexus/` | `knowledge_first.py` | UserPromptSubmit | CORE §24 |
| No editar fuera del scope de la tarea activa | `scope_guard.py` (nexus-anclaje) | PreToolUse | nexus-anclaje |
| No escribir código de producto sin `PROYECTO.md` aprobado | `proyecto_gate.py` | PreToolUse (Edit/Write + Bash) | CICLO §6.3 |
| Inyectar P6 del charter al abrir sesión | `proyecto_sessionstart.py` | SessionStart | CICLO §6.2 |
| Cargar el núcleo operacional + avisar si el mapa está viejo | `nexus_map_sessionstart.py` | SessionStart | `operational_map.contract.md` §12b/§14 |
| Cerrar el POE: apagar contratos + avisar handoff viejo | `poe_close.py` | SessionEnd | `NEXUS-poe.md` §C |
| Forma del mensaje de commit: asunto ≤72 + sin viñetas en cuerpo (SOLO forma) | `commit-msg` → `check_commit_msg.py` | git commit-msg (via `core.hooksPath=hooks`) | `~/.claude/CLAUDE.md` |

### Candidatas en prosa (aún NO hook — vigiladas)

| Regla | Protocolo | Violaciones | ¿Por qué aún no? |
|---|---|---|---|
| Plan Vivo: plan visible en archivo, estados, cierre explícito | `~/.claude/CLAUDE.md` | 0 | difícil de hacer cumplir por hook (juicio sobre "hubo plan"); revisar si reincide |
| Reproducir el síntoma antes de diagnosticar: parte-bug con `reproduccion` (CORE §2.10 cl. 4) | `parte_bug_guard` (avisa) + `check_procedencia` (bloquea el parte) | 1 — 2026-09-09: análisis del bug de Jira sin abrir la puerta «roto»; 6 medidas reales, turno nunca corrido, propuesta falsa | el guard sólo actúa con contrato activo y puerta «roto»; la violación fue no abrir la puerta. Al segundo ignorado-y-dolido: bloquear la propuesta sin parte-bug |
| Regla Cero: registrar OQ ante incógnita, no adivinar | `NEXUS-regla-cero.md` | 0 | requiere detectar "decisión bajo incógnita" — no mecanizable hoy |
| Aprobar `PROYECTO.md` para construcción nueva (arranque) | CICLO §6.1 | 0 | el *código* ya lo frena `proyecto_gate`; la *disciplina de arranque* es prosa |
| Ambiente es configuración: no ramas env/*, no condicionales de ambiente en lógica | CORE §2.7 | 0 | mecanizable como PreToolUse (leak guard: detectar condicional/endpoint de ambiente en el diff de Edit/Write sobre rutas de negocio); promover al reincidir o cuando un proyecto activo lo adopte formalmente |
| Comentarios en código: prueba de borrado, por qué nunca qué, densidad del diff ≤ la del archivo | `~/.claude/CLAUDE.md` | 0 | **no mecanizable** — el criterio es si el comentario aporta un *porqué*, y eso exige leerlo contra el código. Un contador de densidad sin lectura semántica castigaría el comentario justificado en código denso y dejaría pasar tres paráfrasis dentro del presupuesto |
| Mensajes de commit: dividir por diff, cuerpo por defecto ninguno, imperativo | `~/.claude/CLAUDE.md` | 2 | la parte de FORMA (≤72 + sin viñetas) se promovió a hook al llegar a 2 violaciones (2026-08-15, procedimiento completo). Lo que queda acá es lo NO mecanizable por diseño: partición del diff, cuerpo-solo-si-decisión, imperativo. Alcance del hook: este repo y todo clon con `install-hooks` activado (B14: versionado ≠ activo); otros repos siguen en prosa |
| Notebooks: restart & run all antes de commitear, sin celdas `# scratch`, sin reordenar | `~/.claude/CLAUDE.md` | 0 | **parcialmente mecanizable** — ver la nota de notebooks; el hook NO se escribe todavía (§5 pide ≥2 violaciones y la regla acaba de nacer) |
| Toda operación git que modifica historial o índice se verifica por su EFECTO OBSERVADO (log/stat/hash posterior), no por su exit code aparente | sesión 2026-08-15 · `~/.claude/CLAUDE.md` (REGLA: GIT SOBRE UN ÁRBOL QUE NO ES SOLO TUYO) | 2 | **promovible: llegó a 2 el 2026-09-08**, las dos en la misma sesión y con la misma raíz. (1) Se leyeron 20 líneas de la salida de un pre-commit y se declaró fallido un commit que SÍ se había hecho — bastaba `git log -1`. (2) Un `git stash push -- <paths>` no creó stash y nadie miró `git stash list`; el `pop` siguiente aplicó el stash de OTRA persona: 13 archivos en conflicto y 10 con auto-merge silencioso, que no aparecen en `--diff-filter=U` y por eso sobrevivieron a la primera recuperación. Lo mecanizable no es «verificar el efecto» en general, sino el caso concreto: un guard PreToolUse que exija `git stash list` antes de un `pop`, o que lo bloquee cuando hay stashes previos que el agente no creó |
| Verificar presencia de TEXTO EN PROSA exige colapsar saltos de línea; grep línea a línea da falsos negativos sistemáticos | sesión 2026-08-15 | 0 | **mecanizable trivialmente** (normalizar `\s+`→espacio antes de buscar) pero es técnica de verificación, no regla gateada. Evidencia datada: 2 falsos ausentes el 2026-08-15 — las frases "nunca se reintenta variando el mensaje" (nexus-fix) y "bug del resolver, no regla" (nexus-correct) existían pero partidas por el wrap del párrafo; sin re-verificar colapsando, se habría "corregido" texto correcto, introduciendo el defecto que la regla previene. **El VERIFICADOR también falla, no solo el ejecutor** |
| Exploración: tareas L2/L3 exigen parte de exploración ANTES de editar; L3 además aprobación del architect del alcance | `nexus/GUIA-EXPLORACION.md` | 0 | en F-A es prosa A PROPÓSITO (despliegue en sombra, 5 tareas por instrucción). El gate F-B (territorio no testimoniado en ≥2 de 5, medido en `docs/nexus/metricas-exploracion.yaml`) decide el cableado — y NO son hooks nuevos: es conectar `alcance.toco` → `scope_in` de nexus-anclaje (scope_guard/track_touched ya cableados). Dos capas de scope enforcement serían B10 |

| Validar antes de diseñar: demostrar cómo funciona hoy el mecanismo y por qué no alcanza, antes de proponer | CORE §2.9 (`nexus-design` P.3.1) | 1 | **parcialmente mecanizable**: que el DESIGN traiga la sección `## Camino actual` es verificable (`validar_artefacto.py`); que el camino esté DEMOSTRADO —y no rellenado con una afirmación por ausencia— exige leer la evidencia contra el código. Instancia registrada: `DESIGN-20260908-001` (asistente-voz, 2026-09-08) llegó a revisión con un frente demostrado por repro ejecutado y el otro afirmado por grep negativo; los cuatro huecos que encontró la revisión salieron todos de esa mitad. El gate de skill se escribió el mismo día — el contador arranca acá |

### Precondiciones del manifiesto (`nexus/skills.yaml`) — vigiladas desde F-M3, 2026-08-18

Las 11 precondiciones que hoy **avisan pero no bloquean**. Entran acá porque F-M3 midió el
problema de fondo: no estaban en ninguna tabla de conteo, así que su contador no podía subir
nunca y el gate de promoción (`>=2 violaciones`) era **insatisfacible por construcción**.
Registrarlas es lo que habilita cualquier endurecimiento futuro.

Qué cuenta como violación acá: el aviso se emitió, se siguió igual, **y eso costó algo**
(análisis sobre conocimiento stale, fix anclado en una BR desactualizada, re-trabajo). Un
aviso ignorado sin consecuencia NO suma — si nunca duele, la respuesta correcta es bajar el
aviso, no subirlo a bloqueo.

| Precondición (skill ← artefacto) | Qué avisa hoy | Violaciones | Nota |
|---|---|---|---|
| fix · correct · validate ← `drift` | `sentinel_freshness > 48h`: se analiza sobre conocimiento que puede estar stale | 0 | **la más repetida (3 skills)** — la candidata más fuerte si acumula evidencia. Ojo: `nexus_map_sessionstart` ya avisa de mapa viejo al abrir sesión, así que el architect recibe la señal dos veces antes de que duela |
| validate ← `audit` | sin índice de audit se omite contexto de riesgo | 0 | degradación silenciosa, no error |
| sentinel ← `registry` | skip silencioso de la invalidación de BRs | 0 | el "silencioso" es lo preocupante: nadie se entera de lo que no se revisó |
| entrypoint ← `state` | sin `.nexus/` muestra welcome | 0 | correcto que no bloquee: es la puerta de entrada |
| testing ← `diff_o_cambio_reciente` | pregunta si ejecutar igual | 0 | ya pregunta — subirlo a bloqueo agregaría fricción sin evidencia |
| rule-validator ← `registry` | sin registry no detecta conflicto con lo canónico | 0 | opcional por diseño en greenfield |
| impact ← `registry` | el blast radius sale sin enriquecer | 0 | degradación de calidad, no de corrección |
| explorar ← `.nexus/` | frontera declarada, **sin gate** (H-10) | 0 | desde 2026-08-18 la skill lo detecta y lo declara (aviso), ya no es solo prosa |
| atlas ← ausencia de `.nexus/` | frontera declarada, **sin gate** (H-10) | 0 | idem — puede correr sobre un repo NEXUS-activo; ahora avisa antes de hacerlo |

**Por qué ninguna se promovió en F-M3:** cero evidencia documentada, y la spec exige `>=2`
instancias en que el aviso se ignoró **y dolió**. Promover a ciegas contradiría el propio
principio que este archivo defiende — un guard con falsos positivos se desactiva por
frustración, y eso deja 0% de enforcement en vez del 70% que da la prosa.

> **Nota obligatoria — por qué el hook `commit-msg` NO cierra la regla de commits.**
> Un hook `commit-msg` puede validar **forma**: asunto ≤72, imperativo, ausencia de viñetas en
> el cuerpo. **No puede** validar "si el cuerpo enumera, eran varios commits": si el hook
> rechaza viñetas, el agente reescribe el mensaje en prosa para pasar el check en vez de dividir
> el commit. Eso convierte una regla **estructural** en **cosmética**, y encima disimula el
> commit gigante detrás de un mensaje limpio — peor que no tener hook, porque el gate verde
> certifica lo contrario de lo que la regla quería. **Solo mecanizar la parte de forma**; la
> partición del cambio se queda en prosa a propósito.
>
> **Además, "imperativo" tampoco es validable en español.** En verbos de primera conjugación el
> imperativo de tú y la 3.ª persona del indicativo son homógrafos (`agrega`, `cierra`, `corrige`),
> así que ningún hook puede distinguirlos. **La parte mecanizable de la regla de commits se
> reduce a tope de 72 y ausencia de viñetas. Nada más.**
>
> **Evidencia a favor de dejar la partición en prosa (2026-08-10):** ante un caso real (fix +
> cableado acoplados), el criterio "¿el fix aislado cambia algún comportamiento observable?"
> resolvió la partición correctamente sin hook. Un commit-msg no habría tenido acceso a esa
> información.

> **Nota de notebooks — qué se puede mecanizar y qué NO.**
> **Sí, sin matices:** celdas `# scratch` residuales (leer la primera línea de cada celda de
> código) y outputs presentes cuando el repo no los versiona. Exactos, sin falsos positivos.
> **NO: el orden de ejecución.** El check obvio —`execution_count` secuencial desde 1— se probó
> contra dos notebooks construidos a propósito (2026-08-10) y **dejó pasar los dos**:
> (1) se anula con el propio paso "limpia outputs" de la regla, porque `nbstripout` pone
> `execution_count: null`, la lista queda vacía y la comparación es trivialmente verdadera —
> o sea, es un no-op en todo repo que limpie outputs, y solo actúa donde la regla dice NO
> limpiar; (2) valida que los contadores sean consistentes con un run limpio, no que el run
> haya funcionado: un notebook con todas las celdas reventadas pasa. Mismo modo de falla que la
> nota de commits — un gate verde que certifica otra cosa y encima tranquiliza.
> **`restart & run all` NO va a pre-commit.** Cuesta segundos o minutos por commit; por el paso 1
> del procedimiento, un guard que frustra se desactiva y desactivado es 0% de confianza. Además
> rompe la regla estructural: si commitear cuesta un minuto, se agrupan cambios para no pagarlo.
> Queda como paso manual (ya está en la prosa) y, si algún día hay CI, ahí.
> **`nbstripout` se cablea por repo** (`.gitconfig`/`.gitattributes`), nunca global: destruiría
> los notebooks de reporte cuyos outputs son el entregable.

**Prescripciones de conversación se verifican por EJECUCIÓN antes de aplicarse (2026-08-15,
2 casos en 2 gates):** (1) REQ-NEXUS-BUGS prescribía versionar dentro de `.nexus/` — contradecía
la regla de ignore; (2) la mitigación del seed prescribía negación en `.gitignore` — no mitigaba
(la negación sin commit ni protege y hasta expone más: `clean -fd` alcanza lo no-trackeado).
Ambas las cazó la ejecución, no la lectura. NO es regla nueva — es **B2** (*"re-verifica el plan
contra el código real antes de construir; el plan informa, el código manda"*) + **R-01** (*"toda
afirmación cita evidencia"*) aplicadas a un origen más: una prescripción venida de conversación
tiene el mismo estatus epistémico que un plan — hipótesis hasta ejecutarse, sin importar de quién
venga.

**Patrón recurrente (2026-08-10 → 2026-08-15, 7 ocurrencias):** una regla o documento nuevo se
auto-otorga excepción sobre otra regla desde su propio texto. La excepción va SIEMPRE declarada
en la regla restringida. Verificar esto es parte de agregar cualquier regla a `CLAUDE.md`.

La **7.ª** cambió de naturaleza: la 6.ª fue la instancia (REQ-NEXUS-BUGS proponía `.nexus/bugs/`
"versionado en el repo", contradiciendo REGLA: IGNORAR .nexus/) y la 7.ª es su **familia** — el
patrón detectado en una instancia y propagado: `captures/`, `designs/`, `builds/`, `fix_log`,
`validation.yaml`, `OPEN_QUESTIONS.md` y el seed del bootstrap ya vivían en `.nexus/` siendo
conocimiento NO derivable del código, borrable con `git clean -xfd` sin señal. Resolución del
architect: reubicar (`docs/`) en vez de exceptuar — la opción que DISUELVE la excepción deja la
regla intacta. Criterio único: "¿se regenera corriendo una skill sobre el código actual?" — sí =
cache en `.nexus/` · no y es conocimiento = versionado fuera · no pero es efímero de sesión =
`.nexus/` con pérdida declarada. Migración de los existentes: REQ aparte (toca 8 contratos).

**Revisión forzada:** cada 20 sesiones se revisa esta tabla completa aunque nadie haya anotado
violaciones. Una candidata con 0 tras dos revisiones forzadas consecutivas se reclasifica: o la
regla se cumple sola (bajar de vigilancia) o nadie está mirando (arreglar el conteo, no la regla).

> **Excepción consciente al criterio §5 (2026-08-11) — `poe_close.py`.**
> `NEXUS-poe §5` pide **≥2 violaciones** antes de promover. El cierre del POE se promovió con
> **0 registradas**, por decisión explícita del architect. Se anota acá porque un criterio que se
> saltea sin dejar rastro deja de significar algo — y es el mismo criterio que se invocó dos días
> antes para NO escribir el hook de notebooks. Fundamento del architect: el ritual se cumplió dos
> veces en la sesión y solo porque lo pidió a mano, y sus dos partes son mecánicas (apagar
> contratos, comparar mtime del handoff contra el último commit). Alcance deliberadamente
> reducido: el hook **no** escribe el handoff ni el resumen — solo apaga y avisa.

**Violaciones registradas — regla de mensajes de commit (`~/.claude/CLAUDE.md`):**

1. **2026-08-10** — asunto de 74 caracteres (`declara la excepcion de scratch en COMENTARIOS EN
   CODIGO`), 2 por encima del tope. Causa: en la tanda anterior se midió cada asunto antes de
   commitear y en esta no. El commit se enmendó (`506edba` → `93fb959`, no estaba empujado) y la
   violación se deja anotada: enmendar el historial no borra el dato. **A la 2.ª, procedimiento
   de promoción** — el tope de 72 es aritmético, sin juicio, y un `commit-msg` lo cierra entero.
2. **2026-08-15** — asunto de 73 caracteres. Agravante: el largo se MIDIÓ e IMPRIMIÓ (73) en el
   mismo comando y el commit se ejecutó igual — medir sin gatear no protege nada. Enmendado
   (`63f4c3b` → `8e942a9`, no empujado). **Umbral alcanzado (2/2): el procedimiento de promoción
   queda DEBIDO** para la parte de forma (tope 72 + sin viñetas en el cuerpo — solo eso, ver la
   nota obligatoria de arriba). Pendiente de ejecutar con gate del architect.

**Violaciones que motivaron `nexus_map_sessionstart.py` (ADV, `asistente-voz`):**

1. **2026-05-20 → 2026-08-08** — `operational_map.yaml` con `repo_hash_at_update: '<git-head>'`
   sin resolver durante ~3 meses. Neutralizó el gate P.3 de EXTRACT (falló ABIERTO) y nadie
   lo detectó hasta una revisión manual.
2. **2026-07-21 → 2026-08-08** — `re_map` pendiente en `REC-20260720-001` mientras se
   acumulaban 5 reconciliaciones abiertas y 71 commits. El mapa declaraba 55 comandos cuando
   las hojas ejecutables reales eran 143; el error se propagó a decisiones de análisis.

**Hallazgo del paso 4 del procedimiento (2026-08-08):** cablear un SEGUNDO script en un evento ya usado destapó un bug del instalador — la purga por idempotencia corría dentro del bucle de `WIRING`, así que la última fila de un mismo evento borraba las anteriores. `proyecto_sessionstart.py` desapareció de `settings.json` en la primera corrida. Arreglado: la purga es por evento y ocurre una sola vez, antes de anexar. Lo cazó exactamente el paso que existe para eso.

*Última revisión: 2026-08-10. Al registrar una violación, suma 1 y data; al llegar a 2, corre el procedimiento.*
