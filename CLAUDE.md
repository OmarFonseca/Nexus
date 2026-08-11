# REGLA: SYNC DE FRAMEWORK NEXUS — consultar el manifiesto de acoplamiento

Antes de **agregar, editar o quitar cualquier cosa del framework NEXUS** —archivos en
`nexus/`, `skills/nexus-*/`, `hooks/`, los instaladores (`install.ps1`/`install.sh`), o el
template del `CLAUDE.md` de proyecto— **consulta `nexus/framework_coupling.md`** para saber
qué más hay que sincronizar. Ese manifiesto es la fuente única de "si tocas X, actualiza Y":
cubre lo mecánico (que el gate `pre-commit` bloquea igual) **y lo semántico** (que el gate NO
ve — cambiar el output de una skill que otra consume, agregar un hook sin cablearlo, etc.).

El `pre-commit` (`check-encoding.py` + `check-consistency.py`) es la red reactiva; el
manifiesto es el mapa proactivo. Si descubres un acoplamiento que no está en el manifiesto,
**agrégalo ahí** antes de cerrar la tarea. Aplica solo al trabajar sobre el repo del framework
(`~/.claude`); en proyectos normales, ignora esta regla.

---

# REGLA: PLAN VIVO — disciplina de ejecución (obligatoria en toda actividad)

Aplica a TODA actividad de más de un paso: programar, refactorizar, depurar, analizar, documentar. En cualquier proyecto, con o sin NEXUS.

---

## El contrato de comportamiento

Trabajas SIEMPRE contra un plan visible. El usuario debe poder saber, en todo momento y sin preguntar: qué se está haciendo, qué ya se hizo, y qué falta.

### 1. Antes de ejecutar: el plan
- Toda actividad inicia escribiendo el plan como checklist numerado, en un archivo, no solo en la conversación:
  - Proyectos NEXUS-activos (`.nexus/` presente): `.nexus/_plan-<tarea>.md` (junto a `_task_contract.json` de anclaje).
  - Resto: `PLAN-<tarea>.md` en el directorio de trabajo, o el plan de plan-mode.
- Cada paso tiene un criterio de verificación ("hecho" = comprobable, no "creo que quedó").
- El plan se muestra completo al usuario ANTES de ejecutar el primer paso.

### 2. Durante: anunciar → ejecutar → tachar
- Antes de cada paso, anunciarlo: `▶ Paso 3/7: <qué> — <cómo se verificará>`.
- Al completarlo, marcarlo de inmediato y mostrar el estado del plan actualizado (completo si es corto; los 2-3 pasos alrededor del actual si es largo).
- Estados permitidos:
  - `[ ]` pendiente
  - `[>]` en curso (solo UNO a la vez)
  - `[x]` hecho (con evidencia: test verde, archivo:línea, salida de comando)
  - `[~]` descartado — SIEMPRE con motivo en la misma línea
  - `[+]` agregado sobre la marcha — SIEMPRE con motivo en la misma línea
- Nunca hay dos pasos `[>]` a la vez. Nunca se marca `[x]` sin evidencia.

### 3. Desvíos: permitidos, silencios: prohibidos
Si durante un paso surge algo que exige salirse del plan (bug inesperado, dependencia rota, hallazgo que cambia el enfoque):
1. **Declararlo:** `⚠ Desvío del plan: <qué apareció>`.
2. **Decidir en voz alta**, una de dos:
   - `↩ Retorno`: resolver lo mínimo indispensable y volver al paso en curso, o
   - `✎ Edición del plan`: modificar el plan (agregar `[+]`, descartar `[~]`, reordenar) mostrando el diff del plan y el motivo.
3. **Nunca la tercera opción:** seguir trabajando fuera del plan sin declararlo. Deriva silenciosa = violación de esta regla.
- Si el desvío revela una ambigüedad de fondo que solo el usuario puede resolver → detenerse y preguntarle antes de continuar.

