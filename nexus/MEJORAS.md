# NEXUS: registro de mejoras y su estado

Control de las mejoras abiertas por los **tres frentes** que la presentación al equipo del
2026-08-28 dejó planteados. Una fila por mejora, con lo que la justifica **medido**, su estado y
qué la dispara. El detalle técnico vive en el ledger (`audit_ledger.yaml`) y en los `EVAL_*`; acá
está el control.

**Estados**: `terminado` · `listo, sin probar` · `en curso` · `pendiente` · `bloqueado` ·
`descartado`. Una mejora no pasa a `terminado` sin una corrida que la mida.

Última actualización: 2026-08-31.

---

## Frente 1 — NEXUS sobre un data warehouse

**Estado del frente: TERMINADO, pendiente de la prueba con el equipo (lunes 31 de agosto).**

Lo construido está medido sobre tres almacenes reales: el del equipo, WideWorldImporters
(T-SQL + SSIS) y cal-itp/data-infra (dbt + BigQuery + Airflow, 2008 archivos). Detalle en
`EVAL_cobertura-de-stacks.md` y en `USO-012` / `USO-013` del ledger.

| id | Mejora | Estado | Evidencia |
|---|---|---|---|
| F1-01 | Detección de manifiestos en sub-roots | terminado | 17 manifiestos en cal-itp; sin esto `warehouse/` y `airflow/` no se veían |
| F1-02 | Composición de perfiles: un primario más aditivos | terminado | 4 perfiles conviviendo en cal-itp sin pisarse |
| F1-03 | Perfiles `python` (base) y `python-airflow` (aditivo) | terminado | los 4 proyectos locales sin framework web salen de `unknown_stack` |
| F1-04 | Schema v3: `state_rules`, `lineage_rules`, `template_rules`, dialecto | terminado | 611 modelos y 924 aristas con `rule_id` y `archivo:línea` |
| F1-05 | Perfiles `sql` (base) y `dbt` (aditivo) | terminado | dbt da linaje EXPLICITO; SQL cubre 5 dialectos |
| F1-06 | `data_units` y `storage_locations` en el contrato del mapa | terminado | 817 unidades; 205 rutas separadas de 13 fuentes reales |
| F1-07 | Airflow declarativo: tablas y DAGs declarados en YAML | terminado | 206 tablas antes invisibles; 15 DAGs por `METADATA.yml` |
| F1-08 | Dialecto: el motor declarado gana a las marcas | terminado | 72% sin resolver y 16% falso Snowflake a **100% BigQuery** |
| F1-09 | Declarador de familias sin perfil | terminado | 8 notebooks exactos en cal-itp, cero falsos positivos en 3 repos |
| F1-10 | Contrato de la pausa (CORE §22.5) | terminado | de 2 de 7 pausas contestables a 5 de 6 |
| F1-11 | El override de MAP vale en EXTRACT, y el gate sin `0/0` | terminado | el pipeline dejó de morir en el paso 4 de 6 |
| F1-12 | `file_owner_rules`: dueño de una plantilla sin `CREATE` | terminado | 182 de 185 lecturas sin actor era el hueco de "quién consume esto" |
| **F1-13** | **Prueba con el compañero sobre su almacén** | **listo, sin probar** | **es el lunes 31; todo lo anterior se valida ahí** |

### Lo que el frente 1 dejó abierto

