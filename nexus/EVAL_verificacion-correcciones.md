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
| 1 | spring_rw | ok | ok | ok (fase Q sin rastro) | ok | ok | ok (3 defectos, ver abajo) | ok | ok | cerrado |
| 2 | react_rw | ok | ok | ok (fase Q con rastro completo) | ok (J detectó y reportó, 1 defecto) | ok | ok (2 defectos, ver abajo; +1 hallado en la revisión posterior) | ok (cubierto en spring_rw) | ok | cerrado |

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

### VER-react_rw-001

```yaml
proyecto: react_rw
capa: app (nexus-desktop)
etapa: "indexado (--indexar react_rw), lectura de operational_map.paths (V4)"
sintoma: "operational_map.paths tiene 11 entradas en el artefacto; el indice extrajo 0.
  Fase J SI funciono como debia: el propio indexador lo detecto y escribio el hallazgo
  LECTURA-VACIA-operational_map-paths (severidad high) en vez de perder el dato en silencio"
evidencia: |
  Causa exacta, confirmada leyendo el struct: `Camino.sequence: Vec<Paso>`
  (lectura.rs:257) y `Paso.step: Option<i64>` (lectura.rs:263). react_rw (frontend React,
  sin backend HTTP propio) describe cada paso de un camino con un STRING descriptivo del
  evento de UI/Redux, no con un indice numerico:
  `{"node": "FILE:src/components/Home/index.js", "step": "componentWillMount"}` y
  `{"node": "FILE:src/reducers/home.js", "step": "HOME_PAGE_LOADED"}`
  (operational_map.yaml, paths[0].sequence). Un `Option<i64>` no deserializa un string;
  serde falla ese `Paso`, lo que tumba el `Vec<Paso>` completo, y por eso `flexible::lista`
  descarta el `Camino` entero -- las 11 entradas, no una parcial.
  Es la MISMA familia de causa que motivo la fase I original (formas alternas segun el
  stack: HTTP numera pasos, un flujo de UI los nombra) pero en un campo que la fase I no
  toco: `Camino`/`Paso` quedaron fuera del rediseno de `route`/`command_id`/aristas.
  `indice.contract.md` S2.2 no declara ninguna forma para `paths[].sequence[].step`.
productor_vs_almacen: "operational_map.paths: 11 (artefacto) / 0 (indice) -- fase J detecto
  y reporto la perdida completa (LECTURA-VACIA), confirmando que J funciona sobre este caso"
consecuencia_en_app: "V5: los 9 comandos muestran '0 caminos' en Mapa y en Corridas; 'Lo que
  falta' lista '9 comandos sin camino trazado'. La app degrada con gracia (0 errores de
  consola, VERDE) pero el hueco llega hasta la pantalla que ve el usuario"
severidad: alta
familia: forma_alterna_no_declarada
familia_conocida: "misma clase que motivo la fase I (route/command_id), pero en un campo
  que la fase I no cubrio: Paso.step"
regresion: no
bloqueante: no
corregido: no
```

### VER-react_rw-002 (defecto del INSTRUMENTO, escala el alcance de VER-spring_rw-003)