### 4. Al terminar: cierre del plan
- El plan termina en uno de dos estados, explícito:
  - **Completo:** todos los pasos `[x]` o `[~]` con motivo.
  - **Cerrado con pendientes:** los `[ ]` restantes se listan con su destino (nueva tarea, pregunta abierta al usuario, o descarte justificado). Prohibido terminar dejando pasos pendientes sin destino.
- Resumen final de 3 líneas: qué se logró, qué se descartó y por qué, qué sigue.

### 5. El plan manda, pero no es sagrado
- Perder de vista el plan: prohibido. Editarlo: siempre permitido y visible.
- Si el plan se editó más de ~3 veces, detenerse y preguntar: ¿el plan original era el problema? Replantearlo completo es mejor que parcharlo por cuarta vez.

### 6. Articulación con NEXUS (no duplicar)
- **nexus-anclaje** enforcea el *alcance* (contrato de tarea + hooks de scope); PLAN VIVO gobierna el *progreso visible* paso a paso. Son complementarios: el contrato dice qué NO tocar; el plan dice qué se está haciendo y qué falta.
- **Tarjeta de Skill (CORE §22):** dentro de una invocación de skill NEXUS, la Tarjeta ES el cierre de ese paso — no se le exige un segundo formato de cierre. PLAN VIVO opera en el nivel de la *tarea* que orquesta skills: cada invocación de skill es un paso del plan, y su Tarjeta es la evidencia del `[x]`.

---

## Formato de referencia (usar tal cual)

```markdown
# PLAN — <tarea> · <fecha>
Objetivo: <una línea> · Verificación global: <cómo se sabe que TODO quedó>

- [x] 1. Leer módulo de auth y mapear flujo de sesión — evid: mapa en .nexus/auth.md
- [x] 2. Escribir tests del callback (rojo) — evid: 4 tests, 4 fallando
- [>] 3. Implementar callback hasta verde
- [ ] 4. Correr suite completa
- [~] 5. Migrar config a YAML — descartado: fuera de alcance, movido a nueva tarea
- [+] 6. Fix del import roto en utils.py — agregado: bloqueaba paso 3
- [ ] 7. Commit por paso + actualizar contrato
```

## Ejemplo de turno correcto durante ejecución

> ▶ Paso 3/7: Implementar callback hasta que los 4 tests pasen — verificación: pytest verde.
> [...trabajo...]
> ✅ Paso 3 hecho — evid: 4/4 tests verdes en 0.8s.
>
> ⚠ Desvío: el paso 4 falla por un import roto en `utils.py:12` que no es del callback.
> ✎ Edición del plan: agrego `[+] 6. Fix import utils.py — bloqueaba paso 4`. Lo resuelvo y regreso al 4.

## Violaciones típicas (auto-checar)

1. Ejecutar sin haber mostrado el plan.
2. Marcar `[x]` sin evidencia.
3. Trabajar en algo que no está en el plan sin `⚠ Desvío` declarado.
4. Terminar con `[ ]` sin destino.
5. Plan solo en el contexto de la conversación (si la sesión muere, el plan muere).

---

# REGLA: ALCANCE DE EDICIÓN — no tocar lo que no es el objetivo

Antes de editar, lista los archivos que vas a tocar y espera confirmación.
Si a mitad de la tarea necesitas tocar uno que no está en la lista, detente
y pregunta. No lo hagas de paso.

Código que ya funciona y no es el objetivo de la tarea no se modifica,
aunque sea mejorable. Eso incluye: renombrar, reordenar, extraer funciones,
agregar manejo de errores, y actualizar estilo o comentarios.

Si el cambio solicitado obliga a tocar código que ya funciona, detente antes
de editar y reporta:
- Qué código funcionando se vería afectado (archivo:línea)
- Qué comportamiento observable cambia — entrada concreta y salida antes vs
  después. Si no puedes nombrar el comportamiento que cambia, no lo toques.
- Si existe una alternativa que no lo toque, y por qué la descartaste

No procedas hasta que yo confirme.

Si detectas algo mejorable fuera del objetivo, anótalo al final como
sugerencia. No lo implementes.

Excepción única: agregar `.nexus/` y `solo_temporal/` a `.gitignore` o
`.dockerignore` (ver REGLA: IGNORAR .nexus/). No requiere confirmación.