| id | Mejora | Estado | Qué la dispara |
|---|---|---|---|
| F1-A | **Linaje a nivel columna** | pendiente | El equipo YA lo tiene: su extractor declara origen y transformación para 13 de 14 columnas de `hec_emergencia`. NEXUS da tabla. Mientras dé menos granularidad que la herramienta que ya usan, la pregunta razonable es para qué lo usan |
| F1-B | **La verdad fuera del repo** (esquema desplegado) | pendiente | 36 de 103 tablas destino no tienen DDL en el repo. El volcado fechado del extractor es el ancla y no se usa |
| F1-C | **Actualización incremental** | pendiente | Cada corrida re-inventaría todo (25 a 30 min). Un almacén cambia a diario y nadie lo corre cada mañana |
| F1-D | **Convenciones por idioma y por casa** | pendiente | Medido: `valid_from`/`is_current` = 0 archivos; `fec_inicio` = 656, `ind_activo` = 805, `fec_auditoria` = 940. Los marcadores en español funcionan por suerte, no por diseño |
| F1-E | **Clasificación de datos sensibles** | pendiente | Teléfono en 70 archivos, correo en 32, coordenadas en 94. NEXUS cuenta credenciales, no clasifica columnas personales |
| F1-F | **Linaje de salida** | pendiente | Sabemos qué alimenta una tabla; no a dónde va el dato al salir (reportes, APIs, exportaciones) |
| F1-G | **Propiedad y frescura** | pendiente | Quién es dueño de cada tabla y cada cuánto debe actualizarse. `CODEOWNERS` y los `schedule` ya están en el repo |
| F1-H | **Enum de unidad de estado** (pieza 3) | bloqueado | Sin `kind: state`, SENTINEL no invalida una tabla cuando cambia su DDL. Exige bump de CORE y re-estampar 27 skills. Costo en `.nexus/_costo-pieza-3.md`. **Antes va P.8** |
| F1-I | **Seeds de dbt sin regla** | pendiente | 25 aristas `ref()` cuelgan porque apuntan a `seeds/*.csv` |
| F1-K | **Escritores que el mapa no ve**: `UPDATE alias … FROM tabla` y plantillas fuera del alcance de 4b.2 | pendiente | Medido al extraer `dim_anio_vehiculo`: la plantilla de Guanajuato v1 escribe la tabla (líneas 70 y 83) y `written_by` no la lista, aunque el mapa la tiene como `FILE:`. O la lineage_rule de UPDATE no reconoce la forma con alias de T-SQL, o el archivo quedó fuera de los 754 en scope. EXTRACT lo declara en `_anti_omission.map_gap`; cerrar exige medir cuál de las dos causas es |
| F1-J | **`structural_units` desacoplado** | pendiente | El refinamiento de DISCOVER no aterriza en `inventory.yaml`: su contrato no lo declara en `produces`, y es el denominador de la cobertura |
| F1-13 | **EXTRACT no extrae la semántica del dato: SCD, deduplicación, claves, convención cve/id** | **construido y medido (2026-09-02)**: EXTRACT acepta `DATA:<unidad>` (skeleton = `declared_in` + `written_by` del mapa), extrae `data_semantics` y reglas con `archivo:línea`; ENTRYPOINT alerta `168 unidades de datos escritas · 1 modelada` y nombra los dos caminos; CORE §24.1 gana la fila de la regla que no vive en el código. Banco sobre `dwh.dim_anio_vehiculo`: 12 reglas candidatas, 0 fallas de evidencia, y dos hallazgos que valen la prueba con Berenice: la carga saimon sobreescribe la historia que las otras dos conservan, y el DDL declara una clave distinta a la que usan las cargas. Falta: promover y congelar (REGISTRY no cambia), y correrlo con ella sobre su máquina | Primer caso real de uso ajeno (Berenice, 2026-09-02, sobre el DWH): preguntó qué términos de negocio ofrece NEXUS y la respuesta fue exacta y desalentadora: 19 flujos, todos de plataforma (CAPI, worker, DAGs); ninguna BR del modelo dimensional, porque vive en `sql/guanajuato/` que INVENTORY vio y EXTRACT no procesó; y 22 contratos técnicos sin descripción, índice y no documentación. Es el mismo hueco que midió el banco E3 (la cognición ve estado y linaje, el contrato no lo recibe). Su comentario, que es el criterio: *se enfoca a desarrollo, y no todos los proyectos tienen las reglas de negocio en el repositorio*. Dos frentes: (a) EXTRACT sobre unidades SQL con el perfil v3; (b) para lo que no está en el repo, el camino existe y no se ofrece: `nexus-capture` y el eje bootstrap (`refine-hu` produce glosario). La respuesta de ENTRYPOINT debería nombrar ese camino en vez de terminar en «hoy no están en el registro» |

