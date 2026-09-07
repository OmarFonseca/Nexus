# DESIGN · La ficha del proyecto y la privacidad del conocimiento

status: draft · espera aprobación del architect
fecha: 2026-09-07
blast_radius: framework (`nexus/`, `skills/nexus-inventory`, `hooks/`) + app (`nexus-desktop` indexador, esquema, UI)
ejecuta: Opus, en el orden de §6. Cada fase cierra con su verificación antes de abrir la siguiente.
origen: auditoría UX del 2026-09-07 (segunda) y pregunta del architect sobre filtración del conocimiento.

---

## 1. Requerimientos

Dos frentes con un mismo cimiento: **la app tiene que leer más del `.nexus/` de cada proyecto**, y
lo que lea tiene que salir de una fuente mecánica, no de un texto que el modelo redactó distinto
en cada corrida.

**Frente A · la ficha.** La tarjeta de proyecto responde hoy "¿cuánto proceso lleva?" y no
"¿qué es esto?". Un lector nuevo ve `web_service · request_response · Etapa 6 de 6 · Verificado
contra 4da8212` y no sabe que eshop es una tienda en C# con base de datos. La ficha debe decir, en
este orden: la categoría (IA · Datos · API · Front · Worker · Herramienta), el tipo en palabras,
los lenguajes principales, el framework, si usa base de datos y cuál, y las señales de dominio
cuando existan (catálogo, carrito, pedidos).

**Frente B · la privacidad.** El architect no quiere que el conocimiento de un proyecto se filtre
ni que una sesión de IA lo tome desde donde no debe. Lo verificado el 2026-09-07 acota el
problema a cuatro puntos concretos, y el diseño ataca esos cuatro y no otros:

| # | Vector | Estado medido | Qué se hace |
|---|---|---|---|
| V1 | Una sesión de Claude en el repo X consulta el conocimiento del repo Y | `indice_consulta.py --buscar` cruza los 23 proyectos por diseño (reuso); solo puede excluir uno con `--excepto` | Sensibilidad por proyecto y alcance de consulta que la respeta (§4.B2) |
| V2 | Artefactos con datos de infraestructura | 8 IP privadas y un hostname `*.seguritech.xyz` en `.nexus/` del DWH y los asistentes; **cero credenciales** | Detector en el punto de escritura y barrido de lo existente (§4.B3) |
| V3 | El conocimiento viaja por git a donde no debe | `.nexus/` se versiona a propósito (NEXUS-INV-004); asistente-voz sube 195 archivos y agents-template 31 al GitLab interno | La sensibilidad decide si `.nexus/` se versiona y la app avisa a qué remoto viaja (§4.B4) |
| V4 | La app manda algo fuera | **No hay cliente HTTP en Rust**, el front solo llama manejadores locales, CSP `default-src 'self'`. Salidas reales: el instalador de Claude Code (claude.ai) cuando el usuario lo pide, y `engine report` al feed si está configurado | Declararlo en la interfaz, prueba que lo mantenga así, y vista previa del paquete de soporte (§4.B5) |

**Lo que este diseño NO puede resolver, dicho antes de empezar.** Todo lo que Claude Code lee en
una sesión viaja a la API de Anthropic: el código fuente ya viaja, y el conocimiento derivado
no es una exposición nueva sobre ese mismo repo. Lo que sí se controla es **qué hay en disco**
(V2) y **qué alcanza una sesión desde otro repo** (V1). La política de retención y entrenamiento
depende del tipo de cuenta y se verifica en la consola de Anthropic, no en este repo; queda como
punto de la lista del architect (§7).

## 2. Reuso · lo que ya existe y solo hay que leer

Verificado contra el código y los artefactos reales el 2026-09-07. La app parsea **cero** de
estas cinco fuentes (`grep -c` en `src-tauri/src/indice/*.rs` da 0 en todas):

