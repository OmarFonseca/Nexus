# DESIGN · NEXUS Desktop al día: bugs corregidos que dicen «reportado», pantallas que no se refrescan, y una máquina que ve 0 proyectos

Escrito el 2026-09-10 para que lo ejecute otro modelo sin volver a medir. Nace de tres cosas que
el architect vio el mismo día: (1) cinco defectos corregidos, validados con k=10 y desplegados en
adv-gto quedaron en `docs/bugs/` con estado `reportado`; (2) para ver esos bugs en la app tuvo que
salir de la pantalla y volver a entrar, y nada se reindexa solo; (3) su líder instaló la app, el
instalador dijo «Another installation is in progress», y tras instalar y correr el pipeline en un
repo la app mostró «0 proyectos con NEXUS en esta máquina · índice recién».

Todo lo que sigue está medido en código o en corrida, salvo lo que se marca `[H]`. Los pasos
llevan archivo, cambio y verificador; el verificador es lo que Opus corre antes de tachar.

## 1. Lo medido (por qué pasa cada cosa)

### 1.1 Los bugs quedan en `reportado` por diseño del resolver, no por descuido

`skills/nexus-bugs/scripts/bugs_resolver.py#criterio_entrada` ejecuta un criterio por
transición: `replicado` exige `reproduccion` **y que ese comando falle al correrlo**; `corregido`
exige verificador que pase **y que la reproducción ya no falle**. Es la regla R1, y el resolver
gatea con exit 2 sin tocar el archivo:

```
python ~/.claude/skills/nexus-bugs/scripts/bugs_resolver.py avanzar BUG-CORRECCION-SE-TRAGA-COMO-INPUT
[nexus-bugs] RECHAZADO — replicado exige comando de reproduccion     (exit 2)
```

Los cinco bugs del 2026-09-10 se registraron **después** del fix (766a1dd en asistente-voz): tienen
reporte medido en la VM, causa raíz `[D]`, `ref_fix`, `fix_sha` y un verificador que pasa (los
cinco se corrieron: 53, 63, 132, 26 y 26 pruebas verdes). Lo único que no existe es un comando
que falle hoy, porque el código que fallaba ya no está en main. La cadena
`reportado → replicado → diagnosticado → corregido → desplegado → cerrado` modela un defecto que
se registra vivo; un defecto registrado ya corregido no tiene camino. Es un hueco del framework:
el conocimiento de que algo se corrigió existe (commits, verificador, aceptación) y el registro no
puede decirlo.

Precedente en el mismo repo: `BUG-FRASE-COMPLETA-CAE-A-CATALOGO` llegó a `cerrado` porque su
reproducción (`solo_temporal/repro_subcentros_catalogo.py`) se corrió **antes** del fix.

### 1.2 Las pantallas del atlas cargan una vez y no se enteran del reindex

`nexus-desktop/src/pantallas/Atlas.tsx`: cada página (`Bugs`, `Disenos`, `Flujos`, `Reglas`,
`Informes`, `Faltantes`, …) hace su `indiceConsultar` en un `useEffect` cuya única dependencia es
`p.project_id` (líneas 282, 348, 453, 506, 553, 605, 673 y la de `Bugs`/`Disenos`). Solo
`leerConteos` (la barra lateral) se repite cada `CADA = 5 min` (línea 935). El botón «Reindexar»
del atlas reindexa y actualiza conteos, pero no re-consulta la página abierta. Por eso, tras
registrar los bugs y reindexar, la pantalla Bugs seguía con la lista vieja hasta cambiar de página.

Y no hay ningún disparador automático: `reindexar` solo corre desde el botón de Proyectos, el del
atlas o la línea de comandos (`app.exe --indexar <id>`). No hay watcher ni reindex al abrir la app.
Medido hoy: el índice de asistente-voz era del 9 de septiembre hasta que se reindexó a mano.

### 1.3 «0 proyectos» tiene tres causas posibles y la app no dice cuál -- esto debemos detectar por que sucedio, si se pasa nexus-desktop a más miembros del equipo y nexus-desktop no muestra lo que se tiene cuando ya se corrio el pipeline de nexus, será un fracaso, nexus-desktop debe actualizar, mostrar siempre la información que nexus toca en el proyecto, todo lo que nexus haga se debe reflejar en nexus-desktop.

