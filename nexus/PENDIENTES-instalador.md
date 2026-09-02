# PENDIENTES — el instalador de NEXUS

> Lista de revisión del architect, **exclusiva del instalador**. Escrita el 2026-09-02, al
> terminar la Fase 0 de `DESIGN_app-escritorio.md`. Cada fila dice qué se midió y cómo
> reproducirlo, no qué se supone. Lo que no se ejecutó se declara sin ejecutar.
>
> La vista de gestión del framework sigue siendo `MEJORAS.md`; este archivo es el detalle de
> un frente, como los `EVAL_*` y los `DESIGN_*`.

---

## 1. Dónde vive el instalador

Ocho archivos. Los dos primeros son la puerta; el tercero es donde está toda la lógica.

| Archivo | Líneas | Qué hace |
|---|---|---|
| `install.ps1` | 98 | Envoltorio de Windows. Prerequisitos, clone, llama al motor |
| `install.sh` | 102 | Envoltorio de macOS, Linux y WSL. Lo mismo |
| `hooks/install/engine.py` | 600 | **El motor.** Enumera, copia, cablea, verifica, restaura |
| `hooks/install/install.py` | 252 | Cableado de los hooks de framework en `settings.json` |
| `skills/nexus-anclaje/install/install.py` | 174 | Cableado de los 5 hooks de anclaje |
| `nexus/install/claude_md.py` | 113 | Bloque firmado de doctrina en el `CLAUDE.md` global |
| `hooks/install/build_feed.py` | 129 | Empaqueta por rol y arma el `feed.json` |
| `hooks/install/bench/bench_maquina_limpia.py` | 290 | El banco: 12 casos contra un destino vacío |

Estado en disco tras instalar, todo bajo `~/.claude/nexus/.installed/`: `manifest.json` con
los hashes, y `cache/<version>/` con una copia íntegra para restaurar sin red. Va al
`.gitignore`: es estado de la máquina, no conocimiento.

---

## 2. Cómo probarlo a mano, sin riesgo

**Lo que no se toca.** Ningún comando de abajo escribe en tu instalación real. Los que
instalan apuntan a un destino de prueba con `--claude-dir`.

**Aviso que importa.** No corras `install.ps1` con sus valores por defecto todavía. Clonaría
el repositorio publicado, que aún no tiene el motor porque nada de esto está commiteado. El
script lo detecta y aborta sin tocar nada, pero no vale como prueba.

### 2.1 Lecturas, no escriben nada

```powershell
cd ~/.claude
python hooks/install/engine.py detect                # qué hay en esta máquina
python hooks/install/engine.py verify                # dirá "sin_manifiesto": es correcto,
                                                     # tu instalación no se hizo con el motor
python nexus/tools/check_wiring.py                   # cableado, con el intérprete (W5)
python hooks/install/bench/bench_maquina_limpia.py   # los 7 casos, en un destino temporal
```

### 2.2 Una instalación completa a un destino de prueba

```powershell
cd ~/.claude
$D = "$env:TEMP\prueba_nexus"
python hooks/install/engine.py install --source . --role dev-backend --claude-dir $D
python hooks/install/engine.py verify --claude-dir $D
```

Cambia `dev-backend` por `dev-frontend`, `datos`, o quítalo para instalar todo.

### 2.3 Romper y restaurar, que es lo que importa

```powershell
Add-Content "$D\nexus\CORE.md" "roto a mano"
Remove-Item "$D\nexus\GUIA-PUERTAS.md"
python hooks/install/engine.py verify --claude-dir $D    # debe listar 1 alterado y 1 faltante
python hooks/install/engine.py restore --claude-dir $D
python hooks/install/engine.py verify --claude-dir $D    # debe volver a íntegro
```

### 2.4 Los envoltorios de punta a punta

Necesitan un origen de git. Se arma uno local desde tu propio árbol de trabajo:

```powershell
$O = "$env:TEMP\origen_nexus"
robocopy ~/.claude $O /E /XD .git __pycache__ .nexus projects plugins solo_temporal /NFL /NDL /NJH /NJS
cd $O; git init -q; git add -A -f; git -c user.email=t@t -c user.name=t commit -qm prueba
cd ~/.claude
$env:NEXUS_REPO = $O
.\install.ps1 -ClaudeDir "$env:TEMP\prueba_ps" -Role datos
Remove-Item Env:\NEXUS_REPO
```

En bash es lo mismo con `NEXUS_REPO=$O bash install.sh --claude-dir /tmp/prueba_sh --role datos`.

### 2.5 Limpiar

```powershell
Remove-Item -Recurse -Force "$env:TEMP\prueba_nexus", "$env:TEMP\prueba_ps", "$env:TEMP\origen_nexus"
```

---

## 3. Pendientes

