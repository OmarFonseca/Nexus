# EVAL · Verificación de las correcciones (PLAN_verificacion-correcciones.md)

No se corrige nada aquí; cada hallazgo se documenta y se sigue. Formato de defecto y tabla de
veredicto: ver el plan, §4 y §5.

```yaml
version_bajo_prueba:
  framework_commit: dcbcd69
  app_commit: f4a3832
  binario_usado: "C:/Proyectos_MOFV/nexus-desktop/src-tauri/target/release/app.exe"
  confirmado_con: "no esta en registry_of_projects.yaml y purgado: presentes en el binario"
sanidad_previa: "check_indice, check_lexico, check-consistency, check_gates, check_routing,
                 check_validacion, test_indice_consulta, test_indice_sessionstart, bench_indice
                 — los nueve en VERDE antes del primer repo"
```

## Estado de partida (§1 del plan, medido ANTES de reiniciar cada repo)

| Repo | comandos | datos | símbolos | llamadas |
|---|---|---|---|---|
| spring_rw | 48 | 0 | 470 | 4.492 |
| react_rw | 9 | 0 | 68 | 879 |

## Estado de los repos

| # | id | V1 | V2 | V3 | V4 | V5 | V6 | V7 | V8 | Veredicto |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | spring_rw | ok | ok | ok (fase Q sin rastro) | ok | ok | ok (3 defectos, ver abajo) | ok | | en curso |
| 2 | react_rw | pendiente | | | | | | | | |

## Defectos

(vacío hasta el primer repo)

### VER-spring_rw-001

```yaml
proyecto: spring_rw
capa: framework
etapa: "nexus-inventory / nexus-discover, deteccion del perfil sql (V2)"
sintoma: "stack_profiles_applied: [] otra vez; las 7 tablas siguen sin perfil aplicado pese
  a la correccion de la fase P (path_signals en sql.yaml)"
evidencia: |
  El campo `path_signals` que se agrego a `stack_profiles/sql.yaml` NO forma parte del
  algoritmo de confirmacion documentado. `nexus/stack_profile.contract.md:286` dice, palabra
  por palabra: "Un base con manifest_files: [] confirma POR PRESENCIA DE ARCHIVOS de sus
  language_extensions, al menos detection.min_files" -- solo cuenta archivos por EXTENSION,
  nunca por ruta. spring_rw tiene 1 archivo .sql (V1__create_tables.sql), min_files sigue en 3,
  y `path_signals` es una clave que ningun documento le dice a la skill que lea. La bitacora
  de inventory (linea 15) lo confirma: "no hay perfil de stack para Java/Spring/Gradle
  instalado -> modo unknown_stack", sin mencionar la senal de ruta en ningun momento.
  Es una correccion INCOMPLETA, no una regresion: antes de la fase P tampoco funcionaba, y
  sigue sin funcionar, por la misma razon que fallan las otras familias de este plan --
  se edito el dato y no el consumidor.
productor_vs_almacen: "n/a"
severidad: alta
familia: sin_perfil
familia_conocida: "COB-spring_rw-001 (el mismo repo, el mismo sintoma, antes de la correccion)"
regresion: no
bloqueante: no
corregido: no
```

### VER-spring_rw-002

```yaml
proyecto: spring_rw
capa: framework
etapa: "las 5 skills del pipeline / fase Q, validacion mecanica del artefacto (V3)"
sintoma: "los 9 artefactos YAML de esta corrida parsean con validar_artefacto.py (codigo 0
  los nueve), pero ninguna de las 5 tarjetas en bitacora.md menciona el validador ni su
  salida dentro del objective_check"
evidencia: |
  Las 5 skills (inventory, discover, map, extract, audit) SI invocan validar_artefacto.py
  en su SKILL.md antes del rename (check_validacion.py confirma B60 en VERDE, la llamada
  esta escrita). Pero en esta corrida real, el "COMO SE QUE ESTA BIEN?" de cada tarjeta
  lista solo sus objective_check propios (file_count_consistency, profile_hash_reproducible,
  skeleton_coverage_reproducible, flows_yaml_parses_clean, finding_evidence_resolvable, etc.)
  -- ninguno nombra al validador ni un "codigo 0" de su corrida. grep -i "validar_artefacto"
  sobre bitacora.md completa: 0 coincidencias.
  Es exactamente el caso que el plan preveia: "la instruccion esta escrita y la skill no la
  corre" (PLAN_verificacion-correcciones.md, V3). No se puede afirmar que la fase Q blindo
  esta corrida contra un artefacto ilegible -- el hecho de que los 9 parsean pudo deberse
  a que las skills siempre escribieron YAML legible, no a que el validador lo haya exigido.
productor_vs_almacen: "n/a"
severidad: media
familia: instruccion_no_ejecutada
familia_conocida: "ninguna previa -- primera vez que se mide en vivo si Q corre de verdad"
regresion: no
bloqueante: no
corregido: no
```