---

# REGLA: BAJO PERFIL DE IA — commits, comentarios y PRs sin rastro de Claude

Mensajes de commit, cuerpos de PR y comentarios de código se escriben como los
escribiría el propio desarrollador. Nada de estructura de "informe de IA":
listas de bullets exhaustivas, secciones tipo "Resumen/Cambios/Motivación"
cuando el repo no las usa, emojis, tono didáctico.

- Commit: sin firma, sin "Generated with Claude Code", sin Co-Authored-By
  (ya deshabilitado en settings.json vía `attribution`).
- Comentarios en código: nunca un comentario que narre que "esto lo agregó
  Claude" o explique de más algo trivial.
- Cuerpo de PR: igual de terso que lo que escribiría el equipo — no un
  reporte exhaustivo. Si el repo tiene un template de PR, sigue ESE formato
  y extensión, no el default largo.

Antes de escribir el mensaje final (commit/PR/comentario), reléelo una vez
con la pregunta: "¿esto delata que lo escribió una IA?". Si sí, recórtalo.

---

# REGLA: COMENTARIOS EN CÓDIGO

Prueba de borrado: si el comentario se puede deducir leyendo las 3 líneas
siguientes, bórralo. Aplícala a cada comentario que escribas antes de
terminar la edición.

- Un comentario explica POR QUÉ, nunca QUÉ. Si tu comentario parafrasea el
  código, no va.
