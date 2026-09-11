# EVAL: una máquina con el pipeline corrido y NEXUS Desktop en «0 proyectos»

**Fecha:** 2026-09-10 · **Pide:** architect ("si se pasa nexus-desktop a más miembros del equipo y
no muestra lo que se tiene cuando ya se corrió el pipeline, será un fracaso; todo lo que nexus haga
se debe reflejar en nexus-desktop") · **Estado:** causa reproducida en la máquina del architect;
falta la salida de la máquina del líder (§4) para confirmar cuál de las tres causas le tocó.
Diseño que lo origina: `nexus/DESIGN_desktop-al-dia.md` §1.3 y §3.4.

---

## 1. Lo que se vio

El líder del equipo instaló la app. El instalador de Windows dijo «Another installation is in
progress» (§5). Tras instalar, corrió el pipeline de NEXUS en un repositorio y abrió la app:
«0 proyectos con NEXUS en esta máquina · índice recién» y «El índice existe pero no tiene
proyectos. Reindexa para volver a leerlos».

## 2. Cómo decide la app qué proyectos hay

La app no busca repositorios en el disco. Lee `~/.claude/nexus/registry_of_projects.yaml`
(`src-tauri/src/indice/mod.rs#reindexar`) y, por cada entrada, indexa su `repo_root` si tiene
`.nexus/`. Un repositorio entra a ese registro en un solo lugar: el paso P.6 de
`nexus-inventory`, que corre `nexus/tools/registry.py alta`. Si P.6 no corre, el pipeline deja
todo su conocimiento en el repositorio y la app no lo ve nunca.

El motor que instala y actualiza NEXUS **no** borra el registro: `engine.py#_copiar` lo trata
como estado de la máquina y lo conserva si pesa más de 50 bytes. La hipótesis «la actualización
borró los proyectos registrados» queda descartada con esa lectura del código.

## 3. Las causas, reproducidas

**La primera, en una instalación limpia (la del líder).** El motor deja el registro vacío como
`projects: []` (`engine.py#REGISTRY_VACIO`). `registry.py alta` anexaba el proyecto debajo de esa
línea; el resultado no es YAML válido, la herramienta se negaba a escribirlo, y P.6 lo trata como
aviso y sigue. Reproducido con el texto literal del motor: `registry.py alta` → exit 1, «lo escrito
no valida; no se reemplazo el registry». **En una máquina recién instalada ningún proyecto quedaba
registrado, nunca.** Corregido en f3fe354, con la prueba `test_registry.py` R5.

**La segunda, en la máquina del architect.** Medido el 2026-09-10 sobre `C:/Proyectos_MOFV`:

| | cuántos |
|---|---|
| repositorios con `.nexus/` | 38 |
| de ellos en el registro | 24 |
| con pipeline completo (`_state.yaml` + `inventory.yaml`) y **nunca** registrados | 13 |
| registrados con una ruta que ya no existe (`Agents Template` → `Agents_Template`) | 1 |

Ninguno de los 13 aparece jamás en la historia de git del registro (`git log -S` por su id: 0
resultados), y todos se inventariaron después del 2026-05-25, cuando P.6 ya estaba en la skill
(f15a8e3). La causa no es una versión vieja: **el alta depende de que el modelo ejecute un paso
dentro de una skill larga, y se lo saltó en 13 de 37 corridas**. La máquina del líder tiene
una sola corrida; con esa proporción, que la app viera 0 era lo esperable.

Arreglado en a38ee71, aprobado por el architect: `bitacora.py append`, que corre al cerrar cada una
de las 24 skills que producen conocimiento, da de alta el repositorio si falta, con el candado
global de P.6; si su `project_id` ya está registrado en otra ruta viva, es un clon y no se mueve.
`bitacora.py registrar --repo <ruta>` hace lo mismo a pedido. En esta máquina recuperó 9 repos
(ab76579) y la app los leyó sola.

## 4. Lo que el líder debe correr

Desde la carpeta de instalación de la app (o `where app.exe`), y pegar la salida:

```
app.exe --version
app.exe --indice-estado
type %USERPROFILE%\.claude\nexus\registry_of_projects.yaml
echo %NEXUS_CLAUDE_DIR%
dir <ruta del repo>\.nexus\_state.yaml
```

Cómo se lee, con la app 0.3.0 (`--indice-estado` trae los campos nuevos):

| salida | causa | remedio |
|---|---|---|
| `registry_existe: false` | la app lee otra carpeta de NEXUS que la que usa Claude Code | definir `NEXUS_CLAUDE_DIR` con la carpeta correcta, o reinstalar NEXUS desde la app |
| `registry_proyectos: 0` | el alta falló (§3, primera causa) | actualizar NEXUS y correr `python %USERPROFILE%\.claude\nexus\tools\bitacora.py registrar --repo <ruta>`; la app lo lee sola |
| el repo en `sin_nexus` | registrado con una ruta distinta a la real | el mismo `registrar` desde la ruta real: corrige la entrada |

Con la app 0.2.0 esos campos no existen; `app.exe --indexar` sí, y su `proyectos_saltados` con
su `hallazgos` distingue la tercera causa.

## 5. «Another installation is in progress»

Es Windows Installer, no la app: permite una sola instalación a la vez. Sale cuando otro
`msiexec` sigue vivo — la desinstalación de la versión anterior que el propio MSI lanza al
actualizar, una actualización de Windows, o el instalador abierto dos veces. Se espera a que
termine, o se cierra `msiexec.exe` en el Administrador de tareas, y se vuelve a correr el MSI.
Queda documentado en el README de la app, §2.

## 6. Lo que la app hace desde 0.3.0

- Al abrirla y cada 5 minutos reindexa sola los proyectos cuyo conocimiento cambió (commit,
  `.nexus/` o `docs/bugs/`), y la pantalla abierta se renueva sin salir de ella.
- La lista vacía dice qué registro leyó, cuántos proyectos trae y cuáles no tienen `.nexus/`.

Con el framework que trae f3fe354 y a38ee71, el alta ya no falla ni depende del modelo. Para que
el líder lo tenga hay que publicar el framework y el MSI 0.3.0 en el canal del equipo; mientras
tanto, su proyecto necesita el `registrar` de §4 una vez.