`src-tauri/src/indice/mod.rs#reindexar` lee `claude_dir()/nexus/registry_of_projects.yaml`
(`claude_dir()` = `NEXUS_CLAUDE_DIR` o `%USERPROFILE%\.claude`, líneas 91-100) y por cada
`projects[]` llama a `indexar_uno`, que **salta** el proyecto (`proyectos_saltados`, con
hallazgo) si no trae `repo_root` o si `repo_root/.nexus/` no existe (líneas 171-178). Un
proyecto entra al registry en `nexus-inventory` P.6 con `registry.py alta`.

`src/pantallas/Proyectos.tsx`: el estado vacío (línea 307) dice «El índice existe pero no tiene
proyectos. Reindexa para volver a leerlos» y **no muestra** ni `r.hallazgos`, ni
`r.proyectos_saltados`, ni la ruta del registry que leyó. `aviso` (líneas 108-113) solo aparece
tras pulsar Reindexar y solo cuenta saltados, sin la razón.

Causas compatibles con lo que vio el líder, en orden de probabilidad `[H]` (se confirman con §3.4):
1. **El registry no tiene el proyecto**: el pipeline corrió, pero P.6 no escribió (versión de
   `nexus-inventory` anterior a `registry.py alta`, o el lock global `.registry.lock` ajeno hizo
   que se saltara). El índice queda «recién» con 0.
2. **Otro `~/.claude`**: la app resuelve `%USERPROFILE%\.claude`; si NEXUS se instaló con
   `NEXUS_CLAUDE_DIR` o bajo otro usuario (instalación por administrador), la app lee un registry
   vacío o inexistente. Si no existe, `r.error` lo dice, pero el estado vacío no lo muestra.