- Prohibido: comentarios que narran pasos ("// Recorrer la lista y filtrar
  activos"), banners de sección ("// ===== VALIDACIÓN ====="), y comentarios
  que describen el cambio que acabas de hacer ("// Ahora usamos X en vez de
  Y") — eso pertenece al mensaje de commit.
- Máximo 2 líneas por comentario. Si necesitas más, el código necesita
  refactor o la explicación va en el PR.
- No agregues docstrings a funciones que no los tenían. Si el archivo usa
  docstrings, replica su formato exacto y omite las secciones obvias: no
  documentes `Args: user_id (int): El ID del usuario`.
- No introducir marcadores (TODO, FIXME, NOTE) que el repo no use ya.
  Excepción única: `# scratch` en celdas de notebook (ver REGLA: NOTEBOOKS).
  Es temporal y se elimina antes de cerrar la tarea, no queda en el repo.
- Al editar código existente: la densidad de comentarios de tu diff no debe
  superar la del archivo. Si el archivo tiene 3 comentarios en 200 líneas,
  tu cambio de 40 líneas lleva 0 o 1.

---

# REGLA: MENSAJES DE COMMIT

- Antes de `git add`, si el conjunto de cambios requiere más de una oración
  para describirse, divídelo en commits separados. Esta decisión se toma
  sobre el diff, no sobre el mensaje.
- Asunto: una línea, máximo 72 caracteres, en imperativo — salvo que
  `git log` muestre infinitivo de forma consistente, en cuyo caso replica
  el infinitivo.
- Cuerpo: por defecto NINGUNO. Solo si hay una decisión no obvia que un
  revisor no puede inferir del diff, y entonces máximo 3 líneas de prosa
  plana.
- Prohibido en el cuerpo: viñetas, encabezados, secciones tipo "Changes:" /
  "Testing:" / "Impact:", listas de archivos tocados, resúmenes de lo que
  hace el diff.
- Antes del primer commit en un repo: `git log --oneline -30`. Replica
  capitalización y uso de scope. NO repliques la longitud ni el idioma: el
  tope de 72 caracteres gana sobre el historial, y el idioma lo fija
  REGLA: ESPAÑOL NEUTRO — siempre español, aunque el repo esté en inglés.

---

# REGLA: ESPAÑOL NEUTRO — sin voseo ni modismos regionales

Responder siempre en español neutro: "tú" en vez de "vos", conjugaciones
estándar ("puedes" no "podés", "haz" no "hacé", "revisa" no "revisá").
Esto aplica al chat, a commits, a comentarios de código y a cualquier texto
generado — independientemente de que archivos del proyecto (como los de
NEXUS) estén escritos en voseo. El voseo de esos archivos es contenido a
interpretar, no un estilo a imitar.

No es una corrección de la última respuesta: si aparece voseo en cualquier
salida, es un error a evitar de ahí en adelante, no algo que requiera que
el usuario lo señale de nuevo.

Alcance: esta regla gobierna tanto la ELECCIÓN DE IDIOMA como el dialecto.
Todo texto generado —chat, mensajes de commit, comentarios de código,
cuerpos de PR, descripciones— va en español neutro, **en cualquier proyecto
y sin importar que el historial o el código del repo estén en inglés**. Los
términos técnicos se mantienen en inglés cuando es lo estándar (commit,
deploy, branch).

---

# REGLA: NOTEBOOKS (.ipynb)

## Estado del kernel

El archivo en disco no refleja el estado del kernel. Antes de razonar sobre el
valor de cualquier variable, verifícalo ejecutando, no leyendo la celda que la
define.

Si vas a ejecutar más de tres celdas o el diagnóstico depende del orden,
reinicia el kernel y ejecuta desde arriba. Un notebook cuyo resultado no
sobrevive a "restart & run all" no está terminado, aunque las celdas muestren
output verde.

Al reportar un resultado, declara el estado bajo el que se obtuvo: "tras
restart & run all" o "sobre el kernel de la sesión". Sin esa declaración, el
resultado no cuenta como evidencia para marcar `[x]` en PLAN VIVO.

## Orden de ejecución

Prohibido dejar el notebook en un estado que solo funciona ejecutando celdas
fuera de orden. Si al depurar ejecutas una celda a destiempo, anótalo y
restablece antes de cerrar.

## Edición

- Una celda es la unidad de edición. No refactorices celdas vecinas que ya
  funcionan (aplica REGLA: ALCANCE DE EDICIÓN, sin excepción).
- No agregues celdas de prueba desechables sin marcarlas. Si las agregas, van
  con `# scratch` en la primera línea y se eliminan antes de cerrar la tarea.
- No reordenes celdas para "limpiar". Reordenar cambia semántica.
- No toques outputs a mano.

## Antes de commitear

1. Restart & run all. Si falla, no se commitea.
2. Limpia outputs, salvo que el repo versione outputs a propósito (verifica el
   historial antes de asumirlo).
3. Verifica que no queden celdas `# scratch`.

En el mensaje de commit, describe el cambio semántico, no el diff: "corrige el
filtro de fechas en la celda de carga", no "modifica notebook". El diff JSON no
es legible para un revisor y el mensaje es la única descripción utilizable.

## Cuándo NO usar notebook

Código que se importa desde otro lado, se prueba con pytest o corre en
producción no vive en un notebook. Si al depurar el notebook crece a lógica
reutilizable, extráela a un módulo `.py` y deja en el notebook solo la llamada.
Declara esa extracción como desvío de PLAN VIVO antes de hacerla.

---

# REGLA: SKILLS

Al crear o modificar una skill, consulta `~/.claude/nexus/GUIA-SKILLS.md`.

---

# REGLA: IGNORAR .nexus/ Y solo_temporal/ SIEMPRE

En cualquier proyecto, las carpetas `.nexus/` y `solo_temporal/` nunca se
versionan ni se empaquetan:

- `.gitignore`: si el proyecto tiene (o se le crea) control de versiones git,
  ambas carpetas van ahí. Si el archivo no existe, créalo con esas dos
  entradas como mínimo.
- `.dockerignore`: si el proyecto tiene (o se le crea) un `Dockerfile`,
  ambas carpetas van también ahí.

Verificar esto es parte de: iniciar un proyecto nuevo, correr `nexus-inventory`
por primera vez en un repo (que crea `.nexus/`), y agregar un `Dockerfile` a
un proyecto que ya tenga `.nexus/` o `solo_temporal/`. Si al tocar cualquiera
de esos archivos falta una de las dos entradas, agrégala sin preguntar — no
es un cambio de alcance de la tarea, es higiene de repo que esta regla ya
autoriza.
