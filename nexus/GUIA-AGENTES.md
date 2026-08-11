# Guía: construir un agente

Aplica al crear o modificar un agente en `.claude/agents/` (proyecto) o `~/.claude/agents/`
(usuario). Un agente es un trabajador especializado con contexto propio, herramientas, modelo,
permisos y un procedimiento definido.

No lo confundas con una skill: **una skill aporta conocimiento y procedimiento reutilizable; un
agente ejecuta una tarea aislada y devuelve un resultado.** Qué necesita el proyecto se decide en
`nexus/GUIA-DERIVACION.md`; esto es el cómo, una vez decidido que es un agente.

Verificado contra la documentación oficial de Claude Code (v2.1.225). Los campos de abajo son los
soportados: uno inventado se ignora **en silencio**, que es el fallo `framework_coupling` B13.

## Estructura

```
.claude/agents/
├── test-runner.md
└── testing/
    ├── test-coverage.md
    └── regression-hunter.md
```

Las subcarpetas están permitidas. Los agentes de proyecto se descubren subiendo desde el
directorio actual, así que se escanea cada `.claude/agents/` hasta la raíz del repo.

Tres cosas que muerden la primera vez:

- **El `name` no puede contener `:`** — está reservado para identificadores de plugin. Claude Code
  **no carga** un archivo con ese nombre y solo lo registra en el log de depuración.
- **El nombre del archivo NO tiene que coincidir con `name`.** (A diferencia de las skills, donde
  carpeta y `name` sí deben coincidir. Son mecanismos distintos; ninguna guía contradice a la otra.)
- **`name` único en todo el árbol.** Si dos archivos bajo el mismo `.claude/agents/` —subcarpetas
  incluidas— declaran el mismo `name`, se carga solo uno, elegido por orden de lectura del disco.
- **Si `~/.claude/agents/` no existía al arrancar la sesión, el agente nuevo no aparece hasta
  reiniciar.** Una sesión en curso no re-escanea un directorio que no existía.

## Frontmatter — campos soportados

Solo `name` y `description` son obligatorios.

| campo | oblig. | valores |
|---|---|---|
| `name` | **sí** | minúsculas y guiones, único, sin `:` |
| `description` | **sí** | cuándo delegarle |
| `tools` | no | hereda todas si se omite. Si ningún elemento resuelve a una herramienta, el agente **falla al lanzarse** |
| `disallowedTools` | no | quita de la lista heredada o declarada |
| `model` | no | `sonnet` · `opus` · `haiku` · `fable` · ID completo · `inherit`. **Default: `inherit`** |
| `permissionMode` | no | `default` · `acceptEdits` · `auto` · `dontAsk` · `bypassPermissions` · `plan` · `manual` |
| `maxTurns` | no | tope de turnos agénticos |
| `skills` | no | precarga skills: inyecta el **contenido completo**, no solo la descripción |
| `mcpServers` | no | nombre de un servidor ya configurado, o definición inline |
| `memory` | no | `user` · `project` · `local` — aprendizaje entre sesiones |
| `hooks` | no | hooks de ciclo de vida con alcance a este agente |

**`permissionMode` y `mcpServers` se IGNORAN en agentes de plugin.** Declararlos ahí es
precisamente un campo sin efecto que ningún gate detecta.

Para precargar una skill usa el campo `skills`, **no** listes `Skill` en `tools`.

## El campo que decide si el agente existe

`description` es lo único que Claude ve antes de delegar. Un agente perfecto con una descripción
vaga simplemente nunca se elige.

Mal:

```yaml
description: Agente de pruebas.
```

Bien:

```yaml
description: >
  Analiza pruebas de Python que fallan, identifica la causa raíz, aplica una corrección
  mínima y valida la suite completa. Úsalo cuando fallen pruebas, aparezcan regresiones o
  el usuario pida diagnosticar fallos de test.
```

Debe responder qué hace, cuándo usarlo y qué petición lo activa. Escríbela con los términos que
usaría el usuario, y en español (REGLA: ESPAÑOL NEUTRO).