### Familias declaradas sin perfil, por prioridad

Están en `stack_profiles/_index.yaml#unprofiled_families` y NEXUS las nombra cuando las ve. Faltan
en el catálogo, por probabilidad de aparecer en un equipo de datos:

| Familia | Estado |
|---|---|
| Lakehouse (Iceberg, Delta, Hudi): una tabla puede ser un manifiesto de metadatos | falta en el catálogo |
| Motores federados (Trino, Athena, ClickHouse, Synapse) | falta en el catálogo |
| Streaming real (Kafka Streams, Flink, Kafka Connect) | falta en el catálogo |
| IaC que crea tablas (Terraform y Pulumi de Snowflake o BigQuery) | falta en el catálogo |
| Ingesta SaaS (Fivetran, Stitch, Airbyte como configuración) | falta en el catálogo |
| Reverse ETL (Hightouch, Census): el dato saliendo del almacén | falta en el catálogo |
| Orquestadores restantes (Argo, Kestra, Mage, Luigi, Oozie) | falta en el catálogo |
| SSIS, notebooks, ADF, Prefect, Dagster, Spark, migraciones, BI, calidad, linaje externo, ETL gráfico, motores sin dialecto | **declaradas** (11 familias) |

---

## Frente 2 — Conocimiento centralizado entre proyectos

**Estado del frente: abierto por el instalador (2026-09-02). F2-07 cerrado; el resto sigue esperando al frente 1.**

| id | Mejora | Estado | Qué la dispara |
|---|---|---|---|
| F2-01 | Medir cobertura real: cuántos `flows.yaml` y `operational_map` existen y parsean | **en curso** | El reporte de NEXUS Desktop ya lleva, por máquina, cada proyecto con NEXUS y hasta qué etapa va su pipeline (medido: 12 proyectos en la máquina del architect, 2026-09-02). Falta que el receptor los junte y que se verifique que los artefactos parsean, no solo que el estado diga `done` |
| F2-02 | Índice publicado por CI, con ancla (`repo_hash_at_update`) y vigencia por fila | pendiente, con camino | El receptor más barato ya funciona: `report --url file://<carpeta compartida>` deja `<equipo>.json` por máquina, sin servidor ni token (probado 2026-09-02). **Primer eslabón construido (fase 0 de `DESIGN_conocimiento-vivo.md`, 2026-09-02):** el índice de máquina con ancla por proyecto (`indice.contract.md`, `indice_consulta.py`, CORE §12.5). El índice de equipo es ese mismo derivado exportado a la carpeta compartida. El índice es un script que lee esa carpeta; el ancla sale del `_state.yaml` de cada proyecto, que el reporte todavía no incluye |
| F2-03 | Skill de consulta de solo lectura sobre el índice | pendiente | CORE prohíbe leer el `.nexus/` de otro repo: el catálogo tiene que ser una capa aparte |
| F2-04 | Banco de 10 preguntas del tipo "qué proyecto ya tiene X" | pendiente | Sin banco no se construye (regla de los tres frentes) |
| F2-05 | Migración a MySQL | pendiente | Solo si el índice en git demuestra uso |
| **F2-06** | **Un solo escritor para `registry_of_projects.yaml`** | **pendiente, urgente** | Se corrompió **tres veces** en esta sesión. `projects` es una lista: un append mal indentado se anida en la entrada anterior y **el YAML sigue parseando**. Es el prerequisito de cualquier vista multi-proyecto |
| F2-07 | Versión de NEXUS entre compañeros y cómo se actualiza | **terminado** | NEXUS Desktop (T-24): manifiesto de integridad por máquina, `update --feed` con canal y sha256, y `report` que identifica equipo, usuario, versión, rol e integridad. Lo que falta no es medir sino **recibir**: un endpoint que guarde el JSON (fase 3). El instalador abre el camino a F2-01..F2-04, porque por primera vez cada máquina puede decir qué tiene y en qué proyectos |

---

## Frente 3 — Skills creadas por el equipo

