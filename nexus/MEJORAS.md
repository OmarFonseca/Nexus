# NEXUS: registro de mejoras y su estado

Control de las mejoras abiertas por los **tres frentes** que la presentación al equipo del
2026-08-28 dejó planteados. Una fila por mejora, con lo que la justifica **medido**, su estado y
qué la dispara. El detalle técnico vive en el ledger (`audit_ledger.yaml`) y en los `EVAL_*`; acá
está el control.

**Estados**: `terminado` · `listo, sin probar` · `en curso` · `pendiente` · `bloqueado` ·
`descartado`. Una mejora no pasa a `terminado` sin una corrida que la mida.

Última actualización: 2026-08-30.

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
| F1-J | **`structural_units` desacoplado** | pendiente | El refinamiento de DISCOVER no aterriza en `inventory.yaml`: su contrato no lo declara en `produces`, y es el denominador de la cobertura |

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

**Estado del frente: sin empezar. Espera al cierre del frente 1.**

| id | Mejora | Estado | Qué la dispara |
|---|---|---|---|
| F2-01 | Medir cobertura real: cuántos `flows.yaml` y `operational_map` existen y parsean | pendiente | 6 de 9 proyectos tienen pipeline completo, pero un `flows.yaml` malformado ya apareció antes |
| F2-02 | Índice publicado por CI, con ancla (`repo_hash_at_update`) y vigencia por fila | pendiente | La prueba A midió 41% de citas rotas: un índice sin ancla repite el desfase a escala de equipo |
| F2-03 | Skill de consulta de solo lectura sobre el índice | pendiente | CORE prohíbe leer el `.nexus/` de otro repo: el catálogo tiene que ser una capa aparte |
| F2-04 | Banco de 10 preguntas del tipo "qué proyecto ya tiene X" | pendiente | Sin banco no se construye (regla de los tres frentes) |
| F2-05 | Migración a MySQL | pendiente | Solo si el índice en git demuestra uso |
| **F2-06** | **Un solo escritor para `registry_of_projects.yaml`** | **pendiente, urgente** | Se corrompió **tres veces** en esta sesión. `projects` es una lista: un append mal indentado se anida en la entrada anterior y **el YAML sigue parseando**. Es el prerequisito de cualquier vista multi-proyecto |
| F2-07 | Versión de NEXUS entre compañeros y cómo se actualiza | pendiente | Hoy la instalación es manual por script; nada avisa si dos personas tienen versiones distintas |

---

## Frente 3 — Skills creadas por el equipo

**Estado del frente: sin empezar. Espera al primer caso real.**

| id | Mejora | Estado | Qué la dispara |
|---|---|---|---|
| F3-01 | Observar el primer caso real de un compañero pidiendo una skill | pendiente | La decisión se toma con ese caso, no antes |
| F3-02 | Crear una skill desde una necesidad enunciada, sin `inventory.yaml` | pendiente | `nexus-create-skills` deriva del conocimiento extraído; ese camino no existe hoy y es el hueco más probable |
| F3-03 | Solape `create-skills` / `create-agents` | pendiente | Comparten todo el procedimiento salvo una fase; la fusión quedó diferida y un usuario nuevo va a preguntar cuál usar |
| F3-04 | Defaults en la sesión de revisión de perfil | **terminado** | Era el muro medido del frente 3 y lo cerró F1-10: la pausa ahora dice qué recomienda y qué NO hace falta juzgar |

---

## Transversal — condiciones de uso nunca probadas

Ninguna es del diseño; todas pueden morder en una máquina que no es la nuestra.

| id | Qué | Estado | Riesgo |
|---|---|---|---|
| T-01 | **Instalación limpia** (`install.ps1` en máquina virgen, con los perfiles nuevos) | pendiente, **alto** | Es lo primero que hará el compañero y nunca se probó |
| T-02 | **Concurrencia**: dos personas corriendo NEXUS a la vez | pendiente | Ver F2-06 |
| T-03 | Otro sistema operativo (Linux, Mac) | pendiente | Todo se probó en Windows |
| T-04 | Escala extrema (más de 10 mil archivos SQL) | pendiente | El mayor medido fue 2008 archivos |
| T-05 | Repos con submódulos, worktrees o historia muy larga | pendiente | |
| T-06 | Pendientes P.1 a P.10 del plan (gates ciegos, voseo, `rc 2`, export) | pendiente | P.8 bloquea F1-H |

---

## Cómo se mantiene este registro

- Una mejora pasa a `terminado` **solo con una corrida que la mida**, y la evidencia se cita acá.
- Lo que se descarta se marca `descartado` con el motivo: no se borra la fila.
- Si una mejora abre otra, se agrega con su id y su disparador.
- El detalle técnico no se duplica: vive en el ledger y en los `EVAL_*`; acá va el estado.
