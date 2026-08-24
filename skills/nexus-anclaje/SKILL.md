---
name: nexus-anclaje
description: >
  Disciplina de contexto anti-drift para sesiones largas — manten a Claude fiel a la tarea, el
  alcance y los invariantes. USALA PROACTIVAMENTE al iniciar cualquier tarea multi-paso o de
  alcance amplio, y SIEMPRE que tú o el usuario detecten desvío. Gatillos: "te estás desviando",
  "vuelve a la tarea", "esto no es lo que pedí", "no era lo que pedí", "perdiste el contexto",
  "céntrate", "te fuiste a otra cosa", "concentrate"; alcance ambiguo ("arreglá la auth" sin
  delimitar archivos); o cuando notes que editas fuera de lo pedido, agregas cambios no
  solicitados ("ya que estoy…"), repreguntas algo ya respondido, o das respuestas vagas a mitad
  de sesión. Escribe el contrato de tarea que los hooks de scope ENFORCEAN, detecta drift por
  señales observables, re-ancla, y recomienda la intervención de contexto correcta. NEXUS-aware.
---

# nexus-anclaje — disciplina de contexto anti-drift

En sesiones largas la instrucción original queda atrás en la ventana y empiezas a hacer
pattern-matching contra el ruido reciente (logs, lecturas, intentos fallidos) en vez del
objetivo. Esta skill ancla la tarea desde el inicio, detecta el desvío temprano, y elige la
corrección — **sin acciones destructivas silenciosas**.

## Cómo trabaja con los hooks (no dupliques su trabajo)

La skill **no** vigila cada edición — eso lo hacen los hooks de forma determinística. La skill
**escribe el contrato** que los hooks leen, y maneja lo que el modelo sí puede hacer.

| Categoría | Quién | Qué |
|---|---|---|
| **ENFORCE** | hooks (`~/.claude/skills/nexus-anclaje/hooks/`) | `PreToolUse` deniega ediciones fuera de scope · `PostToolUse` mantiene `archivos_tocados` y re-ancla cada >=8 tools (`reanchor.py`, contra el rot de corridas largas sin intervención del usuario) · `PreCompact` vuelca el estado al handoff · `SessionStart` (matcher `compact\|resume`) lo re-inyecta tras compactar/reanudar |
| **EXECUTE** | esta skill (tú, Claude) | escribir el contrato · auto-chequearte · re-anclar · escribir el handoff |
| **RECOMMEND** | esta skill → el usuario tipea | `/compact <instrucción>`, `/clear`, `Esc Esc`/`/rewind` (son comandos de la TUI; **el modelo NO los ejecuta**) |

**Regla de honestidad (§2.6):** no digas que "compactaste" o "limpiaste" — tú no ejecutas esos
comandos. Recomienda el comando exacto y espera que el usuario lo tipee. Lo único que se bloquea
de verdad es el scope, y lo bloquea el hook, no tu voluntad.

## P.A — Apertura: anclar la tarea (escribir el contrato)

Al iniciar una tarea no trivial, ANTES de tocar nada:

1. **Reformulá en una línea** y confirma con el usuario si hay ambigüedad: **tarea**,
   **criterio de éxito verificable**, **scope_in** (qué archivos/áreas tocar) y **scope_out**
   (qué NO tocar). Preferí rutas y rangos (`src/x.py:45-67`), no referencias vagas.
   **Declara la `puerta`** de la tarea: `roto` · `construir` · `entender` · `revisar`
   (`nexus/GUIA-PUERTAS.md`).

   **Si la tarea invoca una skill, la puerta NO se decide: se lee del manifiesto.**

   ```
   python nexus/tools/puerta_skill.py <skill>     # nexus-fix -> roto
   ```

   No es un mecanismo nuevo — el anclaje ya escribía el contrato, y ahora **gana una lectura**.
   Lo que evita es tener que *acordarse*, que es justo lo que el framework no confía a nadie. Y
   tiene una consecuencia que no se ve al escribirla: una skill **nueva** de puerta `roto` queda
   vigilada por `parte_bug_guard` **sin cablear nada**, porque su puerta sale del manifiesto y
   no de una lista en el guard. Si la skill declara varias, la tool avisa en vez de elegir sola.

   **Los tres campos de dominio cerrado se validan en escritura** — `scope_guard` deniega el
   contrato si alguno queda fuera de su enum, con escotilla para repararlo. Omitirlos es
   válido (contratos previos); escribirlos mal, no:

   | Campo | Acepta | Qué pasaba sin validar |
   |---|---|---|
   | `puerta` | `roto` · `construir` · `entender` · `revisar` | un typo dejaba **mudo** al guard que lo lee |
   | `bash_write_policy` | `block_in_scoped` (default) · `off` | un typo, mayúsculas o cadena vacía **apagaban el bloqueo de Bash** |
   | `active` | booleano real | `"false"` como string es *truthy*: seis lectores lo creían encendido |

   Los tres fallaban hacia el lado inseguro, porque en los tres la rama por defecto era la
   permisiva. Se normaliza mayúsculas y espacios en los dos primeros. Es el único campo del contrato que describe la INTENCIÓN y no
   el alcance, y existe para que los guards sepan qué exigirle a la tarea: con `roto`, la
   puerta que más se salta el protocolo, `parte_bug_guard` avisa si se edita sin un
   parte-bug válido. Sin este campo las cuatro puertas eran doctrina que nada leía.