| Fuente | Campo | Ejemplo real | Para qué |
|---|---|---|---|
| `.nexus/project.yaml` | `project.language`, `frameworks.primary.name`, `polyglot_components[]` | jaffle: `sql`, `dbt` (adapter duckdb), python como tooling | lenguaje y framework |
| `.nexus/project_profile.yaml` | `domain_signals[]` | eshop: catalog, basket, order, identity/auth | de qué trata |
| `.nexus/project_profile.yaml` | `architecture_traits[]` | eshop: clean_architecture_variant, multi_frontend | cómo está armado |
| `.nexus/inventory.yaml` | `language_distribution` | microdemo: `{go: .08, python: .04, csharp: .02…}` | reparto de lenguajes (**ver defecto D1**) |
| `.nexus/inventory.yaml` | `unknown_stack_reason` | eshop: "ningún perfil matchea .csproj (.NET/C#/ASP.NET Core)" | el stack aunque no haya perfil |

Y dos que el índice ya tiene y la tarjeta no usa: `datos` (cuántas unidades, `dialectos`) y
`comandos.kind` (`http_endpoint`, `ui_interaction`, `worker`, `scheduled`, `rpc`).

**D1 · defecto que esto destapa.** `language_distribution` lo redacta el modelo durante
INVENTORY (SKILL.md línea 558 lo declara sin fórmula) y sale distinto en cada proyecto: microdemo
por nombre de lenguaje, eshop por extensión (`cs: .55, cshtml: .10`), react_rw `{other: 1.0}`
porque JavaScript no se clasificó, jaffle `{sql: .14, other: .86}`. Si la ficha lo muestra tal
cual, react_rw dice "sin lenguaje". Se corrige en la fuente (§4.A1) antes de exhibirlo.

Puntos de inserción ya localizados:

- `src-tauri/src/indice/mod.rs:162` lee `inventory.yaml`; `:169` lee `project_profile.yaml`;
  `:427` escribe `identidad` con `perfil.frase()`. La fila del proyecto se arma ahí.
- `src-tauri/src/indice/lectura.rs:85-91` struct `Inventario` (agregar campos); `:623-660`
  `Perfil`/`PerfilInterno` (agregar `domain_signals`, `architecture_traits`); no existe struct
  para `project.yaml`: se crea al lado.
- `src-tauri/src/indice/esquema.rs:11` `SCHEMA_VERSION = 8`; `:28-33` `CREATE TABLE proyectos`.
- `src/pantallas/Proyectos.tsx:274-312` la tarjeta; `src/textos.ts` los conceptos.
- `src-tauri/src/catalogo.rs:80` `nombre_legible(id)` fabrica el título de cada skill desde el
  slug: de ahí salen "Las 4", "Rpe", "Refine hu".
- `src/pantallas/Atlas.tsx:131` la consulta de "Las tablas que más se leen" filtra
  `state_kind IN ('table','collection')`; jaffle solo tiene `model` → cero filas → **tarjeta
  vacía sin texto** (hallazgo alto de la auditoría; causa confirmada).
- `nexus/tools/indice_consulta.py:140-150` la búsqueda cross-proyecto; `hooks/consulta_gate.py:120`
  la recomienda como fallback; `skills/nexus-design/SKILL.md:158` la usa para reuso.
- `hooks/install/engine.py:930-996` `report()`: el docstring (`:934`) dice que **no** viajan
  nombres de proyecto ni rutas; `:960` dice que viaja "nombre y avance". **Contradicción a
  resolver en B5**: una de las dos líneas miente.

## 3. Arquitectura y ubicación

### 3.1 Un solo mapa de lenguajes, leído por los dos lados

`nexus/lenguajes.yaml`, nuevo. Extensión → `{lenguaje, familia}`, con familia en
`{codigo, front, datos, config, docs, binario}`. Es la única fuente: el framework lo usa para
escribir `language_distribution` y la app lo usa para dibujar. Sin este archivo, cada lado
inventa su tabla y vuelven a divergir.

```yaml
# nexus/lenguajes.yaml (extracto)
py:     {lenguaje: python,     familia: codigo}
cs:     {lenguaje: csharp,     familia: codigo}
cshtml: {lenguaje: csharp,     familia: front}
razor:  {lenguaje: csharp,     familia: front}
js:     {lenguaje: javascript, familia: codigo}
jsx:    {lenguaje: javascript, familia: front}
ts:     {lenguaje: typescript, familia: codigo}
tsx:    {lenguaje: typescript, familia: front}
sql:    {lenguaje: sql,        familia: datos}
go:     {lenguaje: go,         familia: codigo}
java:   {lenguaje: java,       familia: codigo}
ipynb:  {lenguaje: python,     familia: codigo}
yaml:   {lenguaje: yaml,       familia: config}
md:     {lenguaje: markdown,   familia: docs}
png:    {lenguaje: null,       familia: binario}
```