Ordenados por lo que rompe primero. Los tres primeros se **cerraron el 2026-09-02** y se
conservan con su diagnóstico: lo que se aprendió construyendo el arreglo vale más que la
línea que lo declara hecho.

### P-01 · RESUELTO · Archivos huérfanos entre versiones
**Cerrado el 2026-09-02. Casos B8 y B9 del banco, falsados.**

Una skill retirada en una versión nueva se quedaba en disco y `verify` decía `ok`. Ahora
`install` compara el manifiesto anterior con la lista nueva, registra la diferencia en el
manifiesto como `huerfanos`, y `verify` los reporta y baja la integridad a `drift`.

**Se borran solo con `--purgar`**, nunca por su cuenta: CORE §3 dice `deletion: propose_only`,
y el reporte de instalación los nombra para que la decisión sea visible en vez de silenciosa.

Dos cosas se aprendieron construyéndolo, y ninguna era obvia:

- **Los huérfanos se calculan comparando dos manifiestos, no barriendo el disco.** Barrer
  produciría falsos positivos con todo lo que el runtime escribe bajo `nexus/` (telemetría,
  reportes), y un detector que acusa en falso se apaga.
- **Hay que arrastrarlos.** Un huérfano detectado hoy desaparecía del manifiesto en la
  siguiente instalación, porque ya no figura en `files` de ninguna de las dos versiones, y el
  archivo quedaba en disco para siempre e invisible. Lo encontró el caso B9: la purga no
  hallaba nada que purgar.

### P-02 · RESUELTO · El caché se pisaba antes de verificar
**Cerrado el 2026-09-02. Caso B10 del banco, falsado.**

El caché se guardaba antes de comprobar si la versión nueva servía, así que cuando la entrante
declaraba la misma cadena de versión que la saliente, el único respaldo se destruía y el
rollback restauraba lo roto.

Ahora hay dos ranuras con propósitos distintos:

| Ranura | Cuándo se escribe | Para qué |
|---|---|---|
| `cache/_saliente/` | **Antes** de copiar nada, desde lo que hay instalado | El respaldo del rollback. Nombre fijo, así ninguna versión puede pisarlo |
| `cache/<version>/` | **Después** de que la verificación pase | Reparar sin red, y volver a esa versión más adelante |

Cachear algo que no se pudo verificar sería ofrecer una reparación hacia un estado roto, así
que la segunda ranura solo se escribe si la instalación quedó bien.

**Defecto de diseño que apareció al probarlo.** Con un solo veredicto de éxito, un huérfano
hacía fallar la verificación y eso disparaba un rollback: retirar una skill en la versión nueva
impedía que la actualización se aplicara. Ahora son dos veredictos separados, y solo el primero
revierte:

- `instalacion_rota`: falta un archivo de la versión entrante, alguno no coincide, el cableado
  falló o la doctrina no entró. **Esto sí revierte.**
- `huerfanos`: quedaron sobras de la versión anterior. La entrante está bien; el disco tiene de
  más. **Esto no revierte**, se reporta.

### P-03 · RESUELTO · El rollback ahora se ejecuta en cada corrida del banco
**Cerrado el 2026-09-02. Caso B10.**

Era una corrección de lo que había reportado: dije que el rollback estaba construido y estaba
escrito, no probado. Ahora el banco fuerza una actualización que falla y comprueba que la
máquina vuelva a la versión anterior con su manifiesto.

**Cómo se rompe la versión entrante, y por qué así.** Se le agrega al cableado de su
`install.py` un hook que no existe; el instalador comprueba sus scripts antes de cablear y
aborta, así que el cableado falla y la verificación no pasa.

El primer intento fue **quitar** un archivo de la versión entrante, y no servía: el motor no
borra lo que la versión nueva no trae, así que el archivo seguía en disco, el cableado
funcionaba y no había nada que revertir. Romper de verdad exige que la versión entrante
**aporte algo malo**, no que omita algo bueno. Es una trampa fácil de repetir al escribir el
próximo caso negativo.

**Falsación de los tres.** Se introdujo cada regresión por separado y el banco se puso en rojo
en el caso correspondiente, volviendo a verde al quitarla:

| Regresión introducida | Cae |
|---|---|
| Los huérfanos no se arrastran | B9 |
| No se respalda la versión saliente | B10 |
| `verify` ignora los huérfanos | B8 |

### P-04 · macOS no se ejecutó nunca
**Severidad: alta para el equipo, cero para ti hoy.**

Todo lo que este instalador afirma sobre macOS es razonamiento sobre el código. `install.sh`
pasa `bash -n` y su lógica es la misma que la de Windows, pero eso no es haberlo corrido. La
mitad del equipo va a usar Mac.

Arreglo propuesto: correr el banco y `install.sh` en una Mac del equipo antes de la Fase 1.
Es media hora de alguien con una Mac, y convierte tres supuestos en medición.

