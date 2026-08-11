---
name: nexus-create-agents
description: >
  Deriva del conocimiento NEXUS ya extraído qué AGENTES (subagentes) necesita este proyecto, y
  construye el aprobado. Responde "¿qué agentes me convienen acá?". Trigger con
  "/nexus-create-agents", "qué agentes necesita este proyecto", "crea los agentes del proyecto",
  "necesito un subagente para X", "esto me llena el contexto, hacelo aparte". Un agente es un
  trabajador aislado con contexto propio que devuelve solo el resultado. NO aplica sin
  `.nexus/inventory.yaml`, ni para modificar un agente existente. Si la candidata es
  conocimiento o procedimiento reutilizable, NO es un agente: derivá a /nexus-create-skills.
---

# nexus-create-agents

## Cuándo aplica

El proyecto tiene `.nexus/` con el inventario corrido y quieres saber qué **agentes** propios
necesita. Los agentes derivados viven en `.claude/agents/` del repo y se versionan con él.

La señal que los distingue: el trabajo **inunda el contexto principal** con archivos, logs o
resultados de búsqueda que no vas a volver a mirar, y solo importa la conclusión. El agente lo
procesa en su propio contexto y devuelve el resumen.

**Cuándo NO aplica:**
- Sin `.nexus/inventory.yaml` — no hay de dónde derivar. Detente y dilo.
- La candidata es conocimiento o procedimiento reutilizable → `/nexus-create-skills`.
- La candidata es **enteramente determinista** → es un script suelto.
- El trabajo es corto y su salida cabe en el contexto principal: un agente ahí solo agrega
  latencia y una ida y vuelta.
- Modificar un agente existente → edición directa guiada por `nexus/GUIA-AGENTES.md`.

## Procedimiento

**Fases 0, 1, 3, 4 y 5: `nexus/GUIA-DERIVACION.md`** — precondición medida, filtro de candidatas
(a/b/c), descarte, gate del architect y construcción. Es fuente única y **no se re-enuncia acá**:
`/nexus-create-skills` aplica exactamente las mismas.

Lo propio de esta skill es la FASE 2 cuando la candidata **ya se decidió que es un agente**:

### FASE 2 — Configurar el agente

Cuatro decisiones, y cada una se justifica o no se pone:

| decisión | criterio |
|---|---|
| `tools` | **mínimo privilegio.** Omitirlo hereda TODO. Análisis → `Read, Glob, Grep`. Ejecución → `+ Bash`. Modifica código → `+ Edit`, y solo si el procedimiento lo exige |
| `model` | por complejidad: clasificación → `haiku`; análisis y ejecución → `sonnet`; arquitectura → `opus`. El default es `inherit` |
| `skills` | qué conocimiento ya existe y **no debe copiarse** dentro del agente. Precarga el contenido completo |
| `mcpServers` | solo si necesita un sistema externo. Si no, no va |

Y dos que son obligatorias en cuanto el agente pueda actuar:

- **Criterios de parada** — credenciales ausentes, producción, migraciones, cambio
  arquitectónico, tope de iteraciones. Sin ellos, un problema difícil se vuelve un bucle.
- **`maxTurns`** — siempre que haya ciclo ejecutar→validar→corregir.

Punto de partida: `assets/plantilla-agente.md`, que ya trae la forma completa (rol, alcance,
procedimiento verificable, criterios de parada y de éxito, output).

**Regla dura:** un agente = una responsabilidad. Si el candidato hace cinco cosas, se parte o se
descarta. Y lo determinista va a un script que el agente invoca, no a razonamiento del modelo.

### FASE 5 — Construcción

Se rige por `nexus/GUIA-AGENTES.md`, que documenta los once campos soportados verificados contra
la documentación oficial. Un campo inventado se ignora en silencio: es el fallo B13.

Tres cosas que muerden la primera vez y conviene anticipar al architect: el `name` no puede llevar
`:`; el nombre del archivo no tiene que coincidir con `name`; y si `~/.claude/agents/` no existía
al arrancar la sesión, el agente nuevo **no aparece hasta reiniciar**.

## Referencias

- `nexus/GUIA-DERIVACION.md` — fases 0, 1, 3, 4 y 5. Abrir siempre, al empezar.
- `nexus/GUIA-AGENTES.md` — campos soportados y cómo se construye. Abrir en la FASE 5.

## Assets

- `assets/plantilla-agente.md` — esqueleto a rellenar. Se copia, no se interpreta.

## Scripts

Compartidos con `/nexus-create-skills`, en `~/.claude/nexus/tools/derivacion/`:
`check_precondicion.py`, `frecuencia.py`, `cobertura_global.py`. Documentados en
`GUIA-DERIVACION.md`.
