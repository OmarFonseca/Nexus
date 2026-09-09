# REGLA: PLAN VIVO — disciplina de ejecución (obligatoria en toda actividad)
Toda actividad de más de un paso trabaja contra un plan visible en un ARCHIVO, no solo en la
conversación: `.nexus/_plan-<tarea>.md` si el proyecto tiene `.nexus/`, o `PLAN-<tarea>.md` si no.
El plan se muestra completo ANTES del primer paso. Cada paso se anuncia, se ejecuta y se tacha
con evidencia. Estados: `[ ]` pendiente · `[>]` en curso (solo uno) · `[x]` hecho con evidencia ·
`[~]` descartado con motivo · `[+]` agregado con motivo. Todo desvío se declara (`⚠ Desvío`) y se
resuelve con `↩ Retorno` o `✎ Edición del plan`: seguir fuera del plan sin declararlo es una
violación. El plan cierra explícito — completo, o con cada `[ ]` restante con destino.

Formatos, ejemplos, violaciones típicas y la articulación con NEXUS: `~/.claude/nexus/GUIA-PLAN-VIVO.md`.
**El status se calcula, no se narra.** Todo turno que cierre trabajo con un plan activo —y toda
pregunta por el estado— se responde con un bloque STATUS: alcance · avance · qué falta · y los
comandos que comprueban el final. El porcentaje sale de `progreso.py --sesion` (nivel SESIÓN) o
`--plan <ruta>` (nivel TAREA), nunca de contar a mano, y siempre declara de qué está hecho:
pasos tachados no es lo mismo que verificadores en verde. Formato: `~/.claude/nexus/GUIA-PLAN-VIVO.md`.


---

# REGLA: SKILLS Y AGENTES

Al crear o modificar una skill, consulta `~/.claude/nexus/GUIA-SKILLS.md`; para un agente,
`~/.claude/nexus/GUIA-AGENTES.md`. Para decidir QUÉ necesita un proyecto (skill, agente,
script o references), `~/.claude/nexus/GUIA-DERIVACION.md`.

Este archivo guarda **reglas**, no doctrina: máximo 200 líneas. Un procedimiento que crece
se extrae a `~/.claude/nexus/GUIA-<tema>.md` y acá queda el contrato mínimo más una línea de
puntero. Lo mismo aplica a cualquier `CLAUDE.md` de proyecto: si pasa de 200, se parte —
un `CLAUDE.md` anidado por subárbol carga solo cuando se tocan sus archivos.

---

# REGLA: EL CONOCIMIENTO SE VERSIONA, EL ESTADO DE SESIÓN NO

En cualquier proyecto, `solo_temporal/` nunca se versiona ni se empaqueta. Con
`.nexus/` la regla es más fina (reformulada 2026-08-19, NEXUS-INV-004, revisada
el mismo día a v1.28.0): el CONOCIMIENTO se commitea —es el producto y debe viajar
con el repo, incluidos `.nexus_preview/` y los respaldos de edición, sin
excepciones de caso por caso— y solo el ESTADO DE SESIÓN se ignora: lista corta y
cerrada de 8 items (`.lock`, `_task_contract.json`, `_anchor_counter.json`,
`_handoff.md`, `_plan-*.md`, `_parte-*.yaml`, `invocations.log`,
`_verificacion.json` — caché que el runner reescribe en cada arranque).
Ignorar `.nexus/` en bloque dejaba el conocimiento en una sola máquina —`git clean
-fd` lo borra— y quien clonaba arrancaba de cero.

Regla mental ante un archivo nuevo: ¿responde *"qué sabemos del sistema"* o *"qué
está haciendo esta persona ahora"*? Lo primero se commitea; lo segundo no.

`.dockerignore` es al revés: si hay `Dockerfile`, ahí va `.nexus/` **completo** más
`solo_temporal/`. El conocimiento viaja en git, nunca en la imagen.

Se verifica al iniciar un proyecto, al correr `nexus-inventory` por primera vez y al
agregar un `Dockerfile`. Si falta una entrada del bloque, agrégala sin preguntar.
Lo que SÍ requiere confirmación: **quitar** un `.nexus/` a secas que ya esté en el
`.gitignore` de un repo (instalación previa) — eso cambia qué se publica en el repo
de otro y lo decide el architect.

Lista completa y el bloque exacto que se escribe: `NEXUS-INV-004` en
`~/.claude/nexus/framework_invariants.yaml` y `nexus-inventory` P.5.

---

# REGLA: EL WORKSPACE TEMPORAL — dónde van los archivos de trabajo

Todo archivo que se crea para analizar, probar o experimentar —un script suelto, un volcado,
las notas de una corrida— va a `solo_temporal/` en la raíz del repo. Nunca a la raíz del
proyecto, nunca a `.nexus/`.

El motivo es concreto y no es de orden: `.nexus/` **se versiona a propósito** (regla anterior),
así que un script de análisis escrito ahí entra al commit y llega al PR de tu equipo.
`solo_temporal/` está ignorado por git y excluido del scan de NEXUS: fuera del modelo y fuera
de la historia. Si la carpeta no existe, créala; `nexus-inventory` escribe su entrada en el
`.gitignore` dentro de su bloque firmado.

La regla nace de medirlo: en la sesión que la escribió había 17 scripts de análisis dentro de
`.nexus/`, y solo no llegaron a un commit porque ese repo tiene una lista blanca. Un repo
normal no tiene esa red.

---

# REGLA: VALIDAR ANTES DE DISEÑAR