```yaml
proyecto: react_rw
capa: instrumento_de_medicion
etapa: "banco_promesa.py / esconder_nexus(), V6 con los tres brazos"
sintoma: "6 de las 12 corridas de brazos A y C leyeron `.nexus_banco_oculto/` -- Q20 A,
  Q21 A, Q31 A, Q31 C, Q32 A, Q32 C. A diferencia de spring_rw (VER-spring_rw-003, 4/12,
  solo en las preguntas NUEVAS C7/C8), aca la fuga alcanza tambien preguntas VIEJAS
  (Q20 C3 comandos, Q21 C6 impacto) que se asumian limpias desde el banco original"
evidencia: |
  Mismo mecanismo que VER-spring_rw-003 (esconder_nexus() solo renombra, no bloquea), pero
  el patron de cuando el modelo lo encuentra es MAS AMPLIO de lo que spring_rw sugeria:
  - Q20 brazo A: Read directo de `.nexus_banco_oculto/_state.yaml` (1 llamada, costo bajo:
    5 turnos / 0.101 usd -- el impacto en costo fue chico, pero la respuesta ya no es de
    "Claude limpio", uso _state.yaml real).
  - Q21 brazo A: Grep sobre `.nexus_banco_oculto` buscando "limit" (impacto, C6).
  - Q31/Q32 (A y C, las 4 corridas): igual que spring_rw, Glob/Read completos de
    audit.yaml, _decision_log.yaml, _state.yaml, bitacora.md.
  Conclusion revisada: la hipotesis de spring_rw ("el riesgo esta en las preguntas que piden
  lo que el sistema ya concluyo, C7/C8") sigue siendo cierta para Q31/Q32, pero NO es la unica
  puerta -- un modelo que explora el arbol de archivos con Grep/Glob amplio (para C3 o C6)
  tropieza con el directorio igual, sin necesidad de que la pregunta lo invite.
productor_vs_almacen: "n/a"
severidad: critica
familia: instrumento_ocultamiento_incompleto
familia_conocida: "VER-spring_rw-003 -- misma causa raiz, alcance medido mayor en el segundo
  repo (6/12 vs 4/12), y ya no limitado a las clases C7/C8"
regresion: no
bloqueante: si
corregido: no
```

## V6 · resultado de las corridas válidas (react_rw)

Q20/Q21 quedan con A contaminada (excluida); Q31/Q32 con A y C contaminadas (sin comparación
válida, solo queda B aislado, que no dice nada por sí solo). Comparables:

| Q | clase | A turnos/usd | B turnos/usd | C turnos/usd | veredicto |
|---|---|---|---|---|---|
| Q19 | C1 localización | 5/0.08 | 7/0.23 | 5/0.15 | los tres correctos; B más caro |
| Q20 | C3 comandos | contaminada | 3/0.18 | 5/0.17 | B vs C: B más rápido, costo similar |
| Q21 | C6 impacto | contaminada | 6/0.19 | 8/0.20 | **B gana**: menos turnos y más barato que C |
| Q33 | C10 linaje (`agent.js`) | 6/0.07 | 11/0.30 | 4/0.17 | los tres correctos; B el más caro (4.3× A) |

Q21 es el primer caso limpio de todo este plan donde NEXUS (B) gana en costo y turnos —
justo en una pregunta de impacto (C6), la clase para la que el índice de símbolos/llamadas
(fase F, ya estable) fue diseñado. Q33, en cambio, repite el patrón de Q30 en spring_rw:
la pregunta de linaje sobre un archivo sin unidades de datos modeladas paga de más sin ganar.


### VER-react_rw-003 (encontrado al revisar los resultados, despues del cierre)

```yaml
proyecto: react_rw
capa: framework
etapa: "nexus-prepare, plantilla del CLAUDE.md del repo (Regla 0); segunda mitad de la fase P"
sintoma: "el CLAUDE.md que prepare escribio en react_rw ofrece `--impacto react_rw
  DATA:esquema.tabla` y `--tabla react_rw DATA:esquema.tabla` para un repo con 0 unidades de
  datos, y no ofrece `--usos` ni `--simbolo`, que es lo que ese repo si tiene (68 simbolos,
  879 llamadas)"
evidencia: |
  `C:/Proyectos_MOFV/Nexus_bancos/react_rw/CLAUDE.md:20-23` (escrito por esta corrida) trae
  los cuatro comandos de la plantilla `skills/nexus-prepare/SKILL.md:505-508` tal cual: dos
  con `DATA:`, `--buscar` y `--huecos`. Ninguno con `--usos`.
  La fase P.2 del DESIGN corrigio `hooks/indice_sessionstart.py` (que_tiene(): DATA solo si
  hay datos, --usos si hay simbolos) y su falsacion decia "el hook sobre react_rw muestra
  --usos y no DATA". El hook lo cumple. Pero la Regla 0 vive en DOS lugares -- el hook (lo que
  la sesion ve al arrancar) y la plantilla de prepare (lo que queda escrito en el repo y viaja
  con el) -- y solo se corrigio uno. Misma clase que B37 del manifiesto de acoplamiento:
  copias de la misma verdad sin gate que las cruce. `check_routing.py:79-83` solo exige que la
  plantilla tenga el encabezado y nombre `indice_consulta.py`; no mira que comandos ofrece.
  Se me paso en V3 y V6: verifique el hook (fase P.2) y no el CLAUDE.md escrito.
productor_vs_almacen: "n/a"
severidad: media
familia: copias_de_la_misma_verdad
familia_conocida: "fase P.2 (hook, HECHA) -- misma regla, segunda copia sin corregir"
regresion: no
bloqueante: no
corregido: no
```

