# DESIGN · El ciclo vivo con un equipo, la seguridad y lo que la app no muestra

status: revisado por el architect el 2026-09-07 · **aprobadas P1, P2 (solo main), P4, P5, P6**
        · **fuera por ahora: P3 (defectos ajenos) y P7 (dueños por área y costo)**
fecha: 2026-09-07
origen: las cinco dudas del architect tras el Frente A de `DESIGN_ficha-y-privacidad.md`
ejecuta: Opus, solo las propuestas aprobadas, en el orden de §8

Cada propuesta tiene la misma forma: **hoy** (medido en el código o en un proyecto real),
**propuesta**, **piezas**, **verificación**, **costo**, y **qué decides tú**. Lo que no está
medido se marca como supuesto. Las propuestas son independientes salvo donde se dice.

---

## Resumen para decidir

| # | Propuesta | Responde a | Costo | Veredicto del architect |
|---|---|---|---|---|
| P1 | Actualización incremental: solo lo que cambió | duda 1 | alto (framework) | **aprobada** |
| P2 | Un solo conocimiento por rama | duda 1 | bajo (framework) | **aprobada, solo `main`** — el architect anota que es probable que los equipos usen sus propias ramas; por ahora se deja en `main` |
| P3 | Defectos que otros registran fuera de NEXUS | duda 2 | medio | **fuera por ahora** |
| P4 | Seguridad: reglas mecánicas + skill que razona sobre el conocimiento | duda 3 | medio | **aprobada** |
| P5 | Revisión de código: C++ en el grafo y el informe visible | duda 4 | bajo (app) | **aprobada** |
| P6 | Lo que el índice ya tiene y nadie ve | duda 5 | bajo (app) | **aprobada** |
| P7 | Dueños por área y costo por corrida | duda 5 | medio | **fuera por ahora** |

**Las dos decisiones abiertas de P4 no se respondieron.** Se ejecutan con lo recomendado y
queda dicho acá para que el architect lo corrija si no coincide: la etapa de seguridad corre
**siempre** (no solo en proyectos internos o confidenciales), y el aviso al escribir **avisa,
no bloquea** — quien escribe decide.

---

## P1 · Actualización incremental -- De acuerdo

**Hoy, medido.** Volver a correr el pipeline lo rehace todo. INVENTORY declara "cobertura
parcial no es cobertura" y no acepta alcance. MAP y EXTRACT tampoco reciben "solo esto cambió".
El único incremental real es `/nexus-extract --next`, que elige el siguiente flujo por
criticidad, **no por estar invalidado**: su única mención a `stale` es un gate de
prerequisitos. En el almacén de datos, después de 77 commits ajenos, la vigencia nombra 513
archivos tocados y la única salida es rehacer 25 a 30 minutos y unos 17 USD.

Lo que ya existe y hace esto posible: cada archivo del inventario tiene `content_hash`;
SENTINEL ya calcula el `impact_set` (qué unidades tocó cada archivo) y baja a `stale` lo
afectado; la vigencia ya lista los archivos cambiados entre el ancla y HEAD.

**Propuesta.** Tres modos "desde el ancla", uno por etapa, que consumen lo que SENTINEL ya
derivó en vez de recalcularlo:

1. **`/nexus-inventory --desde-ancla`** (o `--solo <lista>`): vuelve a inventariar únicamente
   los archivos que la vigencia lista (nuevos, modificados, borrados), conserva el resto de
   `files[]` tal cual y recalcula solo los totales. INVENTORY es determinista por diseño
   (capa 1), así que esta parte puede ser una herramienta: `nexus/tools/inventario_delta.py`,
   que la skill invoca. Gate nuevo: `delta_consistente` — el conjunto final de rutas es igual
   al del árbol real; si no, halt y se corre completo.
2. **`/nexus-map --desde-ancla`**: recalcula los comandos cuyo `entry_file` cambió y los
   caminos que pasan por un archivo cambiado; el resto del mapa se conserva. Usa el
   `impact_set` de `drift.yaml`.
3. **`/nexus-extract --next`** prioriza lo `stale`: primero los flujos invalidados por
   SENTINEL, después el resto por criticidad. Es un cambio de una regla de orden.