**Estado del frente: el primer caso real ocurrió (F3-01). El instalador le da canal (solicitar) y distribución (packs por rol); no lo cierra.**

| id | Mejora | Estado | Qué la dispara |
|---|---|---|---|
| F3-01 | Observar el primer caso real de un compañero pidiendo una skill | **observado y atendido (2026-09-02)** | Berenice pidió, sin saber que lo pedía, semántica del modelo dimensional (F1-13, construido el mismo día: no hizo falta una skill nueva, sino que EXTRACT aceptara una tabla como objetivo). El canal para que ese pedido salga de su máquina ya existe: `/nexus-solicitar` y la pantalla de Solicitudes de la app. Lo que el frente esperaba, la necesidad enunciada, ya ocurrió; F3-02 sigue abierto |
| F3-02 | Crear una skill desde una necesidad enunciada, sin `inventory.yaml` | pendiente | `nexus-create-skills` deriva del conocimiento extraído; ese camino no existe hoy y es el hueco más probable |
| F3-03 | Solape `create-skills` / `create-agents` | pendiente | Comparten todo el procedimiento salvo una fase; la fusión quedó diferida y un usuario nuevo va a preguntar cuál usar |
| F3-04 | Defaults en la sesión de revisión de perfil | **terminado** | Era el muro medido del frente 3 y lo cerró F1-10: la pausa ahora dice qué recomienda y qué NO hace falta juzgar |

---

## Transversal — condiciones de uso nunca probadas

Ninguna es del diseño; todas pueden morder en una máquina que no es la nuestra.