La fracción se calcula **solo sobre `familia in {codigo, front, datos}`**: contar YAML y PNG es
lo que hace que jaffle diga "86 % other". Lo que no está en el mapa cae en `otro` y se reporta
en `detection_effectiveness.unclassified.by_extension`, que ya existe.

### 3.2 La ficha: qué columna nueva y quién la deriva

Esquema **v9**. Columnas nuevas en `proyectos`:

| Columna | Tipo | Origen | Nota |
|---|---|---|---|
| `tipo` | TEXT | `project_profile.project_type` (etiqueta cruda) | hoy va fundida en `identidad`; se separa para poder traducirla |
| `lenguajes` | TEXT JSON `[{lenguaje, fraccion}]` | calculado por la app desde `inventory.files[].path` + `lenguajes.yaml` | **no** desde `language_distribution`: así funciona con inventarios viejos |
| `framework` | TEXT | `project.frameworks.primary.name` | null si no hay |
| `dominio` | TEXT JSON `[str]` | `project_profile.domain_signals` | |
| `rasgos` | TEXT JSON `[str]` | `project_profile.architecture_traits` | |
| `stack_sin_perfil` | TEXT | `inventory.unknown_stack_reason` | la app muestra "C# / .NET (sin perfil)" en vez de nada |
| `sensibilidad` | TEXT | `project.sensibilidad` (§3.3) | `publico`, `interno`, `confidencial`; null = no declarada → se trata como `interno` |
| `remoto_host` | TEXT | `git remote get-url origin` → host | ya se ejecuta git para la vigencia; se reusa |
| `nexus_versionado` | INTEGER | `git ls-files .nexus \| wc -l` | cuántos archivos del conocimiento viajan |

**La categoría y el tipo en palabras se derivan en TypeScript**, no en Rust: son presentación y
cambian con el idioma. `src/textos.ts` gana dos tablas:

```ts
// Los 20 tipos que DISCOVER escribe hoy (medidos en el índice el 2026-09-07). Lo que no esté
// aquí se muestra crudo con guiones bajos convertidos en espacios: nunca se inventa.
export const TIPOS: Record<string, string> = {
  web_service: "Servicio web", web_application: "Aplicación web", web_frontend_spa: "Frontend",
  backend_api_service: "API", api_service: "API", grpc_backend_service: "Servicio gRPC",
  background_worker: "Worker", cli_tool: "Herramienta de línea de comandos",
  analytics_data_pipeline: "Pipeline de datos", data_warehouse: "Data warehouse",
  orchestrated_backend: "Backend orquestado", conversational_service: "Asistente conversacional",
  agent_service_template: "Plantilla de agente", ai_augmented_web_api: "API con IA",
  distributed_system_microservices_demo: "Microservicios", reference_examples_collection: "Colección de ejemplos",
  script_only: "Scripts", /* … */
};

export function categoria(p: { perfiles: string[]; tipo: string | null; kinds: string[]; nDatos: number }): Categoria {
  // El orden importa: un asistente con FastAPI es IA, no API.
  if (p.perfiles.some(x => /crewai|langchain|llamaindex|llm|agents|ml$/.test(x)) || /agent|conversational|ai_/.test(p.tipo ?? "")) return "IA";
  if (p.perfiles.some(x => /dbt|airflow|pyspark/.test(x)) || /data_|analytics|etl|warehouse/.test(p.tipo ?? "")) return "Datos";
  if (p.kinds.includes("ui_interaction") || /frontend/.test(p.tipo ?? "")) return "Front";
  if (p.kinds.some(k => /http|rpc/.test(k))) return "API";
  if (p.kinds.some(k => /worker|scheduled/.test(k))) return "Worker";
  return "Herramienta";
}
```

Cada regla de `categoria()` lleva su prueba con los 23 proyectos reales como fixture: la tabla
esperada se escribe **a mano antes de correrla** (eshop → API, jaffle → Datos, react_rw → Front,
asistente-voz → IA, calitp → Datos, _falsacion_ola2 → IA, wwi → Datos).

### 3.3 La sensibilidad vive en el proyecto, no en la app