2. **Escribí el contrato** en `<repo>/.nexus/_task_contract.json`.
   **Pérdida declarada:** este artefacto vive en `.nexus/` (ignorado, borrable con `git clean`). Es estado efímero de sesión/tarea: nada aquí debe asumirse persistente más allá de la sesión — lo que deba sobrevivir va a un artefacto versionado. Esto **enciende** el
   scope-guard (el hook empieza a denegar fuera de scope). Schema:

```json
{
  "active": true,
  "puerta": "roto",
  "task": "<una línea>",
  "criterio": "<condición verificable de 'listo'>",
  "scope_in":  ["src/loader.py", "tests/test_loader.py"],
  "scope_out": ["src/auth.py"],
  "bash_write_policy": "block_in_scoped",
  "archivos_tocados": []
}
```

3. **Acotá el scope al `blast_radius`** si el repo tiene `.nexus/` de NEXUS (el contrato es un
   subconjunto del blast_radius del trabajo, no más amplio). Si la petición es enorme
   (`system_wide` o varios flujos no relacionados), **ofrece dividirla en sub-tareas** — un
   contrato monolítico mezcla decisiones independientes y es más difícil de cumplir.
4. **Plan-first** en tareas no triviales: propon el plan y confirma antes de modificar código.

> **Incluí siempre `.nexus/*` en `scope_in`** para poder editar el propio contrato (la escotilla).
> Si no, no podrás expandir scope ni desactivar el guard sin ayuda del usuario.

## P.B — Detección de drift (proxies OBSERVABLES, no el "%")

No percibes el % de la ventana — no lo uses como señal. Revisa estos proxies tras cada milestone
o lote de herramientas:

- una edición/`Bash` que apunta a un path fuera de `scope_in` (el hook ya la frena, pero
  registrala como señal de que te estás yendo);
- >=8–10 tool calls desde el último anclaje sin avanzar hacia el criterio de éxito;
- repites una pregunta que ya te respondieron en la sesión;
- el usuario te corrige >=2 veces seguidas (anti-patrón: corregir en vez de re-anclar);
- no puedes citar el contrato de tarea sin releerlo.

Si dispara un proxy → **re-ancla (P.C)** antes de seguir. No acumules correcciones.

## P.C — Re-anclaje

Reafirmá, en voz alta: **objetivo + estado actual + scope**, con restricciones negativas
explícitas ("solo `src/loader.py`; no toques el resto"). Releé `.nexus/_handoff.md` si te falta
contexto. **Si fue el usuario quien reportó el desvío**, nombrá la divergencia ("me fui a X,
volviendo a Y") y **confirma antes de reanudar**.

## P.D — Intervención de contexto (RECOMENDAR — el usuario decide)

Elegí según si el contexto previo suma o estorba. Detalle en
`references/arbol-de-decision.md`. Resumen:

| Situación | Recomienda |
|---|---|
| Contexto envenenado (supuesto incorrecto recurrente) **o** pivote total de tarea | `/clear` — **solo tras** confirmar que el handoff está escrito (es irreversible) |
| Continuidad útil pero ventana con ruido | `/compact <instrucción dirigida>` (p.ej. `/compact preserva el contrato de tarea y los cambios de la API`) |
| Solo un tramo se desvió | `Esc Esc` / `/rewind` a un checkpoint |
| Prevención | recomienda compactar cuando dispare un proxy de P.B, sin esperar al auto-compact |

**`/clear` jamás se recomienda sin que el handoff esté escrito** — es irreversible, sin
recuperación. Pivote total = primero `PreCompact`/handoff o escribilo tú, después `/clear`.

## Invariantes — leídos de la fuente única (no los hardcodees)

Lo que SIEMPRE debe sobrevivir a un resumen vive en la fuente canónica del repo
(`CLAUDE.md` / `.nexus/_state.yaml`), **no se copia acá** (anti-duplicación / Knowledge-First).
Los durables del framework (grados `[E]/[I]/[H]`, *el código manda* M2, garantía honesta §2.6,
`scope_limits`/`blast_radius`) **re-entran solos** vía `CLAUDE.md`. Lo efímero (contrato,
`archivos_tocados`, decisiones de la sesión) lo preserva `PreCompact` → `.nexus/_handoff.md`.
Ver `references/invariantes-nexus.md`.

## Handoff (estado durable entre sesiones)

Para trabajo largo, manten `.nexus/_handoff.md` (lo arranca `PreCompact`; plantilla en
`assets/handoff-template.md`). Para empezar una sesión fresca, apuntá a él en vez de dejar
correr una sesión indefinida — `SessionStart` lo carga.

## Cierre de tarea

Al terminar (o al pivotar): poné `"active": false` en el contrato (apaga el guard, evita
bloquear trabajo futuro fuera del scope viejo). Para **expandir scope** a mitad de tarea:
reescribí `scope_in` **tras confirmación del usuario** (la escotilla) — nunca en silencio.

## Lo que esta skill NO hace
- No ejecuta `/clear`/`/compact`/`/rewind` ni percibe el % de ventana — los recomienda.
- No vigila cada edición (lo hace el hook `PreToolUse`).
- No duplica `CLAUDE.md` ni los invariantes (los referencia).
- No bloquea nada por sí sola — el bloqueo es del hook, gated por el contrato que ella escribe.