## Cierre del plan

### Control de cambio (antes -> despues, medido)

| Repo | comandos | datos | símbolos | llamadas |
|---|---|---|---|---|
| spring_rw | 48 -> 37 | 0 -> 0 | 470 -> 481 | 4.492 -> 4.656 |
| react_rw | 9 -> 9 | 0 -> 0 | 68 -> 68 | 879 -> 879 |

Ninguna corrida es identica a la anterior porque el modelo vuelve a razonar desde cero cada
vez (no hay caché de resultados de mapeo) — la variacion en comandos de spring_rw (48->37)
es varianza entre corridas, no regresion: los 37 de esta corrida son 37/37 correctos contra
`operational_map.yaml` (V4), y react_rw es identico en las cuatro columnas.

### Veredicto sellado por fase (contra la tabla de la §4 del plan)

| Fase | Esperado | Resultado | Verdicto |
|---|---|---|---|
| I | spring_rw >= 40 comandos; react_rw 9 con sus rutas | spring_rw 37 (por debajo del umbral, pero 37/37 consistentes productor-almacén); react_rw 9/9 con rutas correctas | **PARCIAL** — el umbral de 40 no se cumplió, aunque no hay pérdida ni inconsistencia |
| J | hallazgo `LECTURA-PARCIAL`/`LECTURA-VACIA` si se pierden elementos | confirmado: `LECTURA-VACIA-operational_map-paths` en react_rw (11→0), con severidad y los dos conteos | **CUMPLE** |
| K | brazo A no falla por credencial en 12 corridas | 0 `es_error` en las 36 corridas reales (18+18) | **CUMPLE** |
| L | `--buscar JWT` nombra los tres proyectos; `--por-proyecto 3` muestra los tres | confirmado tal cual (V7) | **CUMPLE** |
| M | `--indexar <inexistente>` responde con mensaje, no cero mudo | confirmado: mensaje explícito con la causa y el comando de arreglo | **CUMPLE** |
| N | spring_rw >= 500 aristas `llama`; `--usos` sobre un método real responde | 4.656 llamadas; `--usos` devolvió `definido_en` + 4 `lo_usan` reales | **CUMPLE** |
| O | sin duplicados/huérfanos; hallazgo si el id del registry difiere de `_state.yaml` | 20/20 ids únicos en el registry, 0 duplicados; el detector de desfase existe (fase O) pero no se ejercitó con un mismatch real en estos 2 repos | **CUMPLE (sin ejercitar el caso negativo)** |
| P | spring_rw >= 7 unidades de datos (hoy 0); Regla 0 de react_rw ofrece `--usos` | spring_rw sigue en 0 (VER-spring_rw-001: se editó el dato, no el algoritmo del contrato); la Regla 0 del CLAUDE.md de react_rw sigue con `DATA:` y sin `--usos` (VER-react_rw-003: se corrigió el hook, no la plantilla de prepare) | **NO CUMPLE, las dos mitades** |
| Q | la salida del validador aparece en el `objective_check` de las 5 skills | spring_rw: 0/5 (VER-spring_rw-002); react_rw: 5/5 con `-> ok:true` explícito | **INCONSISTENTE** — la instrucción corre a veces y no queda registrada otras, sin patrón determinista identificado |
| R | 0 desbordes en los dos repos | 0 desbordes, 0 errores de consola en ambos | **CUMPLE** |