### P-05 · Hasta que esto se publique, los envoltorios no pueden instalar
**Severidad: media. Es de secuencia, no de código.**

El envoltorio busca el motor **dentro del clon**, para que cada versión se instale con el suyo.
Como nada está commiteado ni publicado, un clon del repositorio real no trae el motor y el
script aborta. Correcto, pero significa que la primera publicación tiene que llevar el motor
sí o sí, y que hasta entonces la única instalación posible es local.

Arreglo propuesto: al publicar, verificar en una máquina virgen que el clon trae
`hooks/install/engine.py` antes de avisarle a nadie.

### P-06 · La marca del smoke test se escribe en el home real, no en el destino
**Severidad: baja. Preexistente, no lo introduje.**

`hooks/install/install.py:134` fija `SMOKE_MARCA = Path.home()/".claude"/".smoke-timeout-ok"`.
Instalar a otro destino escribe igual en `~/.claude`. Ensucia poco, pero rompe el aislamiento
que el banco necesita, y en la app significa que dos instalaciones comparten una marca.

Arreglo propuesto: colgar la marca del `claude_dir` que recibe el instalador.

### P-07 · El caché crece sin límite
**Severidad: baja hoy, media con la app.**

Una copia íntegra por versión, alrededor de 1,5 MB cada una. Nadie las poda. Con
actualizaciones automáticas cada semana, en un año son decenas de copias en la máquina de cada
persona.

Arreglo propuesto: conservar las dos últimas versiones y borrar el resto al terminar un
`update` que verificó bien.

### P-08 · `verify` mira que el bloque de doctrina exista, no que esté al día
**Severidad: media.**

`engine.py:303` da por buena la doctrina si el `CLAUDE.md` contiene `NEXUS:BEGIN`. Un bloque de
una versión vieja pasa como correcto. La firma de bloque lleva versión justamente para esto.

Arreglo propuesto: comparar la versión de la firma contra la instalada y reportar desajuste.

### P-09 · RESUELTO · `uninstall` existe
**Cerrado el 2026-09-02. Caso B11 del banco.**

Quita los archivos del manifiesto, descablea con los tres instaladores (`--uninstall`, que ya
sabían hacerlo), saca el bloque de doctrina y borra el estado de instalación. **No toca** Claude
Code, el resto del `CLAUDE.md`, `settings.json` fuera de las entradas de NEXUS ni el `.nexus/`
de los proyectos; B11 lo comprueba dejando una regla ajena en el `CLAUDE.md` y verificando que
sobrevive. Sin manifiesto, descablea y saca la doctrina pero **no borra archivos**, y lo dice:
sin lista de qué es de NEXUS, borrar `nexus/` a ciegas podría llevarse algo ajeno.

`--dry-run` sigue sin existir.

### P-10 · RESUELTO · `detect` no sabía si había sesión; la app sí
**Cerrado el 2026-09-02, del lado de la app.**

`claude auth status` devuelve JSON con `loggedIn`. La cáscara lo lee y la pantalla de
instalación lo usa: si no hay sesión lanza `claude auth login`, sondea cada tres segundos hasta
diez minutos, y deja continuar sin sesión, porque NEXUS no la necesita para instalarse. Si el
comando no responde se declara "no comprobado" en vez de adivinar.

### P-11 · Nada verifica el paquete descargado
**Severidad: media. Es Fase 2, se anota para no perderlo.**

`install --package` acepta cualquier zip. El `feed.json` ya trae `sha256` por paquete y
`build_feed.py` sabe firmar con `minisign`, pero el motor todavía no compara nada.

Arreglo propuesto: al llegar la Fase 2, `--package` exige el hash del feed y rechaza si no
coincide.

### P-12 · Rutas largas y permisos en Windows, sin probar
**Severidad: baja.**

El motor usa `shutil.copy2` y `pathlib`, sin tratamiento del límite de 260 caracteres ni de
archivos de solo lectura. Las rutas de NEXUS son cortas y hoy no ha fallado, pero la
instalación en el perfil de un dominio con carpetas redirigidas es otro escenario.

Arreglo propuesto: probarlo en una máquina del dominio antes del piloto de la Fase 5.

---

### P-14 · La app y la terminal pueden elegir Python distintos, y recablean todo al reinstalar
**Severidad: alta. Medido el 2026-09-02 al abrir la app empaquetada.**

En esta máquina conviven dos intérpretes y el orden de búsqueda decide cuál gana:

| Nombre | Versión | Ruta |
|---|---|---|
| `python3` y `py` | 3.14.3 | el de la carpeta del usuario |
| `python` | 3.12.2 | `C:/Python312/python.exe` |