4. **`/nexus-sentinel` sugiere el comando exacto** al terminar: "3 flujos y 2 tablas en duda:
   corre `/nexus-extract --lote a,b,c`", en vez de "corre extract --next" a secas.

**Verificación.** Banco con dos corridas: pipeline completo sobre spring_petclinic (ya medido:
17 endpoints, 7 tablas), un commit que toca un handler, y el incremental. Criterio: el
inventario delta produce **exactamente** el mismo `files[]` que uno completo (comparación por
hash de cada entrada), el mapa conserva los comandos no tocados con su misma línea, y el
tiempo baja al menos a la mitad. Si el delta y el completo difieren en una sola entrada, el
delta está mal y se sabe antes de confiar.

**Costo.** Alto: es la primera vez que una etapa conserva parte de su artefacto anterior, y
hay que cuidar que "conservar" no sea "dejar viejo sin marcar". Dos o tres sesiones de Opus.

**Decides.** Nada de fondo. Si prefieres empezar solo por 3 y 4 (un día) y dejar 1 y 2 para
después, es una partición válida.

---

## P2 · Un solo conocimiento por rama -- De acuerdo solo main (es muy probable que equipos usen ramas que ellos mismos crean, pero de momento lo dejamos en main)

**Hoy, medido.** `.nexus/` se versiona a propósito y viaja con el repo. Los artefactos son
archivos únicos y grandes: en asistente-voz el inventario tiene 11.507 líneas y los flujos
10.695. Si dos personas con NEXUS corren el pipeline en ramas distintas y mezclan, git va a
marcar conflicto en esos YAML, y un YAML con conflicto es un artefacto ilegible que deja el
proyecto entero en rojo en la app (lo mismo que pasa hoy con `cogniqa-clean`). **Nadie ha
probado este escenario**: esto es el supuesto más peligroso de trabajar en equipo y no está
medido.

**Propuesta.** Una convención y una herramienta, no un merge inteligente:

- **Convención (CORE §12, una fila):** el conocimiento se produce sobre la rama principal.
  En una rama de trabajo se consulta y se corre SENTINEL; las etapas que escriben (inventory,
  map, extract, registry) se corren en `main` después de mezclar. Es lo mismo que hace un
  equipo con las migraciones de base de datos.
- **`nexus/tools/reconciliar.py`:** ante un `.nexus/` con marcas de conflicto, toma la
  versión de `main`, deja la otra en `.nexus/_conflicto/<fecha>/` y corre SENTINEL para que
  lo que la otra rama sabía y `main` no, quede como `stale` y no se pierda en silencio. El
  indexador de la app reconoce las marcas `<<<<<<<` y lo dice como hallazgo en vez de
  "artefacto ilegible".
- **Medirlo una vez:** dos clones de spring_petclinic, cada uno corre EXTRACT sobre un flujo
  distinto, se mezclan. Anotar qué pasa exactamente. Ese resultado decide si la convención
  alcanza o si hace falta partir `flows.yaml` en un archivo por flujo, que es el cambio de
  fondo y no se hace sin ese dato.

**Costo.** Bajo, salvo que la medición diga que hay que partir los artefactos.

**Decides.** La convención. La alternativa es "cualquiera corre en cualquier rama", y eso
exige artefactos por pieza y una fusión que hoy no existe.

---

## P3 · Defectos que otros registran fuera de NEXUS -- Esto lo dejamos fuera por ahora.

**Hoy, medido.** Los defectos viven en `docs/bugs/BUG-*.md`, uno por archivo, con una máquina
de estados (reportado, replicado, diagnosticado, corregido, desplegado, cerrado). Viajan por
git. Un compañero sin NEXUS no escribe esos archivos, y un defecto que él corrigió sigue
abierto para NEXUS hasta que alguien lo mueva a mano. La app ya los indexa (26 en la máquina).

**Propuesta.** Dos entradas, de costo muy distinto:

