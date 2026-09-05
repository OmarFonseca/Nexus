# DESIGN · Correcciones tras la cobertura universal

```yaml
design_id: DESIGN-20260905-cobertura-correcciones
status: approved_for_execution
fuente: nexus/EVAL_cobertura-universal.md (5 proyectos: microdemo, agentes, react_rw, spring_rw, jaffle)
precede_a: fases G y H de DESIGN_conocimiento-consultable.md (pospuestas hasta cerrar este plan)
regla: cada fase se mide sobre AL MENOS uno de los 5 proyectos que la disparo, antes de darse por cerrada
```

## 1. Diagnóstico, medido (no repetido aquí en detalle: ver EVAL §consolidación)

Cinco proyectos, cinco arquitecturas sin perfil salvo una (jaffle, el control). 17 defectos
registrados, agrupados en 7 familias. Dos son sistémicas al 100% (aparecen en los 5 proyectos),
una es sistémica y es la más grave del plan porque destruyó conocimiento ya bien modelado, no
solo conocimiento que faltaba modelar.

| # | Familia | Alcance medido | Gravedad |
|---|---|---|---|
| 1 | `registry_of_projects.yaml` requerido para indexar | 5/5 proyectos | baja (rodeo simple) |
| 2 | Perdida muda por esquema (struct rígida vs forma real de MAP) | 3 variantes de campo, 61 unidades perdidas | **crítica** |
| 3 | La consulta no invoca el índice | 5/5 proyectos, 0/15 preguntas al 3-de-3 | media-alta |
| 4 | Desborde visual sistémico (pill de verificación) | 5/5 proyectos de este plan | baja |
| 5 | Fallos transitorios no reproducibles en la app | 2/5 proyectos | baja, sin evidencia suficiente |
| 6 | Datos falla con y sin perfil | 3/5 proyectos (combinada con #2) | alta |
| 7 | Credencial cacheada del banco sin revalidar | recurrió 3 veces en la sesión | media (afecta solo la medición, no NEXUS) |
| — | Reuso cross-proyecto no se demuestra (`--buscar`) | 1 medición, ataca la promesa central | alta |

## 2. Decisiones

- **D1.** La familia 2 se corrige con un mecanismo genérico, no parcheando campo por campo.
  Cada vez que apareció (`command_id` en eshop, `route` en react_rw, `written_by`/`read_by` en
  jaffle) fue un campo *distinto*; parchear el próximo caso particular deja el problema abierto
  para el campo número cuatro. La corrección tiene que atacar la CLASE del problema: una
  struct Rust que exige un tipo único para un campo que el modelo cognitivo de MAP escribe en
  formas legítimamente distintas según el contexto.
- **D2.** El detector genérico de pérdida (EVAL §15 de la sesión anterior) se extiende para
  atrapar pérdida PARCIAL, no solo total. Es un cambio de una comparación (`== 0`) a dos
  (`aplanar().len()` vs `lista::<T>().len()`, y declarar hallazgo si difieren).
- **D3.** No se agregan perfiles de stack nuevos en este DESIGN. Los cinco proyectos midieron
  que la ausencia de perfil degrada la clasificación fina (residuo a nivel inventario) pero
  **no** impide un mapeo correcto por cognición (microdemo, agentes, react_rw, spring_rw lo
  demostraron). Agregar perfiles es trabajo real pero no es lo que esta corrida encontró como
  bloqueante — es una mejora incremental que se prioriza aparte, no aquí.
- **D4.** La familia 3 (consulta no invoca) no se resuelve forzando la invocación: forzar un
  paso que no aporta valor en un repo de 45 archivos sería peor que el problema. Se investiga
  si la Regla 0 puede condicionar la recomendación al tamaño del repo, sin prometer una solución
  todavía — es un `## Supuestos abiertos`, no una fase.
- **D5.** La familia 7 (credencial del banco) se corrige porque el banco es una herramienta que
  el propio framework sigue necesitando para medir fases futuras (H). No corregirla vuelve a
  costar tiempo la próxima vez que se use.
- **D6.** COB-reuso-001 se investiga con una medición más amplia antes de tocar código: una
  sola búsqueda no alcanza para diagnosticar si el problema es el ranking de FTS5, el límite de
  resultados, o ambos.

## 3. Fases

### Fase I · La pérdida muda por esquema (repo: app) · costo en modelo: 0

1. Auditar los tres puntos ya conocidos (`Comando.route`, `UnidadDato.written_by/read_by`,
   y cualquier otro campo marcado `Vec<Arista>`/`Option<String>` en `lectura.rs`) y decidir,
   campo por campo, si acepta también la forma alternativa observada (string plano) sin perder
   la forma estructurada cuando SÍ viene completa.
2. Extender `flexible::lista` (o el tipo del campo) para que un elemento de tipo incorrecto
   **se cuente**, no solo se descarte: el mismo patrón que ya existe para el detector de
   colecciones vacías, aplicado a nivel de elemento individual.
3. Falsar cada corrección releyendo los tres artefactos reales que ya están en
   `Nexus_bancos/{react_rw,jaffle,eshop}/.nexus/` (no hace falta re-correr el pipeline: el
   artefacto que causó la pérdida ya existe en disco).

**Criterio:** `--indexar` sobre `Nexus_bancos/react_rw` da `comandos: 9` (no 1); sobre
`Nexus_bancos/jaffle` da `datos: 5` (no 0). Cero regresiones en los proyectos que ya
funcionaban (`bench_indice.py` completo en verde).

### Fase J · El detector de pérdida ve lo parcial, no solo lo total (repo: app) · costo: 0

1. En el punto donde hoy se compara `aplanar(v).len() > 0 && extraidas == 0`, agregar una
   segunda condición: `extraidas > 0 && extraidas < aplanar(v).len()` también genera un
   hallazgo de `fuente: indexador`, con el conteo de ambos lados.
2. Caso de banco nuevo que **falsa** el detector: un fixture con 5 elementos donde 2 tienen un
   tipo incorrecto a propósito, y el indexador debe declarar "5 en el artefacto, 3 extraídos".

**Criterio:** el caso de falsación pasa de rojo (antes de la corrección) a verde (después);
`bench_indice.py` completo sigue en verde.

### Fase K · El banco de medición no se rompe por una credencial vieja (repo: banco) · costo: 0

1. `banco_promesa.py`: antes de cada corrida del brazo A, comparar el `expiresAt` de la copia
   contra el de la credencial viva; si la copia está vencida o el campo es `0`, recopiar.
2. No es una fase de NEXUS: es la herramienta de medición. Se hace porque el plan mismo la va
   a seguir usando en la fase H.

**Criterio:** correr el banco dos veces seguidas con más de la ventana de expiración de por
medio no debe volver a fallar con "OAuth session expired".

### Fase L · Por qué el reuso no se demostró (repo: framework) · costo en modelo: 0 (solo lectura)

1. Repetir la medición de COB-reuso-001 con 3 a 5 conceptos más, elegidos de proyectos que sí
   comparten dominio real (no solo la palabra JWT), y registrar cuántos de esos conceptos
   sufren el mismo bloqueo por ranking.
2. Si se confirma en la mayoría: el DESIGN de esa corrección específica (ajustar el ranking de
   `busqueda`, o exponer un modo "un resultado por proyecto" en `--buscar`) se escribe **después**
   de esta medición, no antes — no se toca el ranking a ciegas con una sola muestra.

**Criterio:** un documento de 1 a 2 páginas con la medición ampliada y, si corresponde, un
nuevo DESIGN acotado a esa corrección.

### Fase M · `--indexar` no falla en silencio sobre un proyecto sin alta (repo: app) · costo: 0

1. Cuando `reindexar(Some(filtro))` no encuentra ningún proyecto que matchee el filtro, hoy
   devuelve `proyectos_indexados: 0` sin explicación. Agregar un mensaje explícito:
   "`<filtro>` no está en el registry; usa nexus-registry o agrégalo a mano" en el campo `error`
   o en `hallazgos`.
2. No se automatiza el alta (eso exige decidir qué campos rellenar sin que el architect lo vea)
   — se declara al arquitecto, no se adivina.

**Criterio:** `app.exe --indexar <ruta-no-registrada>` devuelve un mensaje legible en vez de un
`0` silencioso; `bench_indice.py` gana un caso que lo falsa.

## 4. Lo que este DESIGN NO hace

- No agrega perfiles de stack nuevos (Go, Kotlin, Rust, GraphQL, crewAI) — es una mejora real,
  distinta, y se prioriza aparte de esta corrección.
- No corrige el desborde visual (familia 4): cosmético, se agenda como tarea de bajo costo sin
  fase propia.
- No fuerza que la consulta invoque el índice siempre (familia 3): abierto como supuesto, no
  como fase, hasta decidir si el criterio debe depender del tamaño del repo.
- No re-corre el pipeline completo de los 5 proyectos: las fases I y J se falsan contra los
  artefactos que ya existen en disco.

## 5. Orden de ejecución y relación con las fases G/H pendientes

Fases I, J, K, M primero (todas costo 0 en modelo, solo trabajo de app/framework). Fase L
después (mide, no corrige). Con eso cerrado: retomar **fase G** (sanear los 3 artefactos no
parseables y 6 con codificación rota, ya conocidos antes de este plan) y **fase H** (medir con
Sonnet/Opus/Haiku), esta vez sobre una versión de NEXUS donde las familias 1 y 2 ya no
contaminan la medición.