Los hooks están cableados hoy con 3.12. La app probaba `python3` primero, así que instalar
desde ella habría recableado los 18 hooks a 3.14, y volver a instalar desde la terminal los
habría devuelto a 3.12. Ninguno de los dos avisa: `install.py` escribe `sys.executable`, y es
correcto en ambos casos por separado.

Nadie lo habría notado hasta que uno de los dos intérpretes desapareciera o cambiara, y
entonces el enforcement se apaga en silencio. Es la misma familia del defecto que motivó `W5b`.

**Segundo hallazgo, misma tarde.** `python3` y `py` en el PATH de Windows **no son Python**: son
lanzadores de la Tienda o del Python Install Manager que arrancan el intérprete real como
proceso hijo. La bandera que oculta la consola se aplicaba al lanzador y el hijo abría la
suya: cada cambio de vista mostraba una ventana negra titulada "python". Ahora la app busca un
`python.exe` real en disco (instalación de sistema, luego de usuario, la versión mayor) y solo
al final prueba nombres del PATH, con `python` antes que los lanzadores. Se resuelve una vez
por corrida.

**Mitigado, no resuelto.** La app ahora lee el intérprete del manifiesto de la instalación
existente y solo prueba el PATH si no hay manifiesto. Eso la vuelve consistente con lo que ya
está instalado, pero no arregla la causa: mientras la app dependa del PATH, depende de algo que
no controla. La solución es empaquetar un Python propio, que es la decisión D3 del plan y sigue
sin construirse.

**Falta:** un caso en el banco que ponga dos intérpretes en el PATH y compruebe cuál termina
cableado.

### P-15 · Un manifiesto sin archivos reportaba "Íntegro 0/0"
**Severidad: media. Visto en la app el 2026-09-02, ya corregido.**

Apareció al falsar P-14 con un manifiesto de prueba en blanco: la app mostró la pill verde
"Íntegro" sobre un contador `0 / 0`. Es una verdad vacía. No se comparó nada, y decir "ok" ahí
se lee como tranquilidad, que es peor que no decir nada.

`verify` ahora devuelve un estado propio, `manifiesto_vacio`, con su explicación. Falsado en
ambos sentidos: con el manifiesto en blanco da `manifiesto_vacio` y `ok: false`; con uno real
sigue dando `ok`.

**Falta:** un caso en el banco. Los estados de `verify` ya son cuatro (`ok`, `drift`,
`sin_manifiesto`, `manifiesto_vacio`) y ninguno tiene prueba propia salvo los dos primeros.

### P-13 · Resueltos el 2026-09-02, tras construir la app

Tres huecos que aparecieron al conectar el motor con la interfaz y ya están corregidos. Se
listan porque el banco todavía no los cubre con un caso propio.

- **`verify` no reportaba el cableado si faltaba el manifiesto.** Devolvía temprano, y una
  instalación vieja no podía ver el estado de su enforcement, que es justo lo que más
  necesita mirar. Ahora mide los hooks siempre y distingue `sin_manifiesto` de `drift`.
- **`verify` comparaba contra el cableado del motor que corre, no del NEXUS instalado.** En la
  app son versiones distintas: el motor va empaquetado y puede ser más nuevo que lo que hay en
  disco. Acusaba de "hook sin cablear" a una instalación sana cuya versión no declara ese hook
  todavía. Ahora lee el cableado del `install.py` instalado, con el del motor como respaldo.
- **El motor no sabía clonar.** Solo aceptaba un directorio o un zip, así que traer el
  framework vivía únicamente en los scripts, y la app habría necesitado su propia copia de esa
  lógica. Se agregó `--repo <url>`.

**Pendiente:** los tres necesitan su caso en el banco, o volverán sin que nadie lo note.

---

## 4. Lo que sí está medido

Para que la lista de arriba no dé una impresión equivocada, esto es lo que se ejecutó y pasó:

| Verificación | Resultado |
|---|---|
| Banco de máquina limpia, 12 casos | 12/12 en Windows |
| Feed: consultar, aplicar, rechazar hash alterado | B12 |
| Desinstalar sin tocar lo ajeno | B11 |
| Huérfanos: detectar, reportar y purgar | B8 y B9, falsados |
| Rollback de un update que no verifica | B10, falsado |
| Instalación limpia sobre destino vacío | 297 archivos, íntegra |
| Detección de alteración y de borrado | Ruta exacta en ambos |
| Restauración | Vuelve al hash del manifiesto |
| Filtrado por pack de rol | 23 de 33 skills, núcleo intacto |
| Los dos envoltorios, de punta a punta | Manifiestos idénticos byte a byte |
| Rama de error, origen sin motor | Falla limpio, no toca el destino |
| B7 falsado con una regresión real | Se pone en rojo y vuelve a verde |
| Instalación desde un paquete del feed | Íntegra |