1. **Importación por archivo (`/nexus-bugs --importar <csv|json>`).** El equipo exporta sus
   incidencias del GitLab o del Jira y NEXUS crea o actualiza `BUG-*.md` con `ref_externa`
   como clave. Es un mapeo de columnas declarado una vez en `.nexus/bugs_import.yaml`.
   Sin red, sin credenciales, y funciona con cualquier herramienta que exporte.
2. **Cierre por evidencia en git.** Si un commit menciona el id externo (`fixes #123`,
   `BUG-042`) y SENTINEL lo ve entre el ancla y HEAD, el defecto pasa a `corregido` con el
   `fix_sha`, aunque quien lo hizo no tenga NEXUS. Es mecánico, es gratis y cubre el caso que
   describes.
3. **Lectura directa del GitLab interno**: queda propuesta, no diseñada. Es la primera salida
   de red que tendría NEXUS y choca con lo que pediste en privacidad. Se decide después del
   Frente B.

**Verificación.** Un CSV de 5 incidencias → 5 `BUG-*.md` válidos para `bugs_resolver.py`;
un commit con `fixes BUG-003` → estado `corregido` y `fix_sha` correcto; el mismo CSV dos
veces → cero duplicados.

**Decides.** Cuál de las tres. Recomiendo 1 y 2 ahora y 3 con el Frente B.

---

## P4 · Seguridad: dos capas, no una skill -- De acuerdo

**Hoy, medido.** La revisión de código tiene una fase de seguridad (OWASP Top 10: inyección,
credenciales embebidas, exposición de datos sensibles, validación de entrada, control de
acceso, deserialización insegura), pero corre cuando alguien la pide y sobre el repo entero.
El inventario ya cuenta `secrets_detected` por archivo (hoy 0 en todos). La clasificación de
columnas personales está anotada como pendiente desde el frente 1 (F1-E: teléfono en 70
archivos, correo en 32, coordenadas en 94, y NEXUS no las clasifica).

Tu pedido: que corra sola al crear cosas importantes y al pasar el pipeline. Con dos matices
que cambian el diseño. **Costo:** una fase con modelo en cada corrida encarece el pipeline,
que ya cuesta entre 8 y 17 USD por repo. **"Automático" en Claude Code** significa "cuando
alguien tiene una sesión abierta", no "todas las noches".

**Propuesta.** Dos capas con precio distinto:

**Capa 1, mecánica y gratis: `nexus/security_rules/<lenguaje>.yaml`.** Reglas con la misma
forma que las de los perfiles de stack (patrón, severidad, `applies_to`), aplicadas por
`nexus/tools/reglas.py`, que ya existe y ya cita `archivo:línea`. Familias iniciales, por
lenguaje: consulta armada por concatenación, `eval`/`exec`/`pickle.loads` sobre entrada,
credencial literal, `subprocess` con `shell=True` y entrada externa, CORS abierto, ruta HTTP
sin decorador de autenticación cuando el perfil declara cuál es. Corre:
- **en INVENTORY**, como hoy corre `secrets_detected`: cada archivo gana
  `security_hits: [{rule_id, line, severity}]`, y el indexador de la app los sube a
  `hallazgos` con `fuente: security`. Cero tokens: es el mismo barrido.
- **al escribir**, en un hook `PostToolUse` sobre Write/Edit de código del proyecto: aplica
  solo las reglas de severidad alta al archivo tocado y avisa en una línea. No bloquea: el
  que decide es quien escribe.

**Capa 2, con modelo: `nexus-security`, puerta `revisar`.** No relee el repo: razona sobre el
conocimiento. Sus preguntas son las que solo se pueden hacer con el mapa: ¿qué comandos
HTTP llegan a una tabla con datos personales sin pasar por un handler de autenticación en su
camino? ¿Qué flujo toma entrada externa y la escribe sin validador? ¿Qué unidad de datos
guarda teléfono o correo (F1-E) y quién la lee? Cada hallazgo con su grado y su
`archivo:línea`, como el resto. Corre:
- como **etapa 7 del pipeline**, después de AUDIT, con `--confirm` heredado (no pregunta),
- **a pedido**, y
- **sugerida por SENTINEL** cuando el `impact_set` toca un `entry_file` o un handler de
  autenticación: una línea en el aviso de vigencia, "cambiaron 2 puntos de entrada: conviene
  `/nexus-security --desde-ancla`".