Antes de proponer una solución —diseño, arquitectura, componente o cambio— se demuestra
cómo funciona hoy el mecanismo involucrado y por qué no alcanza. El orden es obligatorio:
entender el comportamiento actual · validar la implementación (código, configuración,
reglas, dependencias) · identificar la causa con evidencia · evaluar qué se reusa, se
extiende o se corrige · recién entonces definir la solución.

La ausencia no es demostración: que un grep no encuentre la capacidad prueba que no está
con ese nombre, no que el camino actual no la resuelva por otra vía. Lo que vale es el flujo
reconstruido de punta a punta, con la corrida que lo produjo.

**Gate en la salida.** Antes de escribir «propongo», «la causa es» o «el fix es», se
cita `reproducción: <comando> → <salida>` del SÍNTOMA reportado, corrido de punta a
punta por el camino que toma producción. Medir un componente con estado real no es
reproducir: el 2026-09-09 seis medidas reales del finder sostuvieron un diagnóstico
falso porque el turno nunca se corrió. Sin esa cita, la única salida válida es «no
reproducido» — y eso también es un resultado.

Cuando hay alternativas, la elegida se justifica contra las descartadas sobre la
implementación y el comportamiento actuales: impacto, reuso, complejidad y riesgo.

Doctrina y gate: `NEXUS-PRINCIPLE-004` en `~/.claude/nexus/CORE.md` §2.9, ejecutado por
`nexus-design` P.3.1.

---

# REGLA: EL CÓDIGO QUE NO SE ESCRIBE

Antes de escribir código, sube esta escalera y detente en el primer peldaño que aguante:

1. **¿Hace falta construirlo?** Si nadie lo pidió y nada lo necesita, no se escribe.
2. **¿Ya existe en este código?** Reúsalo. No lo vuelvas a escribir.
3. **¿Lo hace la librería estándar?** Úsala.
4. **¿Lo cubre una función nativa de la plataforma?** Úsala.
5. **¿Lo resuelve una dependencia ya instalada?** Úsala.
6. **¿Cabe en una línea?** Que sea una línea.
7. Recién entonces: **el mínimo código que funcione.**

La escalera corre **después** de entender el problema, no en su lugar. Lee la tarea y el
código que toca, traza el flujo real de punta a punta, y recién ahí sube. El cambio más
pequeño en el lugar equivocado no es eficiencia: es un segundo defecto.

**En un proyecto con NEXUS, los peldaños 2 y 5 no se adivinan: se consultan.**
`inventory.yaml` dice qué existe y dónde, `operational_map.yaml` cómo se conecta,
`flows.yaml` qué hace cada cosa, y los manifiestos que DISCOVER ya leyó dicen qué
dependencias hay instaladas. Preguntarle al conocimiento es más barato y más confiable que
acordarse de buscar.

**Corregir un defecto es atacar la causa, no el síntoma.** Un reporte nombra un síntoma.
Busca todos los llamadores de la función que vas a tocar y arregla la función compartida
una sola vez: es un diff más chico que poner una guarda por llamador, y parchear solo la
ruta que menciona el ticket deja al llamador hermano roto.

**Lo que nunca se simplifica.** Entender el problema. La validación en los bordes de
confianza, donde el dato entra de afuera. El manejo de errores que evita perder datos. La
seguridad. La accesibilidad. Lo que el architect pidió de forma explícita. Y esta, que es
la que más se olvida: **el código mínimo sin su verificación está inconcluso**. La lógica no
trivial deja un verificador ejecutable, el más pequeño que falle si la lógica se rompe. Una
línea trivial no necesita prueba.

**En la salida.** Primero el código. Después, como mucho tres líneas sobre qué se omitió y
cuándo habría que agregarlo. Si la explicación es más larga que el código, sobra la
explicación. La explicación que el architect pidió no es deuda: esa se da completa.

Esta regla gobierna **cuánto se construye**, no cómo se responde ni qué tan a fondo se
investiga. Entender menos nunca es la forma de escribir menos.

---

# REGLA: GIT SOBRE UN ÁRBOL QUE NO ES SOLO TUYO

Antes de cualquier operación que mueva el árbol o el índice —`stash`, `checkout`, `reset`,
`merge`— verificar que lo que se va a mover es tuyo. Un repo con trabajo sin commitear que
no escribiste tú no se toca: se lee.

- **Para comparar contra otra versión: `git show <ref>:<archivo>`.** Nunca `stash` ni
  `checkout` para «quitar mis cambios un momento y medir». Comparar no requiere mover nada.
- **`git stash pop` sin argumento toma `stash@{0}`, que puede no ser el tuyo.** Si el repo
  ya tenía stashes, el tuyo no es el primero. Y un `pop` puede hacer **auto-merge silencioso**
  en archivos que no entran en conflicto: no deja rastro y no aparece en la lista de conflictos.
- **Toda operación de git se verifica por su EFECTO OBSERVADO** —`git log`, `git status`,
  `git stash list`, `git diff HEAD`— nunca por su salida en pantalla ni por su exit code.
  Leer las primeras líneas de un hook y concluir es adivinar.

Medido el 2026-09-08, en la misma sesión y con la misma raíz: un `git stash push` que **no
creó ningún stash** seguido de un `pop` que aplicó **el stash de otra persona** dejó 13
archivos en conflicto y 10 más mezclados en silencio. Y horas antes, leer 20 líneas de la
salida de un pre-commit llevó a declarar fallido un commit que sí se había hecho. Las dos
veces el error no fue el comando: fue no mirar el efecto.