## Mínimo privilegio

Si omites `tools`, el agente hereda todo. Para un agente especializado eso es un error por
defecto: dale solo lo que necesita.

```yaml
tools: [Read, Glob, Grep]              # solo análisis
tools: [Read, Glob, Bash]              # ejecución sin edición
tools: [Read, Glob, Grep, Bash, Edit]  # puede modificar código
```

Elige el modelo por complejidad, no por costumbre: clasificación simple → `haiku`; análisis y
ejecución → `sonnet`; arquitectura y razonamiento difícil → `opus`.

## El cuerpo es el system prompt

```markdown
# Rol
Eres un especialista en...

## Alcance
Debes analizar... NO debes modificar...

## Procedimiento
1. ...   2. ...   3. ...

## Criterios de parada
Detente inmediatamente si: ...

## Criterios de éxito
El trabajo es exitoso cuando: ...

## Output
Devuelve: 1. ... 2. ...
```

**El procedimiento debe ser verificable.** No "analiza cuidadosamente y corrige lo que esté mal",
sino: ejecuta la suite → registra cada fallo → identifica archivo y función → determina causa raíz
→ aplica corrección mínima → re-ejecuta el test → ejecuta la suite completa → confirma que no hay
regresiones → reporta.

**Criterios de parada, siempre que pueda ejecutar acciones.** Credenciales ausentes, algo que
tocaría producción, una migración de base de datos, un cambio arquitectónico, el tope de
iteraciones. Sin ellos, un problema difícil se convierte en un bucle fix→fail→fix.

**Validación antes de terminar.** Un agente no terminó porque produjo una respuesta: terminó
cuando demostró que el resultado es correcto y reportó exactamente qué validó.

## Una responsabilidad por agente

Un agente que analiza Jira, diseña arquitectura, programa, hace QA, revisa seguridad y despliega
no es un agente: es un prompt gigante. Divídelo, y coordina desde arriba.

```
qa-orchestrator
   ├── test-coverage      (Read, Glob, Bash)
   ├── test-runner        (Read, Glob, Bash, Edit)
   └── security-reviewer  (Read, Grep)
```

No dupliques dentro del agente lo que ya vive en una skill: precárgala con `skills`.

## Delegación entre agentes — leer antes de usar

La sintaxis `Agent(tipo)` en `tools` para restringir qué subagentes puede lanzar **solo aplica a
un agente corriendo como hilo principal con `claude --agent`**. Dentro de la definición de un
subagente, listar `Agent` en `tools` le permite lanzar subagentes propios sujeto al límite de
profundidad (`CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH`).

No plantees cadenas de agentes que se llaman entre sí. Para composición reutilizable usa skills y
coordina desde un nivel superior.

## Antes de darlo por terminado

1. `description` escrita, y **cuándo NO debe usarse** explícito.
2. Herramientas mínimas, no "por si acaso".
3. Modelo según complejidad.
4. Skills reutilizables precargadas en vez de copiadas.
5. Procedimiento paso a paso, verificable.
6. Criterios de parada y de éxito.
7. Formato de salida.
8. **Probado con una tarea real**, incluidos casos de error si ejecuta comandos.
9. Verificado que no hace trabajo fuera de su responsabilidad.

## Errores frecuentes

- Agente genérico: `helper`, `developer`, `tester`.
- `description` vaga: existe pero nunca se delega.
- Todas las herramientas "por si acaso"; edición cuando solo necesita leer.
- Conocimiento reutilizable dentro del agente en vez de una skill.
- Cinco dominios en un agente.
- Sin criterios de parada, o sin `maxTurns` cuando hay ciclo ejecutar→corregir.
- Sin forma de validar el resultado.
- Cálculo determinista hecho por el modelo pudiendo ser un script.
- `opus` para lo que resuelve `sonnet` o `haiku`.
- Campos declarados que el agente ignora (plugin + `permissionMode`/`mcpServers`).