**Verificación.** Capa 1: banco con un archivo por regla (positivo y negativo) por lenguaje,
medido contra los bancos públicos para atrapar falsos positivos, igual que los perfiles de la
Ola 2. Capa 2: sobre eshop (4 frontends, identidad) y el almacén (tablas con teléfono): la
lista de hallazgos se escribe a mano antes y se compara.

**Costo.** Capa 1: una sesión, es la misma maquinaria de los perfiles. Capa 2: dos sesiones, y
F1-E como prerequisito para la pregunta de datos personales.

**Decides.** Si la etapa 7 corre siempre o solo en `interno`/`confidencial`; y si el hook al
escribir avisa o bloquea. Recomiendo: siempre, y avisa.

---

## P5 · Revisión de código: C++ y el informe visible -- De acuerdo

**Hoy, medido.** La revisión cubre cualquier lenguaje porque quien lee es el modelo: sus doce
fases son conceptuales. Lo que sí tiene lista cerrada es el grafo de símbolos y llamadas de
la app: C#, Java, TypeScript, JavaScript, Python, Go, Rust, Ruby y PHP. **C++ no está**: un
proyecto en C++ tiene revisión pero no grafo. Y el informe (resumen ejecutivo, decisión,
puntaje, hallazgos por severidad, paquetes de corrección) se escribe en
`.nexus/code_review_reports/<fecha>_code_review.yaml` y **la app no lo lee**: asistente-voz
tiene tres y ninguna pantalla los muestra.

**Propuesta.**
1. `tree-sitter-cpp` en `Cargo.toml` (y `c` si se quiere, es la misma familia). Una tarde.
2. Los informes entran al índice: ver P6, tabla `informes`.

**Decides.** Nada. Solo si además de C++ quieres Kotlin o Scala, que están en el mapa de
lenguajes de A1 y tampoco tienen parser.

---

## P6 · Lo que el índice ya tiene y nadie ve -- De acuerdo

**Hoy, medido.** Contra las 17 tablas del índice y las consultas de la app:

| Dato | En el índice | En la app |
|---|---|---|
| Decisiones (por qué NEXUS decidió cada pausa) | 261 filas | **0 consultas**. Corridas cuenta cuántas hubo y no deja leer ninguna |
| Informes de revisión de código | 0 (no se indexan) | 0 |
| Informes de pruebas (`testing_reports`, con pass/fail/skip por caso) | 0 | 0 |
| Deuda de conocimiento (`drift_history/*_debt.yaml`, `knowledge_debt_score: 26` en asistente-voz) | 0 | 0 |
| Unidades del inventario | 11.282 | 1 consulta |

**Propuesta.** Esquema **v10** con una tabla genérica de informes y tres pantallas:

- **Tabla `informes`**: `project_id, tipo (code_review|testing|debt|audit), fecha, resumen,
  decision, puntaje, ruta, n_hallazgos`. El indexador lee las carpetas
  `code_review_reports/`, `testing_reports/`, `drift_history/` y `audit_history/`. Los
  hallazgos de un `code_review` entran a `hallazgos` con `fuente: code_review`, que ya tiene
  la forma.
- **Atlas › Decisiones**: lista cronológica de las 261, con la skill que decidió, el gate,
  qué se recomendó y qué se tomó. Cero trabajo de framework: la tabla ya está.
- **Atlas › Informes**: una fila por informe con su decisión y su puntaje; al abrirlo, los
  hallazgos con `archivo:línea`. La tendencia del puntaje entre informes es lo que un equipo
  mira primero.
- **La tarjeta y "Empieza aquí" ganan la deuda de conocimiento** con su icono de información,
  y la revisión más reciente si la hay ("última revisión: APPROVED 0.98, hace 3 meses").

**Verificación.** Bench I16: fixture con un informe de cada tipo → 4 filas en `informes` con
sus campos; hallazgos del code_review contados; y la falsación de siempre: un informe con
YAML roto no tumba el proyecto, deja hallazgo.