| id | Qué | Estado | Riesgo |
|---|---|---|---|
| T-01 | **Instalación limpia** (`install.ps1` en máquina virgen, con los perfiles nuevos) | **terminado** | Corrida el 2026-08-31 contra un destino virgen: 32 skills, CORE 1.29.0, los 8 perfiles parsean, 17 hooks cableados y todos apuntan al destino instalado. `check_wiring` VERDE. El `settings.json` de la máquina quedó intacto |
| T-07 | **`-ClaudeDir` no llega al cableado** | **terminado** | Descubierto al probar T-01: `install.ps1` invoca los dos `install.py` sin pasarles el destino, y ambos resuelven `Path.home()/.claude/settings.json`. Los dos instaladores pasan ahora `--settings "$ClaudeDir/settings.json"`. Verificado el 2026-08-31 con el instalador real contra un destino virgen: 17 de 17 hooks apuntan al destino, y el `settings.json` de la máquina quedó intacto |
| T-09 | **Firma de bloque en archivos mixtos** | **terminado en esta máquina, falta llevarlo al instalador** | Los 4 archivos mixtos (`CLAUDE.md`, `settings.json`, `.gitignore`, `settings.local.json`) tenían apertura sin cierre o ningún marcador. Aplicado el 2026-08-31 en `~/.claude/CLAUDE.md`: dos bloques firmados (`doctrina`, `desarrollo-framework`), las 10 reglas verificadas íntegras contra el backup. Verificador `nexus/tools/check_firmas.py`, falsado en sus 3 modos de falla |
| T-10 | **Firma en los archivos mixtos del proyecto** | **terminado** | `nexus-inventory` (`.gitignore`, `.dockerignore`) y `nexus-prepare` (`CLAUDE.md` del repo) escriben bloque firmado con regla de migración del formato viejo. Probado el 2026-08-31 sobre el `.gitignore` real de `Nexus_DWH`: 13 líneas del formato sin cierre migradas, **1 solo bloque** (sin duplicar), idempotente al re-correr, y las **46 entradas ajenas del repo intactas** |
| T-11 | **El bloque de doctrina llega por instalación** | **terminado** | `nexus/install/claude_md.py` inyecta el bloque firmado en el `CLAUDE.md` global desde `nexus/plantillas/claude-md-doctrina.md`. Falsado en sus 4 caminos: crea el archivo, lo agrega a uno ajeno sin tocar sus reglas, es idempotente, y al desinstalar deja el archivo exactamente como estaba. Cierra el hueco del workspace temporal: la regla ahora viaja |
| T-12 | **Control permanente del acoplamiento** | **terminado** | `nexus/acoplamiento_verificadores.yaml` declara quién comprueba cada fila del manifiesto, y `check_acoplamiento.py` **falla si una fila nueva no lo declara**. Estado medido: 44 filas, 11 con check mecánico, 1 manual, **32 de deuda declarada**. Falsado en 3 modos. Cableado al `hooks/pre-commit` y falsado con un commit real: una fila sin verificador **bloquea el commit** |
| T-13 | **La guía del equipo tiene detector de desfase** | **terminado** | `check_guia.py` compara la guía contra los perfiles del índice y las skills instaladas. Falsado: un perfil nuevo sin mención da ROJO. **No** verifica que el artefacto publicado esté al día, que es la otra mitad de B43 y sigue siendo manual |
| T-14 | **`cruce_solapes.py` sembraba `.nexus/` fuera de un repo** | **terminado** | `--salida .nexus/...` se resolvía contra el directorio actual: corrido desde otro lado creaba un `.nexus/` ahí. Apareció uno dentro del directorio de memoria de Claude Code. Ahora se niega si el padre no es raíz de un repo git; falsado, y el uso legítimo sigue funcionando. El intruso fue borrado |
| T-15 | **`PROYECTO.md`: el archivo de dos autores** | pendiente | Es el único mixto sin tratamiento. NEXUS lo siembra en borrador y **el architect lo completa a mano**, así que una firma que diga "lo que edites se pierde" sería falsa. Necesita marcar los campos sembrados, no envolver el archivo. Toca `nexus-charter` |
| T-16 | **Limpieza de residuos de esta máquina** | **terminado** | 125 archivos de instalaciones viejas (`_build/`, `_nexus_install_archive_*`, 3 `nexus_replaced_*`, `aegis_archive_*`, demos, `.codegraph/`), 19 backups de `settings.json` y 4 documentos sueltos en la raíz. Hecho el 2026-08-31: **109 archivos borrados** (instalaciones viejas, demos, `.codegraph`) y 16 backups; el top-level bajó de 78 a 51 entradas. Lo que podía tener valor no se borró: los 4 documentos sueltos y el archivo de AEGIS se movieron a `solo_temporal/`, aplicando la regla nueva en la propia máquina. `check_wiring` sigue VERDE |
| T-17 | **El instalador no invoca `claude_md.py`** | **terminado** | `nexus/install/claude_md.py` existe y está probado, y ahora los dos instaladores lo invocan como tercer paso. Verificado: una máquina nueva recibe un `CLAUDE.md` con las **4 reglas de doctrina firmadas**, incluida la del workspace temporal |
| T-18 | **El guard de léxico no cubría el HTML** | **terminado** | `check_lexico` vigilaba `.md`, `.txt`, `.yaml` y `.yml`. La guía del equipo es `.html`: **el artefacto que más gente lee estaba fuera del universo del detector**. Se descubrió al meter voseo en ella hoy y ver el check en VERDE. `.html` agregado y falsado: un "ponés" en la guía ahora da ROJO <!-- lexico:mencion -->. Sin falsos positivos sobre el HTML actual |
| T-19 | **`NEXUS-PRINCIPLE-003`: el código que no se escribe** | **terminado** | Escalera de 7 peldaños tomada de `DietrichGebert/ponytail` (MIT), reescrita y medida contra NEXUS **tal como está**, no contra un modelo pelado. Banco cerrado de 8 tareas en 4 grupos, dos brazos, ejecutor headless: **-30% de código, correctitud 26/26, seguridad de 3/6 a 6/6**. Los 4 grupos cumplen el criterio sellado. Lo que decidió no fue el ahorro sino C1: sin la regla el agente escribe 4 líneas que leen cualquier archivo del disco, con la regla escribe 7 **con la validación**. Detalle en `EVAL_escalera-banco.md` |
| T-20 | **El banco encontró 6 defectos, 5 en el propio instrumento** | **terminado** | Directorio de verificación, codificación de Windows, firma de función que hacía crear una base vacía, contador que sumaba comentarios de bloque, criterio que exigía una función que el enunciado no pedía, y un enunciado ambiguo que medía **la disposición a preguntar** en vez del daño de la regla. Reportar la primera tanda habría publicado 3 conclusiones falsas. Lección: aislar primero, correr después |
| T-21 | **Conectar una base de conocimiento de dominio (`knowledge-agentes`)** | **descartado, con medición** | Dos bancos, 20 corridas. **Banco 1** (veredictos locales): positivo, pero por otro motivo del esperado. Sin ellos el agente propone reusar el Redis compartido, que en esa casa rompe: es conocimiento **local**, no del oficio. **Banco 2** (índice de opciones, para la tesis de que el agente olvida lo anterior): **negativo**. El agente trae las aproximaciones clásicas por su cuenta con otro vocabulario, y en un caso el índice **estrechó** la respuesta. Lectura: ese repositorio vale para las personas, no para que NEXUS decida mejor. Lo que sí midió positivo son los **veredictos locales** (T-22) |
| T-24 | **La app de escritorio existe y compila** | **en curso (fase 1)** | Repo propio en `C:/Proyectos_MOFV/nexus-desktop` (Tauri 2 + React + TS), fuera de `~/.claude` porque es un producto, no framework. La app NO reimplementa la instalacion: su cascara en Rust solo encuentra un Python, corre `engine.py` y devuelve su JSON. Cinco pantallas del Figma con datos REALES de la maquina, verificadas en Chrome con 0 errores de consola. Se instalaron Rust 1.98 y las herramientas de C++ de Visual Studio, que no estaban: sin ellas `cargo` no puede enlazar y no hay ejecutable posible. Tres defectos del motor salieron al conectarlo con la interfaz — ver `PENDIENTES-instalador.md` P-13 |
| T-23 | **El instalador: motor unico, manifiesto de integridad y envoltorios** | **terminado**; 3 defectos criticos cerrados | Fase 0 de `DESIGN_app-escritorio.md`. `install.ps1`/`install.sh` pasan de 206 y 207 lineas a 98 y 102: toda la logica vive en `hooks/install/engine.py`, y los dos producen manifiestos **identicos byte a byte** (medido). Banco de maquina limpia **10/10**, con los 3 casos nuevos falsados uno por uno. Los tres defectos que quedaban abiertos se cerraron el 2026-09-02: el huerfano que `verify` daba por bueno, el cache que se pisaba antes de verificar, y el rollback que nunca se habia ejecutado. Lo aprendido construyendo los arreglos, con lo que sigue abierto, en `PENDIENTES-instalador.md` |
| T-22 | **Veredictos locales: lo que el modelo no puede deducir** | pendiente | 14 veredictos destilados de 80 fichas de memoria del proyecto de voz, en 6 líneas cada uno y sin explicar la técnica. Filtro de admisión medido: *¿un agente competente puede deducirlo solo?* Lo que falta no es el formato sino **el momento de captura**: hoy esa información se pierde al cerrar un bug. Antes de construir un mecanismo, medir si se generan solos |
| T-08 | **Lo construido no está publicado** | **terminado** | Publicado el 2026-08-31: `c39b419..5671aa8`, 28 commits. Verificado clonando del remoto **real** a un destino virgen: llegan los 8 perfiles, las 32 skills, `MEJORAS.md`, el instalador de doctrina, los 3 checks del control y el `INSTALL.md` actualizado |
| T-02 | **Concurrencia**: dos personas corriendo NEXUS a la vez | pendiente | Ver F2-06 |
| T-03 | Otro sistema operativo (Linux, Mac) | pendiente | Todo se probó en Windows |
| T-04 | Escala extrema (más de 10 mil archivos SQL) | pendiente | El mayor medido fue 2008 archivos |
| T-05 | Repos con submódulos, worktrees o historia muy larga | pendiente | |
| T-06 | Pendientes P.1 a P.10 del plan (gates ciegos, voseo, `rc 2`, export) | pendiente | P.8 bloquea F1-H |
| T-25 | **Las observaciones del pipeline se pierden y el avance no se ve** | **terminado** | `nexus/tools/bitacora.py`: `append` anexa cada Tarjeta a `.nexus/bitacora.md` (conocimiento, versionado) con la linea de avance estampada; `avance` la calcula de `_state.yaml#pipeline` (`etapa N de 6 · nn%`), nunca escrita a mano. CORE §22.2 regla 5 lo exige, `nexus-prepare` lo invoca tras cada Tarjeta, y el arranque de sesion imprime el avance en un proyecto y el resumen de `MEJORAS.md` en el framework (`nexus/tools/mejoras_estado.py`). Medido: el DWH va en etapa 4 de 6, 50%. Lo que NO garantiza: que la skill se acuerde de llamar a `append`; es prosa, no hook |
| T-26 | **Prohibido modificar NEXUS desde una sesión de Claude** | **terminado** | `hooks/framework_guard.py` (2026-09-02): deniega Edit/Write/MultiEdit/NotebookEdit y Bash con destino detectable bajo `nexus/`, `skills/nexus*/` y `hooks/`, salvo que el cwd esté dentro del repo del framework. El mensaje de denegación dirige a `/nexus-solicitar`. Cableado en los 18 hooks de esta máquina y viaja en el instalador. Límite declarado: escritura ofuscada en Bash (cp, mv, python -c) es fail-open a propósito; el manifiesto de integridad y las políticas administradas (fase 4, `allowManagedHooksOnly`) cubren lo que el hook no ve |
| T-28 | **Artefactos de `.nexus/` malformados que ninguna skill reporta** | pendiente | Al indexar los 12 proyectos de la máquina (2026-09-02) salieron tres defectos reales que nadie había visto: `agents-template/_state.yaml` tiene la clave `objective_check` duplicada dentro de `pipeline.extract` (línea 121); `asistente-voz/drift.yaml` tiene `file_drift.changed: 29`, un entero donde va una lista (línea 1771); y `cogniqa-clean/operational_map.yaml` no parsea (línea 137). Es la misma familia que el bug de `flows.yaml` sin escapar: un pilar escribe YAML y nadie valida el parse después. La regla ya existe (validar parse post-write); lo que falta es aplicarla a los artefactos que la incumplieron antes de que la regla existiera, y un barrido que los encuentre. El indexador ya los nombra, que es como aparecieron. **Cuarto caso, mismo día:** 6 artefactos de `asistente-voz` (flows, registry, audit) traen 296 textos con la codificación rota (UTF-8 leído como Latin-1 y como Windows-1252: «exfiltraciÃ³n», «invÃ¡lido»), escritos así por una skill; el indexador los repara por secuencia mínima al leer y lo declara como hallazgo, pero el artefacto sigue roto en el repo |
| T-29 | **El pipeline reescribe el registry entero y pierde sus comentarios** | pendiente | Al registrar eshop, `nexus-inventory` reescribio `registry_of_projects.yaml` completo con un serializador de YAML: 281 lineas nuevas, 259 borradas, y **5 de los 6 comentarios perdidos** para agregar una entrada. Uno documentaba por que un proyecto duplicado se habia absorbido en otro, conocimiento que no vive en ningun otro lado. Un registry es conocimiento versionado, no un volcado: se le anexa, no se le pasa por encima. Restaurado a mano el 2026-09-04 (22 lineas agregadas, 0 comentarios perdidos). Falta que la skill lo haga asi sola. Misma familia que T-28: un pilar escribe un artefacto y nadie valida que lo que escribio sea legible ni que conserve lo que habia |
| T-30 | **Nadie cruza lo que el pipeline escribe contra lo que el indexador lee** | pendiente | eshop quedo ilegible en su primer indexado porque el pipeline escribio `units` como mapa y `evidence` como texto, donde el indexador esperaba listas (EVAL §12.3). Es la tercera aparicion de la familia. `check_indice.py` cruza contrato, tool y fixture, pero **no puede ver lo que el pipeline realmente escribe**: el productor y el lector del mismo esquema se escribieron por separado. Lo barato: que el fixture del banco se genere de una corrida real en vez de a mano, o un check que valide los artefactos de un proyecto contra las structs del indexador |
| T-31 | **Una app instalada vieja degrada el indice de una nueva** | mitigado, no cerrado | Medido el 2026-09-04: la app de `Program Files` (v3) corrio, encontro un indice v6 y lo trato como "version distinta", bajando `schema_version` a 3. La consulta dejo de funcionar (`version de esquema distinta`) aunque las 26.879 filas de simbolos seguian ahi: una version vieja no conoce las tablas nuevas, asi que ni las borra ni las declara. **Mitigacion construida**: el indexador se niega a tocar un indice cuya version sea MAYOR que la suya y lo dice con el camino a seguir. Reconstruir hacia adelante es correcto; hacia atras es destruir lo que otra version ya derivo. **Lo que NO cierra**: la guarda vive en el binario nuevo, asi que no frena al viejo que ya esta instalado. Se cierra actualizando la app instalada (fase F) |
| T-27 | **El conocimiento no es legible para quien no es el autor** | pendiente, con propuesta (2026-09-02) | Berenice corrió `nexus-prepare` y no vio qué hacía cada skill; y NEXUS había modelado 2068 unidades de datos de su almacén sin que ninguna pantalla lo dijera (solo `operational_map_summary.md` y la Map Review lo nombran; ENTRYPOINT, sessionstart y las Tarjetas, 0 menciones). Investigación en tres frentes (corridas, comprensión de código, catálogos de datos: 18 principios con fuente) y tres piezas propuestas con maquetas en el Figma de NEXUS Desktop, página «04 Conocimiento legible»: (1) el parte de la corrida, en vivo con la gramática de Terraform y durable como informe HTML por corrida; (2) el atlas del proyecto, sitio estático derivado de `.nexus/` con «empieza aquí», mapa, datos, flujos y «lo que falta», cada frase con grado y archivo:línea, y aviso cuando envejece; (3) la app de escritorio como lugar donde se abre. Reúsa `gen_project_graph.py`, la bitácora y el reporte del motor. **Fases 0, 1, 2 y el atlas de la 3 construidos y medidos (2026-09-02):** al abrir un proyecto se ve «Empieza aquí», mapa, datos con la página de cada tabla, flujos, reglas, corridas y lo que falta, todo del índice real; el grafo al estilo Graphify (Cytoscape, datos y código, nodos dios, tope de 60) tiene controles de zoom y pantalla completa; el catálogo de las 36 skills por familia vive en la app y absorbió Solicitudes; los 106 controles de la interfaz dicen qué hacen; los bugs del proyecto se ven con su cadena de estados (esquema v3) y el grafo resalta vecindario y dependencias en dos trazados. Falta el destino de las citas.  la vista Proyectos y el parte de la corrida ya muestran lo que estaba escondido (el almacén enseña sus 2068 unidades de datos y el hueco de 168 tablas sin reglas), con 0 errores de consola y 0 desbordes en tres anchos; `nexus-prepare` anuncia el plan y una línea por paso.  la app indexa los 12 proyectos de la máquina en 8,7 s con conteos exactos contra el resumen del mapa, banco I1-I6 en verde.  contrato del índice, `indice_consulta.py` con 11 pruebas en verde y 2 falsaciones, `check_indice.py` falsado dos veces, enmienda a CORE §12.5, `nexus-design` P.3b, los seis pasos con nombre en español. Plan completo, para otro modelo: `nexus/DESIGN_conocimiento-vivo.md` (índice SQLite en la app, atlas, vigencia, reuso entre proyectos con la enmienda a CORE §12). Detalle de las propuestas: `.nexus/_plan-conocimiento-legible.md` |

---

## Cómo se mantiene este registro

- Una mejora pasa a `terminado` **solo con una corrida que la mida**, y la evidencia se cita acá.
- Lo que se descarta se marca `descartado` con el motivo: no se borra la fila.
- Si una mejora abre otra, se agrega con su id y su disparador.
- El detalle técnico no se duplica: vive en el ledger y en los `EVAL_*`; acá va el estado.