3. **El proyecto está registrado pero se saltó**: `repo_root` distinto (ruta con `\` y mayúsculas
   es tolerada; una unidad de red o un clon movido no), o `.nexus/` sin `_state.yaml`.

### 1.4 «Another installation is in progress» es Windows Installer, no la app

Windows Installer permite una sola instalación a la vez (mutex `_MSIExecute`). El mensaje sale
cuando otro `msiexec` sigue vivo: la desinstalación de la versión anterior que el propio MSI
lanza como parte del upgrade, una actualización de Windows en curso, o el instalador abierto dos
veces. Se resuelve esperando o cerrando el `msiexec` colgado; no hay nada que corregir en el
paquete. Lo que falta es decirlo en el README y que Diagnóstico sepa reportar la versión que
quedó instalada (`app.exe --version` ya existe: `nexus/tools/app_instalada.py` la lee).

## 2. Decisiones (3 tomadas · 2 esperan tu respuesta)

| # | decisión | estado |
|---|---|---|
| 1 | Los bugs registrados ya corregidos pasan a `corregido` por un comando nuevo del resolver que ejecuta sus propias evidencias (§3.1), no editando `estado:` a mano | tomada | -- De acuerdo
| 2 | Las páginas del atlas se re-consultan al reindexar y cada 5 min, con la misma señal que hoy mueve los conteos (§3.2) | tomada |-- De acuerdo
| 3 | El estado vacío de Proyectos muestra la causa: ruta del registry, cuántos proyectos trae, cuántos se saltaron y por qué (§3.3) | tomada | -- De acuerdo
| 4 | **Reindex automático**: ¿al abrir la app reindexar los proyectos cuyo `head_actual` cambió desde `indexado_en`? Cuesta 13-19 s por proyecto grande (medido en asistente-voz); con banner «actualizando» no bloquea. Alternativa: solo al abrir el atlas de ese proyecto. | espera | -- De acuerdo
| 5 | **Las 13 skills que no anexan su Tarjeta** (`nexus-inventory`, `nexus-discover`, `nexus-bugs`, `nexus-debug`, `nexus-capture`, `nexus-registry`, `nexus-rpe`, `nexus-security`, `nexus-solicitar`, `nexus-charter`, `nexus-bootstrap`, `nexus-refine-hu`, `nexus-rule-validator`): ¿se barren todas en un commit (mismo bloque de 6 líneas + línea de Compliance, como se hizo con design y build en 0f6d90a) y se agrega un gate en `check_validacion.py` que exija el bloque a toda skill con `produces:` en `.nexus/` o `docs/`? Sin el gate, la lista vuelve a crecer. | espera | -- De acuerdo

## 3. Plan por pasos (cada uno con su verificador)

### 3.1 nexus-bugs: registrar lo ya corregido sin mentir

**Archivos**: `skills/nexus-bugs/scripts/bugs_resolver.py`, `skills/nexus-bugs/SKILL.md`,
`skills/nexus-bugs/assets/_plantilla.md` (una línea), y un test nuevo
`nexus/tools/tests/test_bugs_resolver.py` (hoy el resolver no tiene ninguno: medido con
`ls skills/nexus-bugs/scripts/ nexus/tools/tests/ | grep -i bug`).

**Cambio**: comando `corregido-historico <ID> --evidencia "<ruta o cita>"`. Criterio, ejecutado
y no supuesto, en este orden; cualquier fallo → exit 2 y archivo intacto:
1. `estado` actual es `reportado`, `replicado` o `diagnosticado`.
2. `fix_sha` no vacío y **cada** sha es ancestro del trunk (`en_rama` ya existe; usarlo con la
   nota `_nota_trunk`).
3. `verificador` presente y **pasa** (`correr(...) == 0`).
4. La sección `## Reporte` o `## Actual vs esperado` contiene al menos una afirmación `[D]`
   (la reproducción medida antes del fix, citada), y `## Causa raíz` contiene `[D]`.
5. Escribe `estado: corregido`, `reproduccion: historica`, y agrega a `## Descartado` una línea
   «Reproducción histórica: <evidencia> — el resolver no la ejecutó porque el código previo al fix
   ya no está en main». `evidencia_ok` += 1.

Desde ahí, `avanzar` a `desplegado` y `cerrar` siguen con sus criterios de siempre (ancestro de
los entornos; R2 familia). No se toca `avanzar`: el camino normal sigue exigiendo que la
reproducción falle. R1 en el SKILL.md gana una frase: «o, para un defecto registrado ya corregido,
`corregido-historico` con `fix_sha` en rama, verificador que pasa y reproducción `[D]` citada».

**Verificador**: `python nexus/tools/tests/test_bugs_resolver.py` con cuatro casos: (a) bug
conforme → `corregido` y `reproduccion: historica`; (b) sin `[D]` en el reporte → exit 2, archivo
byte a byte igual; (c) verificador que falla → exit 2; (d) `fix_sha` que no es ancestro → exit 2.
Después, sobre asistente-voz: los cinco `corregido-historico` (evidencias:
`solo_temporal/regresion_gto_92d8a29.json`, m25/m26, m28, m31, m36 citados en cada reporte) →
`avanzar` a `desplegado` (entorno `adv-gto`, medido contra el trunk) → reindexar → la app los
muestra en 5 de 6. Commit en asistente-voz: `nexus(bugs): los cinco de la semana pasan a desplegado`.

### 3.2 Atlas: las páginas se refrescan

**Archivo**: `nexus-desktop/src/pantallas/Atlas.tsx`.

**Cambio**: un contador `version` en el estado del atlas que sube en `leerConteos` (ya corre al
cambiar de proyecto, cada `CADA`, y tras `reindexar`); pasarlo como prop `version` a cada página y
sumarlo a las dependencias de sus `useEffect` (`[p.project_id, version]`). Sin cambiar consultas.
El encabezado del atlas muestra «actualizado hace N s» con `refrescado`, que ya existe.

**Verificador**: `npx tsc -b` limpio; prueba manual con el caso que lo motivó: abrir Bugs de
asistente-voz, crear un bug con el resolver, reindexar desde el atlas → la lista cambia sin salir
de la página. Registrar el resultado en `bench/probar_atlas.py` si ese banco cubre navegación.

### 3.3 Proyectos: el estado vacío dice por qué

**Archivos**: `nexus-desktop/src/pantallas/Proyectos.tsx`, `src-tauri/src/lib.rs` (comando
`indice_estado` devuelve además `registry_ruta`, `registry_proyectos`, `claude_dir`),
`src-tauri/src/indice/mod.rs#estado`.

**Cambio**: el estado vacío muestra tres líneas: «Leí `<ruta del registry>`: N proyectos
registrados · M se saltaron: <razón por proyecto> · si tu NEXUS vive en otra carpeta, define
`NEXUS_CLAUDE_DIR`». Con N = 0: «Ningún proyecto se ha registrado en esta máquina. Corre
`/nexus-inventory` en el repo; su paso P.6 lo da de alta». `aviso` tras reindexar incluye
`r.hallazgos` completos, no solo el conteo.

**Verificador**: `bench/bench_indice.py` gana un caso: registry vacío → `--indice-estado`
devuelve `registry_proyectos: 0` y la ruta; registry con un proyecto sin `.nexus/` →
`proyectos_saltados: 1` y su hallazgo nombra la carpeta.

### 3.4 Diagnóstico en la máquina del líder (antes de tocar código, para no adivinar)

Pedirle que corra, desde la carpeta de instalación de la app (o `where app.exe`), y pegue la
salida:

```
app.exe --version
app.exe --indice-estado
app.exe --indexar
type %USERPROFILE%\.claude\nexus\registry_of_projects.yaml
echo %NEXUS_CLAUDE_DIR%
dir <repo>\.nexus\_state.yaml
python %USERPROFILE%\.claude\nexus\tools\registry.py --help
```

Lectura: `--indexar` con `"error": "no se pudo leer el registry"` → causa 2; con
`proyectos_indexados: 0` y registry sin `projects` → causa 1 (y `registry.py` ausente confirma
una versión de NEXUS anterior a T-29); con `proyectos_saltados: 1` → causa 3 y el hallazgo dice
cuál. El remedio de la causa 1 no es tocar el registry a mano: es `python
~/.claude/nexus/tools/registry.py alta --project-id <id> --repo-root <ruta>` y reindexar.
Guardar la salida en `nexus/EVAL_instalacion-lider.md` con fecha: es la primera instalación de un
compañero y vale como el ensayo que `DESIGN_entrega-equipo.md` §7 dejó pendiente.

### 3.5 README: el instalador de Windows

**Archivo**: `nexus-desktop/README.md` §2 «Instalar la app». Una nota: si sale «Another
installation is in progress», hay otro instalador de Windows corriendo (la desinstalación de la
versión anterior, una actualización de Windows o el mismo MSI abierto dos veces); esperar a que
termine o cerrar `msiexec.exe` desde el Administrador de tareas, y volver a ejecutar el MSI. La
versión instalada se comprueba con `app.exe --version`. Sin verificador de código: es documentación.

### 3.6 Pendientes que este diseño deja declarados

- Decisiones 4 y 5 (§2).
- Push: framework (5 commits desde 6251bb9), app (5 desde 99cd74c) y asistente-voz (84ef097,
  f9fb7d0, 766a1dd sobre main). Los tres esperan la palabra del architect.
- `al_dia` en la app nunca es `true` justo después de un commit de conocimiento: el inventario no
  puede anclarse al commit que lo contiene (`commits_adelante: 1` medido tras f9fb7d0). Definir
  «al día» como «cero commits adelante que toquen archivos del inventario» es un cambio del
  indexador (`git::commits_adelante` filtrando por rutas) y va aparte.

## 4. Alcance de archivos

Framework: `skills/nexus-bugs/scripts/bugs_resolver.py` · `skills/nexus-bugs/SKILL.md` ·
`skills/nexus-bugs/assets/_plantilla.md` · `nexus/tools/tests/test_bugs_resolver.py` (nuevo) ·
`nexus/EVAL_instalacion-lider.md` (nuevo, §3.4). App: `src/pantallas/Atlas.tsx` ·
`src/pantallas/Proyectos.tsx` · `src-tauri/src/lib.rs` · `src-tauri/src/indice/mod.rs` ·
`bench/bench_indice.py` · `README.md`. asistente-voz: `docs/bugs/BUG-*.md` (los cinco, solo por el
resolver). Cualquier archivo fuera de esta lista se declara antes de tocarlo.