**Costo.** Bajo: es el patrón de v9, repetido. Una sesión.

**Decides.** Nada.

---

## P7 · Dueños por área y costo por corrida -- Esto lo dejamos fuera por ahora

**Dueños por área.** Hoy hay autores por proyecto (tres nombres). En un equipo la pregunta es
"¿a quién le pregunto de la carga de esta tabla?". Propuesta: `git shortlog` por directorio
de primer nivel y por unidad de datos (los archivos que la escriben, que el mapa ya conoce),
en los últimos 180 días; tabla `duenos_area` en el índice; la página de cada tabla del atlas
dice quién la toca. Costo medio: la parte de git es barata, la de "archivos que escriben la
tabla" ya existe.

**Costo por corrida.** **No se registra en ningún lado**: ni la bitácora ni la tabla
`corridas` tienen tokens ni USD. Los montos que te di (8,34 y 17,40 USD) se midieron a mano en
su momento. La fuente candidata es la que ya se identificó para medir el uso de skills
(`attributionSkill` en las transcripciones de Claude Code): al cerrar la sesión, un hook
`SessionEnd` sumaría los tokens por skill y los escribiría en la Tarjeta de la bitácora. Con
eso, la app muestra "esta corrida costó N tokens" y, antes de correr el pipeline, una
estimación por tamaño del repo. **Decides** si esa fuente es aceptable: lee las
transcripciones locales, nada sale de la máquina.

---

## 8 · Orden sugerido

```
P6 (una sesión, todo visible)  →  P5 (C++ y el informe en la app)
→  P1.3+P1.4 (extract prioriza stale, sentinel sugiere el comando)
→  P4 capa 1 (reglas mecánicas)  →  P2 (convención main + medición del merge)
→  P1.1+P1.2 (inventory y map delta)  →  P4 capa 2 (nexus-security)
```
P3 y P7 quedan fuera de esta ejecución. Lo que P7 dejaría listo de todos modos: **el costo por
corrida no se registra en ningún lado**, así que cualquier cifra que se cite sigue siendo
medida a mano.

El criterio del orden: primero lo que muestra conocimiento que ya existe (P6), después lo
mecánico y barato, y al final lo que necesita modelo o una decisión tuya. P2 va antes que
P1.1 porque la medición del merge puede cambiar cómo se guarda el inventario.

## 9 · Alcance de archivos (por propuesta, para el contrato de Opus)

- P1: `skills/nexus-inventory/SKILL.md`, `skills/nexus-map/SKILL.md`, `skills/nexus-extract/SKILL.md`,
  `skills/nexus-sentinel/SKILL.md`, `nexus/tools/inventario_delta.py` (nuevo), `nexus/tools/vigencia.py`,
  tests, coupling (B73+).
- P2: `nexus/CORE.md` §12 (una fila), `nexus/tools/reconciliar.py` (nuevo), indexador (marcas de conflicto).
- P3: `skills/nexus-bugs/SKILL.md`, `nexus/tools/bugs_resolver.py`, `skills/nexus-sentinel/SKILL.md`.
- P4: `nexus/security_rules/*.yaml` (nuevo), `nexus/tools/reglas.py --seccion security`,
  `skills/nexus-inventory/SKILL.md`, `hooks/security_guard.py` (nuevo), `skills/nexus-security/SKILL.md`
  (nueva, con su fila en `skills.yaml`), indexador (`hallazgos.fuente = security`).
- P5: `src-tauri/Cargo.toml` (tree-sitter-cpp), `src-tauri/src/simbolos/`.
- P6: indexador (`lectura.rs`, `mod.rs`, `esquema.rs` v10, `escritura.rs`), `indice.contract.md`,
  `indice_consulta.py`, fixture, `bench_indice.py`, `src/pantallas/Atlas.tsx`, `Proyectos.tsx`.
- P7: `src-tauri/src/indice/git.rs`, esquema, `hooks/` (SessionEnd), `nexus/tools/bitacora.py`.

Fuera de todas: `install.ps1`, `install.sh`, y el Frente B de privacidad, que sigue esperando
tu revisión.