`.nexus/project.yaml` gana `sensibilidad: publico | interno | confidencial`. La declara el
architect **una vez**, en `nexus-prepare` (pregunta nueva en el gate de perfil, con default
`interno` y `diferir_preguntas` respetado). Nunca la infiere el modelo desde el remoto: un banco
público clonado sin push sigue siendo `publico` aunque no tenga remoto.

Qué cambia según el valor, y **cada fila es un test**:

| | `publico` | `interno` (default) | `confidencial` |
|---|---|---|---|
| `--buscar` desde otro repo | aparece | aparece, con aviso de origen en la salida | **no aparece ni en los conteos** |
| `--proyectos` desde otro repo | aparece | aparece | aparece solo el nombre y "confidencial", sin ruta ni avance |
| `.nexus/` en git | se versiona (INV-004) | se versiona (INV-004) | **`.nexus/` completo en `.gitignore`**; la app avisa que el conocimiento vive solo en esta máquina |
| Índice de la app | se indexa | se indexa | se indexa (misma máquina, mismo usuario); toggle en Ajustes para excluirlo |
| Paquete de soporte / feed | nombre y avance | nombre y avance | **nada**, ni el nombre |
| IP y hosts internos en artefactos | el detector **bloquea** la escritura | avisa | avisa |

`confidencial` invierte INV-004 para ese proyecto y eso se escribe en el invariante como
excepción explícita (§4.B4), no como caso especial escondido en un script.

### 3.4 El detector de datos de infraestructura

`nexus/tools/privacidad.py`, nuevo. Recibe texto y devuelve hallazgos con línea, clase y
fragmento. Clases, en orden de severidad:

1. **credencial** — cadenas de conexión con password, tokens con prefijo conocido, claves
   `password:`/`secret:`/`api_key:` con valor de 8+ caracteres. Excluye `*.example`,
   placeholders (`<...>`, `${...}`, `xxx`, `***`) y las claves `secrets_detected`/`token_count`
   del propio inventario. **Bloquea siempre**, en cualquier sensibilidad.
2. **red interna** — IPv4 en rangos privados (10/8, 172.16/12, 192.168/16) y hostnames cuyo
   dominio esté en `nexus/privacidad.yaml#dominios_internos` (lista por instalación; en esta
   máquina `seguritech.xyz`, `seguritech.org`). Bloquea en `publico`, avisa en el resto.