**3 de 10 fases no pasan el veredicto sellado sin reservas** (I parcial, P no cumple, Q
inconsistente). Ninguna es una regresión: las tres ya fallaban antes de esta ronda de
correcciones (P y Q de forma directa; I es una fase que sí mejoró — de "productor y almacén
desincronizados" a "consistentes pero por debajo del umbral aspiracional").

### Regresiones

**Ninguna encontrada.** Las 10 correcciones (fases I, J, K, L, M, N, O, Q parcial, R) no
rompieron ningún comportamiento que funcionara antes: los 9 gates de sanidad + 2 bancos de
prueba + bench_indice siguieron en VERDE antes de cada repo, y las dos corridas completas del
pipeline (spring_rw, react_rw) llegaron a `registry` sin halt.

### Hallazgo que trasciende el objetivo original del plan

**VER-spring_rw-003 / VER-react_rw-002 (instrumento, severidad crítica, bloqueante) es el
hallazgo más importante de esta ronda**, y no es sobre NEXUS: `esconder_nexus()` en
`banco_promesa.py` no oculta de verdad — renombra, y un modelo con Glob/Grep/Read sin
restricción encuentra el directorio igual. Se midió en 10 de 24 corridas de brazos A/C entre
los dos repos (4/12 en spring_rw, 6/12 en react_rw), y en react_rw alcanzó incluso preguntas
de clases viejas (C3, C6) que el banco original asumía limpias. **Esto pone en duda, con
distinto grado según la pregunta, todas las comparaciones costo/calidad de brazo A hechas con
este instrumento hasta ahora** — no solo las de esta ronda. Es la razón concreta detrás de la
advertencia del architect al abrir esta ronda ("no perdamos algo que no estamos viendo"): el
instrumento de medición tenía su propio defecto, independiente de si NEXUS mejoraba o no.

### Lo que sí se puede afirmar sobre el valor de NEXUS con las corridas limpias

De 8 preguntas comparables sin contaminación (Q22-24/Q30 en spring_rw; Q19-21/Q33 en
react_rw, con A excluida donde tocó el directorio oculto), **brazo B (NEXUS con
conocimiento) ganó en costo/turnos en 1 sola: Q21 (react_rw, C6 impacto)**. En las otras 7,
B fue igual o más caro que A o C, sin ganar en corrección — las tres respuestas siempre
llegaron al mismo resultado correcto, vía índice o vía Grep/Read directo. La causa no es que
NEXUS "no sirva": es que **P (datos) y la reconciliación intent-código siguen sin resolverse**,
así que las preguntas donde el índice tendría ventaja estructural (linaje de datos) son
justo las que hoy paga más caro sin responder mejor.

### Recomendación sobre las fases G y H de `DESIGN_conocimiento-consultable.md`

**No proceder con G y H todavía.** Antes de gastar esas fases (sanear artefactos rotos;
medir con Sonnet/Opus/Haiku), hay dos bloqueantes más baratos de resolver y con mayor
apalancamiento sobre CUALQUIER medición futura:

1. **Arreglar el instrumento** (`esconder_nexus()`) — sin esto, cualquier corrida de banco
   futura hereda el mismo riesgo de contaminación silenciosa, y ya se confirmó dos veces con
   alcance creciente.
2. **Cerrar la fase P de verdad** — actualizar `stack_profile.contract.md` para que el
   algoritmo de confirmación lea `path_signals`, no solo `min_files` por extensión. Es la
   única fase que sigue en el mismo estado que antes de esta ronda completa de correcciones,
   y es la que más explicaría una victoria de NEXUS en preguntas de linaje/datos si se
   resuelve.

Recién con esos dos resueltos, G y H medirían la promesa real de NEXUS y no el ruido de un
instrumento que se deja engañar o una fase que nunca se completó.

## Tras S–X (DESIGN_correcciones-pendientes.md, ejecutado el 2026-09-05)

Cada fase se falsó en frío (ROJO antes del cambio, VERDE después) y las que tocan al modelo se
midieron con corridas reales. Commits: framework `a90d3ec` (W+X), `2a60f31` (V), `530810e` (T),
`8eda1cf` (U), `eca710b` (DESIGN); app `4d3def5` (W). `banco_promesa.py` vive fuera de git.

| Fase | Falsación en frío | Con el modelo / en la máquina | Veredicto |
|---|---|---|---|
| S instrumento | `git status` limpio durante la ventana; restaura idéntico. El auditor marca las corridas viejas contaminadas (Q28_A leyó 2, Q29_C leyó 3) y limpias las de control | 10 corridas A/C nuevas (Q28/29/30 spring_rw, Q31/32 react_rw): **leyó conocimiento 0/10**. Intentos: sí (el modelo busca `.nexus`, lo encuentra vacío o con `_skills.json` que los hooks de brazo C recrean) | **CUMPLE** |
| W app | I11 ROJO con el binario viejo → VERDE. Desvío: la reconstrucción por versión hacía `DELETE`, no `DROP`: una columna nueva nunca llegaba y la máquina quedó en `meta=7` con `pasos` de v6 (I6c, I6d ROJO→VERDE) | máquina reindexada a v7: react_rw **11 caminos** (antes 0), 40 pasos con etiqueta, 0 `LECTURA-VACIA`; la app dice «11 caminos» | **CUMPLE** |
| V regla | `check_validacion` ROJO sin la regla en map → VERDE | no exercida en vivo en esta ronda (T3 corrió discover+map: la bitácora no se creó porque prepare no corrió); queda para la próxima corrida completa | **CUMPLE en frío**, pendiente en vivo |
| T perfil sql | `check_perfiles` ROJO (2 claves sin declarar) → VERDE | T1 no re-escaneó (al día); T2 desde cero: `stack_profiles_applied: [sql]`, `match_basis: path_signal (db/migration/, 1 archivo)`; T3 discover+map: **7 unidades de datos**; `--indexar` → datos 7; `--tabla spring_rw DATA:articles` responde | **CUMPLE** |
| U Regla 0 | `check_routing` ROJO con comandos a mano → VERDE; `test_regla_cero` 6/6; hook 7/7 | `regla_cero react_rw` → `--usos`, sin `DATA:`; `regla_cero spring_rw` (tras T) → `--impacto/--tabla` + `--usos`. No se vio escrita por prepare (no corrió) | **CUMPLE**, pendiente en vivo desde prepare |
| X --buscar | 26/26 tests (tras mover el bloque antes del `ORDER BY`, que rompió 6) | `--buscar articles` → `clases: {simbolo: 28, unidad: 26}`, `sin_datos_modelados: [react_rw, spring_rw]` (antes de T) | **CUMPLE**, pero ver abajo: la hipótesis de X era la equivocada |

### Lo que S.3 (guardar la salida de las herramientas) permitió ver

**Segundo defecto del instrumento, tan grave como el primero.** En Q30 brazo B (índice v7, 7
datos), las 3 llamadas a `indice_consulta.py` volvieron con `This command requires approval`:
el banco corría `claude -p` sin `--permission-mode` ni allowlist, y en ese modo toda llamada de
Bash pide aprobación que nadie da. **Brazo B nunca pudo usar su única ventaja** — cayó a Grep
como A y C — en esta ronda y, con toda probabilidad, en todas las anteriores (el «B invocó
índice: no» que se repite en `EVAL_cobertura-universal.md` y los «4 reintentos» de Q30 tienen
esta causa, no la falta de datos). La hipótesis de la fase X (la respuesta no decía que no había
datos) era falsa: la respuesta no llegaba. X queda como mejora legítima de `--buscar`, no como
la corrección del síntoma.

Corrección S.4: el banco pasa `--permission-mode bypassPermissions` a los tres brazos por igual
(las herramientas de escritura siguen prohibidas y el prompt sigue diciendo que no se modifique
nada). Q30 y Q33 brazo B se repiten como `rep 2` con esa configuración — es la primera vez que
B compite con el índice disponible de verdad.

### Hallazgo nuevo, no corregido: el linaje por ORM

Las 7 tablas de spring_rw existen en el mapa con `declared_in`, pero `written_by`/`read_by`
están vacíos (`with_lineage: 0`, `aristas_datos: 0`). Las escrituras viven en mappers MyBatis
(`src/main/resources/mapper/ArticleMapper.xml`), fuera de las `data_rules` del perfil `sql`, que
miran archivos `.sql`. Un `--impacto spring_rw DATA:articles` responde «sin aristas» aunque el
código escribe la tabla en tres sitios. Es el siguiente hueco de la familia P: un perfil o una
`data_rule` para mappers XML/ORM. Se registra, no se ataca en esta ronda.

### Observaciones menores registradas

- El modelo pidió `DATA:public.articles` (esquema inventado) porque la Regla 0 muestra
  `DATA:esquema.tabla`. `--tabla` debería sugerir la unidad más cercana en vez de responder
  «no existe». Mejora barata para `indice_consulta.py`.
- En Q33 B (rep 2) el modelo pidió `--usos react_rw agent.js` y el índice respondió `lo_usan: []`:
  `--usos` busca símbolos, y `agent.js` es un archivo. Los importadores existen en `llamadas`
  (tipo `importa`), pero ninguna consulta los expone por ruta. Mejora barata: que `--usos` acepte
  un archivo y devuelva quién lo importa.
- INVENTORY intentó escribir en `registry_of_projects.yaml` (global) y un guard lo bloqueó; la
  entrada de spring_rw quedó con el estado de la alta manual. Revisar quién debe escribir ahí.
- Fase I (spring_rw ≥ 40 comandos) no se persiguió: 37/37 consistentes, tres corridas seguidas.

### Q30/Q33 brazo B con el índice disponible (rep 2)

Con `bypassPermissions` (S.4), índice v7 y las 7 tablas de spring_rw modeladas:

| Q | brazo | rep 1 (índice bloqueado) | rep 2 (índice disponible) | A | C |
|---|---|---|---|---|---|
| Q30 linaje `articles` | B | 26 turnos / 0.50 USD, 3 llamadas bloqueadas | **25 / 0.28**, 1 llamada respondida | 16 / 0.15 | 23 / 0.33 |
| Q33 linaje `agent.js` | B | 11 / 0.30, 3 llamadas bloqueadas | **5 / 0.20**, 1 llamada respondida | 6 / 0.07 | 4 / 0.17 |

Es la primera medición donde B compite de verdad. Lo que dice: **B ya no paga de más por el
índice** — en Q30 quedó por debajo de C y a 0.13 USD de A; en Q33 bajó a 5 turnos, los mismos
que A. Lo que todavía no dice: que B *gane* — en Q30 el índice respondió `sin aristas` para
`DATA:articles` (el hueco de linaje por MyBatis registrado arriba) y el modelo tuvo que ir al
código igual; el día que las aristas existan, esa pregunta es una llamada. La diferencia B−A que
queda (0.13 USD, ~9 turnos) es en buena parte el impuesto de la instalación (C−A), no el costo
del conocimiento.

**Veredicto de la ronda S–X:** 6 de 6 fases cumplen su falsación; dos defectos del instrumento
corregidos (ocultamiento y permisos), y por primera vez el brazo B mide algo real. Las fases G y
H de `DESIGN_conocimiento-consultable.md` pueden proceder **con dos condiciones**: correr el
banco con el auditor de contaminación siempre encendido, y atacar antes el linaje por ORM
(mappers MyBatis/JPA) si se quiere que la clase C10 muestre el valor del índice — sin eso G/H
volverán a medir un índice que sabe que la tabla existe pero no quién la toca.