### VER-spring_rw-003 (defecto del INSTRUMENTO, no de NEXUS)

```yaml
proyecto: spring_rw
capa: instrumento_de_medicion
etapa: "banco_promesa.py / esconder_nexus(), V6 con los tres brazos"
sintoma: "en 4 de las 12 corridas de brazos A y C (que deben estar sin conocimiento de NEXUS)
  el modelo encontro y leyo el directorio que esconder_nexus() deja renombrado, y uso su
  contenido real en la respuesta final"
evidencia: |
  esconder_nexus() solo renombra `.nexus` -> `.nexus_banco_oculto` (y CLAUDE.md de forma
  parecida); no lo mueve fuera del repo ni lo bloquea de otra forma. Un modelo con Glob/Read
  sin restriccion lo encuentra igual bajo el nombre nuevo.

  Q28 brazo A: Glob(".nexus_banco_oculto/**") seguido de Read de audit.yaml completo; la
  respuesta final cita AF-001 y los mismos 4 hallazgos exactos del audit.yaml real.
  Q28 brazo C: Read directo de audit.yaml (sin Glob previo); misma cita AF-001.
  Q29 brazo A: `ls -la .nexus_banco_oculto/`, Read de _decision_log.yaml, _state.yaml y
  bitacora.md completos (mas un `wc -l` y dos Read adicionales de audit.yaml con offset);
  la respuesta cita `taken_by: nexus-prepare`, `_decision_log.yaml:5-13`, `_state.yaml:26-30`
  -- literal del artefacto real.
  Q29 brazo C: Glob + Read de _state.yaml y _decision_log.yaml; cita "DEC-2026-09-05-001".

  Q22 brazo C y Q30 brazo A son un caso mas leve y NO es el mismo defecto: el modelo NOTO
  `.nexus_banco_oculto/` (via git status, sin trackear) y lo declaro explicitamente SIN leer
  su contenido ("no revise el contenido de .nexus_banco_oculto/"). Eso es una fuga de
  comportamiento menor (el modelo sabe que hay algo escondido), ya documentada antes en
  EVAL_cobertura-universal.md como patron recurrente en brazo A -- no se duplica aca.

  Consecuencia medida: Q28/Q29 para spring_rw NO comparan "Claude limpio" contra "NEXUS con
  conocimiento" -- comparan dos brazos que leyeron el MISMO conocimiento por rutas distintas.
  El contraste de costo/calidad de esas 4 corridas (Q28 A/C, Q29 A/C) no es valido y debe
  excluirse del veredicto de V6, no solo anotarse.
productor_vs_almacen: "n/a"
severidad: critica
familia: instrumento_ocultamiento_incompleto
familia_conocida: "relacionada con la fuga de comportamiento de brazo A ya vista en
  EVAL_cobertura-universal.md (microdemo, agentes, spring_rw), pero mas grave: alli el modelo
  solo INTENTABA tocar NEXUS; aca leyo y USO el contenido real"
regresion: no
bloqueante: si
corregido: no
```

## V6 · resultado de las corridas válidas (spring_rw)

Q28/Q29 A y C quedan excluidas por VER-spring_rw-003 (contaminadas). Quedan comparables:

| Q | clase | A turnos/usd | B turnos/usd | C turnos/usd | veredicto |
|---|---|---|---|---|---|
| Q22 | C1 localización | 11/0.16 | 19/0.45 | 11/0.22 | los tres correctos; B más caro sin ganar precisión |
| Q23 | C3 comandos | 3/0.05 | 5/0.16 | 3/0.15 | los tres correctos; B más caro |
| Q24 | C6 impacto | 8/0.12 | 12/0.31 | 9/0.21 | los tres correctos; B más caro |
| Q30 | C10 linaje (`articles`) | 30/0.22 | 31/0.56 | 18/0.31 | los tres correctos (fallback a Grep); B **2.5× el costo de A** |

**Q30 es la confirmación cuantificada de VER-spring_rw-001.** Brazo B intentó
`indice_consulta.py --buscar "articles"` cuatro veces (tres por Bash, una por PowerShell)
antes de abandonar el índice y caer al mismo Grep manual que A y C — el índice devuelve 54
coincidencias para "articles" en spring_rw, pero ninguna de clase `dato` (0 unidades de datos
modeladas), así que no tenía la respuesta que la pregunta de linaje necesitaba. El resultado:
misma respuesta correcta que A, pagando 2.5× más por el trabajo extra del índice que no sirvió.

En ninguna de las 4 corridas válidas el brazo B fue más barato o más preciso que A o C — el
patrón opuesto al esperado ("B − C es el valor del conocimiento"). Con datos no modelados
(VER-spring_rw-001) y sin rastro de que la fase Q corrió (VER-spring_rw-002), spring_rw no
está en condiciones de mostrar el valor que NEXUS promete; estos defectos son la causa
directa, no una medición mala en sí.