3. **ruta local** — `C:\Users\<usuario>\` y `/home/<usuario>/` dentro de un artefacto: dice
   quién lo generó y dónde. Avisa siempre.

Dónde corre:

- **Hook `PostToolUse` sobre Write/Edit de `.nexus/**`** (`hooks/privacidad_guard.py`, nuevo,
  cableado como los demás en `hooks/install/`). Bloquear a posteriori significa: revertir el
  archivo al respaldo de edición que ya existe (`.nexus_preview/`), y devolver el hallazgo con
  línea. Escotilla: `--permitir` en el contrato de tarea, como `scope_guard`.
- **`privacidad.py --barrer <repo>`** para lo ya escrito. Sobre el DWH y los asistentes hoy
  daría 8 IP y un hostname en `operational_map.yaml`/`flows.yaml`. El barrido **no reemplaza
  solo**: lista, y el architect decide por proyecto si se redacta (`<host-interno-1>`, estable
  dentro del artefacto) o si el proyecto pasa a `confidencial` y se deja como está. Redactar
  destruye conocimiento ("llama a 172.25.3.100:1433" es un dato útil de un flujo); por eso la
  opción por defecto es subir la sensibilidad, no borrar.
- **Indexador de la app**: no filtra contenido (ya verificado: el índice no tiene ninguna de
  esas IP hoy, porque la búsqueda indexa reglas/decisiones/flujos y no el mapa operacional).
  Se agrega una prueba que lo mantenga: `bench_indice.py` falla si `busqueda.texto` contiene
  una IP privada.

### 3.5 Lo que la app declara que sale de esta máquina

Pantalla Ajustes, sección nueva **"Qué sale de esta máquina"**, con texto fijo y verificable:

- Nada, por defecto. La app no tiene cliente de red (prueba §4.B5).
- El instalador de Claude Code se descarga de claude.ai **cuando tú pulsas Instalar**.
- Si configuraste un feed: nombre y avance de cada proyecto que no sea confidencial. Nunca
  rutas, nunca código, nunca prompts. (Resolver antes la contradicción de `engine.py:934/960`).
- El paquete de soporte: **muestra la lista de archivos antes de armar el zip**, y el zip
  excluye a los confidenciales.

## 4. Fases

### Frente A · la ficha

**A1 · lenguajes mecánicos (framework).**
- Crear `nexus/lenguajes.yaml` (§3.1) con las extensiones que aparecen en los 23 inventarios
  (medirlas: `python -c` sobre `inventory.files[].path`, no de memoria).
- Crear `nexus/tools/lenguajes.py`: `distribucion(paths) -> {lenguaje: fraccion}` sobre las
  familias `codigo|front|datos`; CLI `--inventario <ruta>` que imprime el bloque YAML.
- `skills/nexus-inventory/SKILL.md`: donde escribe `language_distribution`, cambiar "el modelo
  lo estima" por "se obtiene con `lenguajes.py`" y citar el archivo. Línea 558 del contrato
  gana la fórmula.
- Test `nexus/tools/tests/test_lenguajes.py` con tres fixtures reales: react_rw debe dar
  `{javascript: 1.0}` (hoy `other`), eshop `csharp ≥ .9`, jaffle `sql ≥ .9`.
- `framework_coupling.md`: **B71** lenguajes.yaml ↔ lenguajes.py ↔ SKILL.md ↔ app (§A2).

**A2 · el indexador lee la ficha (app).**
- `lectura.rs`: `Inventario` gana `unknown_stack_reason: Option<String>`; `PerfilInterno`
  gana `domain_signals: Vec<Value>` y `architecture_traits: Vec<Value>` (Value: en eshop son
  strings, en jaffle listas de strings con comas; aplanar con el patrón de `behavioral_patterns`);
  struct nueva `Proyecto` para `project.yaml` (`language`, `frameworks.primary.name`,
  `polyglot_components[].language`, `sensibilidad`).
- `mod.rs` ~`:162-170`: leer `project.yaml`; ~`:234`: calcular `lenguajes` desde
  `inv.files[].path` con `nexus/lenguajes.yaml` (la app ya lee archivos del framework para el
  catálogo: reusar ese acceso, no duplicar la tabla en Rust); ~`:427`: escribir las columnas
  nuevas. `identidad` se mantiene tal cual (la usa el buscador y el atlas).
- `esquema.rs`: `SCHEMA_VERSION = 9` con las columnas de §3.2; migración = recrear (como en
  v8, el índice es caché).
- `git.rs`: `remoto_host` y `nexus_versionado`; si no hay git, null.
- `bench/bench_indice.py`: filas nuevas para los 23 proyectos, con lo esperado escrito antes de
  correr: eshop `stack_sin_perfil` no nulo y `lenguajes[0].lenguaje == "csharp"`; react_rw
  `javascript`; jaffle `framework == "dbt"`; asistente-voz `remoto_host == "git.seguritech.org"`
  y `nexus_versionado == 195`.
- Test Rust en `flexible.rs` (el único archivo con `#[test]` hoy) para el aplanado de
  `domain_signals` en sus dos formas.
- `app.exe --indexar` sobre los 23; el bench en verde.

**A3 · la tarjeta (app).**
- `textos.ts`: `TIPOS`, `CATEGORIAS` (con su `Detalle` para el icono de información:
  qué es cada categoría y de qué dato sale), `categoria()`.
- `Proyectos.tsx:274-312`, la tarjeta queda así (ASCII con datos reales de eshop):

```
┌──────────────────────────────────────────────────────────┐
│ eshop                                  [API]     83 %    │
│ Servicio web · C# / .NET (sin perfil de stack)           │
│ catálogo · carrito · pedidos · identidad                 │
│ csharp 90 % · javascript   ·   sin base de datos modelada│
│ ─────────────────────────────────────────────────────── │
│ Al día con el repositorio (i)                            │
│ ⚠ 52 puntos de entrada sin camino trazado                │
│ Última corrida: prepare · hace 2 días                    │
└──────────────────────────────────────────────────────────┘
```

  Reglas: la categoría es un chip con color por categoría (no semántico: no es estado);
  perfiles y lenguajes muestran **tres y "+N"**; la línea `Verificado contra 4da8212 · 2
  archivos sin commitear → /nexus-sentinel` se reemplaza por "Al día" / "Se movió: N archivos
  desde el análisis" con el hash y el comando **dentro del icono de información**, no en la
  tarjeta; `dominio` vacío → la línea no se dibuja (no "sin dominio").
- El buscador de Proyectos también busca en `dominio`, `lenguajes` y `TIPOS[tipo]`: "C#"
  encuentra eshop, "tienda" no (no hay dato; no se inventa).
- Un filtro nuevo, ahora sí discriminante: **por categoría**, con conteo (IA 5 · Datos 6 ·
  API 6 · Front 1 · Worker 3 · Herramienta 2, medir al implementar).
- Atlas "Empieza aquí": la misma ficha arriba, con `rasgos` desplegados.
- Verificación en la app compilada con CDP (`solo_temporal/ver_*.py` como plantilla):
  captura de Proyectos, filtro por categoría, búsqueda "C#".

**A4 · el resto de la auditoría (app + 34 frontmatters).**
- `Atlas.tsx:131`: incluir `model` y `view` en la consulta; y si igual da cero, la tarjeta
  dice "Este proyecto tiene N unidades de datos pero ninguna con lectores registrados" en vez
  de quedar en blanco. Regla general para toda `Card`: **una tarjeta nunca se dibuja vacía**;
  agregar prop `vacio?: string` a `Card` en `ui.tsx` y usarla en las cuatro del atlas.
- Títulos de skills: `catalogo.rs:80` lee `titulo:` del frontmatter si existe y cae en
  `nombre_legible` si no. Framework: agregar `titulo:` a las 34 `SKILL.md` (mecánico, una
  línea cada una, con acentos: "Las 4" → "Depuración en vivo en 4 fases", "Rpe" → "Orden de
  los fixes", "Refine hu" → "Refinar una historia de usuario"). `framework_coupling.md`
  **B72**: frontmatter `titulo` ↔ `catalogo.rs`. `check-consistency.py` exige el campo.
- Skills sin comando visible (Create agents, Create skills): diagnosticar en `catalogo.rs`
  por qué `comando` sale None y corregir o declarar por qué no se invocan así.
- Fechas: una sola función `cuando()` en `ui.tsx` (hoy hay dos formatos en Inicio y otro en el
  atlas); relativa en el texto, absoluta en `title`.
- Inicio: "huella" → "última verificación"; los cuatro contadores con su icono de información
  ("Integridad 272/309: archivos del framework que coinciden con su hash").
- Diagnóstico: el intérprete se muestra una vez arriba de la tabla cuando es el mismo en todas
  las filas; la columna aparece solo si difieren.
- Skills: pestañas debajo del encabezado, como el resto.

### Frente B · la privacidad

**B1 · sensibilidad declarada (framework).**
- Contrato de `project.yaml` (localizar con `grep -rn "artifact_type: project$"
  skills/ nexus/*.contract.md`): campo `sensibilidad` con enum y default.
- `skills/nexus-prepare/SKILL.md`: la pregunta, una vez, en el gate de perfil; respeta
  `diferir_preguntas` con recomendado `interno`.
- `nexus/tools/sensibilidad.py`: `leer(repo) -> str` con el default; lo usan B2, B4 y B5.
- Test: proyecto sin campo → `interno`; valor fuera del enum → error con el enum en el mensaje.
- **B73** en coupling: project.yaml ↔ prepare ↔ indice_consulta ↔ INV-004 ↔ app.

**B2 · alcance de consulta (framework).**
- `indice_consulta.py`: `--buscar` y `--proyectos` reciben el `project_id` actual (lo pasa el
  hook; `regla_cero.py` ya lo tiene) y aplican la tabla de §3.3. Los confidenciales de otros
  repos **no entran ni al conteo `proyectos: {id: n}`** (hoy ese resumen sale de todas las
  coincidencias, línea ~152).
- Como la sensibilidad vive en cada `project.yaml`, el índice de la app es quien la tiene a
  mano: `indice_consulta.py` la lee de `proyectos.sensibilidad` (columna de A2). Sin índice,
  lee cada `project.yaml` del registro; sin ninguno, trata todo como `interno`.
- Salida con aviso: "3 resultados de `asistente-voz` (interno, otro repo)".
- Tests en `test_indice_consulta.py` sobre `fixture_indice.py`: los seis casos de la tabla.
- `hooks/consulta_gate.py:120` y `skills/nexus-design/SKILL.md:158`: el texto dice que la
  búsqueda respeta la sensibilidad.

**B3 · detector y barrido (framework).**
- `nexus/privacidad.yaml`: `dominios_internos`, `rangos_privados` (los tres de RFC 1918 por
  default). Por instalación; `install.ps1/.sh` **no se tocan** en este diseño: el archivo se
  crea a mano y se documenta en la guía de instalación como paso del architect.
- `nexus/tools/privacidad.py` (§3.4) con tests por clase: un positivo y un negativo cada una
  (el negativo importa: `secrets_detected: 0` y `.env.example` no deben disparar).
- `hooks/privacidad_guard.py` cableado en `hooks/install/` como los demás; test del hook con
  un Write simulado a `.nexus/flows.yaml` que contenga `Server=10.1.2.3;Password=abc12345`.
- `privacidad.py --barrer` sobre Nexus_DWH, asistente-fiscalia, asistente-voz,
  manejo-llamadas-ai y pronostico-incidentes: **solo listar**. El architect decide por
  proyecto (§7).

**B4 · git y el invariante (framework + app).**
- `framework_invariants.yaml` NEXUS-INV-004: excepción `confidencial` → `.nexus/` completo en
  el bloque firmado del `.gitignore`. `skills/nexus-inventory/SKILL.md` P.5 la escribe.
- Cambiar de `interno` a `confidencial` en un repo que **ya versiona** `.nexus/` requiere
  `git rm --cached` y eso lo decide el architect: la skill lo dice y no lo hace.
- App, tarjeta y atlas: línea "Su conocimiento viaja a git.seguritech.org (195 archivos)" /
  "vive solo en esta máquina". Aviso (tono `warn`) si `remoto_host` es `github.com`,
  `gitlab.com` o `bitbucket.org` y la sensibilidad no es `publico`.

**B5 · lo que sale de la app (app).**
- Resolver `engine.py:934` vs `:960`: leer `report()` completo, medir qué manda con un feed
  local de prueba, y dejar **una** verdad en el docstring y en Ajustes.
- `report()` y el paquete de soporte excluyen `confidencial`.
- Diagnóstico: antes de armar el zip, lista de archivos con tamaño y botón "Armar".
- Ajustes: sección "Qué sale de esta máquina" (§3.5).
- Prueba de guardia `src-tauri/tests/sin_red.rs`: falla si `Cargo.lock` contiene `reqwest`,
  `ureq`, `hyper-client`, `tauri-plugin-http` o `tauri-plugin-updater`. Es la única forma de
  que "la app no manda nada" siga siendo cierto después de este diseño.

## 5. Alcance de archivos

Framework (`~/.claude`):
- nuevos: `nexus/lenguajes.yaml`, `nexus/privacidad.yaml`, `nexus/tools/lenguajes.py`,
  `nexus/tools/sensibilidad.py`, `nexus/tools/privacidad.py`, `hooks/privacidad_guard.py`,
  tests de cada uno en `nexus/tools/tests/`.
- editados: `skills/nexus-inventory/SKILL.md`, `skills/nexus-prepare/SKILL.md`,
  `skills/nexus-design/SKILL.md:158`, `nexus/tools/indice_consulta.py`, `nexus/tools/regla_cero.py`
  (pasar el `project_id` actual), `hooks/consulta_gate.py`, `hooks/install/*` (cablear el hook),
  `nexus/framework_invariants.yaml`, `nexus/framework_coupling.md` (B71-B73),
  `hooks/install/engine.py` (`report`), `hooks/check-consistency.py` (exigir `titulo`),
  34 × `skills/nexus-*/SKILL.md` (una línea `titulo:` cada una), `MEJORAS.md`.
- **fuera**: `install.ps1`, `install.sh`, `CORE.md` salvo la fila de §12.5 que menciona
  `--buscar` (una línea).

App (`nexus-desktop`):
- editados: `src-tauri/src/indice/{lectura,mod,esquema,git}.rs`, `src-tauri/src/catalogo.rs`,
  `src/textos.ts`, `src/ui.tsx`, `src/pantallas/{Proyectos,Atlas,Inicio,Diagnostico,Ajustes,Skills}.tsx`,
  `src/styles/app.css`, `bench/bench_indice.py`.
- nuevos: `src-tauri/tests/sin_red.rs`.
- **fuera**: `engine/**`, `bench/probar_atlas.py`, `Cargo.toml` (no se agregan dependencias),
  `tauri.conf.json`.

Bancos y proyectos del trabajo: **solo lectura y barrido en modo listar**. Ningún commit, ningún
push, ninguna redacción de artefactos sin decisión del architect por proyecto.

## 6. Orden para Opus y gates

```
A1 → A2 → A3 → A4        (la ficha; cada una con su verificación en verde antes de la siguiente)
B1 → B2 → B3 → B4 → B5   (la privacidad; B1 es prerequisito de todas)
```

A2 depende de A1 (el mapa). B2, B4 y B5 dependen de B1 (la sensibilidad) y de A2 (la columna
en el índice). B3 es independiente y puede ir en paralelo con A3.

Gates que no se negocian:
1. Antes de cada fase: `python nexus/tools/puerta_skill.py` no aplica (no es skill); escribir
   el contrato de anclaje con `puerta: construir` y el `scope_in` de esa fase, nada más.
2. Cada test se escribe con el valor esperado **antes** de correrlo; si el primer verde llega
   sin haber visto un rojo, provocar el rojo (romper el mapa, quitar una IP) y volver a verde.
3. Nada de lo que escribe el framework se da por terminado hasta que la app lo lee: contrato +
   lector + bench + test, como en la Ola 2.
4. Commits por fase, ≤72, imperativo, sin rastro de IA. **Sin push.**
5. Cerrar con `PLAN VIVO` completo y, al final, `nexus/DESIGN_ficha-y-privacidad.md` con
   `status: built` y la tabla de §3.3 marcada fila por fila con el test que la cubre.

## 7. Preguntas y decisiones del architect

Antes de B3 y B4 (el resto no se bloquea):

1. **Los cinco proyectos del trabajo con IP internas**: ¿`confidencial` (no se versiona
   `.nexus/`, no aparece desde otros repos) o `interno` con redacción de las IP? Recomendado:
   `confidencial` para Nexus_DWH y los dos asistentes de fiscalía; `interno` para el resto.
   Redactar pierde conocimiento; subir la sensibilidad no.
2. **asistente-voz ya subió 195 archivos de `.nexus/` al GitLab interno.** Si pasa a
   `confidencial`, ¿se hace `git rm --cached .nexus` (queda en la historia igual) o se acepta
   que el GitLab interno es frontera suficiente? Recomendado: aceptar; el GitLab es de la
   empresa y no hay credenciales en los artefactos.
3. **Dominios internos** para `privacidad.yaml`: confirmar `seguritech.xyz` y
   `seguritech.org`, y si hay otros.
4. **Índice de la app**: ¿los confidenciales se indexan en esta máquina (default sí, es tu
   usuario y tu disco) o se excluyen? Cifrar el SQLite (SQLCipher) queda fuera: es una
   dependencia nueva y el archivo ya está protegido por ACL de usuario; se declara, no se hace.
5. **Lista de verificación fuera de este repo**, para hacer una vez y anotar la fecha en
   MEJORAS: tipo de cuenta de Anthropic y su política de entrenamiento/retención;
   `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1` en `settings.json#env` si se quiere cortar lo
   no esencial; y el plugin de memoria **engram** guarda observaciones de todos los proyectos en
   su propia base local (medido: 1280 observaciones de 22 proyectos): es otro concentrado en
   disco, con la misma frontera que el índice, y conviene saberlo.

## 8. Supuestos abiertos

- [I] `project.yaml` existe en los 23 proyectos con la forma de jaffle. Verificar con un `for`
  antes de A2; los que no lo tengan dan `framework` null y no rompen nada.
- [I] `domain_signals` aparece en dos formas (lista de strings; lista con comas). Puede haber una
  tercera en proyectos viejos: el aplanado cae en "crudo" y el bench lo muestra.
- [H] La app puede leer `nexus/lenguajes.yaml` por la misma vía que lee el catálogo de skills
  (`catalogo.rs` lee `~/.claude/skills`). Si no, se copia el mapa al build y B71 lo acopla.
- [E] La búsqueda del índice no contiene hoy ninguna IP privada (consulta directa, 0 filas).
