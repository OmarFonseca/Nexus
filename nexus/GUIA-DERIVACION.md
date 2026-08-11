# Guía: derivar qué necesita un proyecto

Fuente única del filtro que comparten `/nexus-create-skills` y `/nexus-create-agents`. Ninguna
de las dos lo copia: ambas lo referencian y aplican solo su ruteo (FASE 2) y su construcción.

Aplica en un proyecto con `.nexus/` poblado. No aplica al repo del framework NEXUS: sus skills
son canonical y se rigen por `CORE §16.1/§16.2`.

## FASE 0 — Precondición: medirla, no juzgarla

```
python ~/.claude/nexus/tools/derivacion/check_precondicion.py <repo>
```

Exit 1 → **detente y reporta qué falta**. Exit 0 con `degradadas` no vacío → continúa, pero
declara qué fase queda debilitada. Nunca supongas el estado de `.nexus/` leyendo el repo a mano:
`inventory.yaml` es la única precondición dura; el resto degrada fases concretas (CORE §20.5).

## FASE 1 — Candidatas

```
python ~/.claude/nexus/tools/derivacion/frecuencia.py <repo>
python ~/.claude/nexus/tools/derivacion/cobertura_global.py
```

Una candidata debe cumplir **las tres**:

- **(a) Se repite en este proyecto.** Cita evidencia: verbos de commit recurrentes, targets,
  patrones en `operational_map`/`flows`. No vale "esto suele ser útil".
- **(b) Tiene procedimiento estable**, no respuesta caso por caso.
- **(c) No está cubierta** por `CLAUDE.md` global ni por una skill o agente existente.

(c) es la que más descarta. Las reglas globales no se duplican como skills de proyecto. Si una
regla global necesita datos del repo, eso es un `references/`, no una skill.

Una fila por candidata, **ordenadas por la frecuencia que midió el script**, no por lo
interesante que parezcan:

```
nombre | evidencia de repetición | qué es determinista | qué requiere juicio
```

## FASE 2 — Ruteo: dónde vive cada candidata

La pregunta no es de qué trata, sino qué tipo de cosa es:

| Necesidad | Va en | Ejemplos |
|---|---|---|
| Conocimiento o procedimiento reutilizable | `skills/` | revisión de código, estrategia de pruebas |
| Trabajo aislado con contexto propio que devuelve un resultado | `agents/` | `test-runner`, `test-coverage`, `bug-analyzer` |
| Información extensa de consulta ocasional | `references/` de una skill | estándares, especificaciones |
| Operación determinista | `scripts/` de una skill | validadores, parsers, generadores |
| Acceso a sistemas externos | MCP | Jira, GitHub, bases de datos |
| Restricción de capacidades | `tools` / `disallowedTools` | solo lectura, sin Bash |
| Validación automática al cerrar | hooks | verificar el resultado |
| Conocimiento persistente entre sesiones | `memory` del agente | patrones aprendidos |

**La regla que decide:**

```
Agente  = QUIÉN ejecuta el trabajo
Skill   = CÓMO sabe hacerlo
Tool/MCP= CON QUÉ puede hacerlo
Script  = QUÉ calcula de forma determinista
```

Dos cortes prácticos:

- **Skill o agente.** Si el trabajo inunda el contexto principal con archivos, logs o búsquedas
  que no vas a volver a mirar, y solo importa la conclusión → **agente**. Si el agente principal
  necesita *seguir* el procedimiento mientras hace otra cosa → **skill**.
- **Prosa o script.** Si un paso puede escribirse como comando, NO va en prosa. Y una candidata
  cuyo procedimiento es *enteramente* determinista **no es skill ni agente**: es un script.

Si la candidata resulta ser del otro tipo, **derívala explícitamente** a la otra skill en vez de
resolverla a medias.

## FASE 3 — Descarte: se esperan descartes

Descarta y di por qué:

- Una sola invocación de comando → es un alias.
- Sin "cuándo NO aplica" delimitable → se activaría donde no debe.
- Duplica una regla global, una skill o un agente existente.
- Frecuencia observada baja: dos veces en meses no es repetición.
- Responsabilidad múltiple: un candidato que hace cinco cosas se parte o se descarta.

**Una lista donde todo sobrevive significa que el filtro no se aplicó.** Si eso pasa, revisa (c)
otra vez contra la salida de `cobertura_global.py`.

## FASE 4 — Gate del architect

Entrega: tabla de aprobadas + tabla de descartadas con motivo. Para cada aprobada, el ruteo de la
FASE 2 y un borrador de `description` escrito con los términos que usaría **el architect** al
pedirlo. En español (REGLA: ESPAÑOL NEUTRO).

**Detente aquí.** No crees carpetas ni archivos. El architect confirma la lista.

## FASE 5 — Construcción: una sola

Confirmada la lista, construye **la de mayor frecuencia**, completa y probada, antes de pasar a
la siguiente. Según el tipo: `nexus/GUIA-SKILLS.md` o `nexus/GUIA-AGENTES.md`.

Los scripts que produzcas llevan batería de casos —válido, inválido y artefacto ausente— según
el paso 2 de `hooks/PROMOTION.md`. No se da por construida una skill ni un agente cuyos scripts
no pasaron su batería.
