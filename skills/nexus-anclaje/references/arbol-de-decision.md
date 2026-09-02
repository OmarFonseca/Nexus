# Árbol de decisión — intervención de contexto (RECOMENDAR, no ejecutar)

El modelo NO ejecuta estos comandos: los recomienda con el comando exacto y el usuario los tipea
en la TUI. Elige según si el contexto acumulado **suma** (vale conservarlo) o **estorba**.

## 1. `/clear` — borrón total (irreversible, SIN recuperación)
**Cuándo:** el contexto está envenenado (un supuesto incorrecto se repite y contamina cada
respuesta) **o** hay un pivote total a otra tarea sin relación con lo anterior.
**Por qué:** cuando el contexto previo es ruido neto, conservarlo solo propaga el error o diluye
la nueva tarea. Empezar limpio es más barato que pelear contra la inercia.
**Precondición DURA:** el contrato de tarea y el estado deben estar en `.nexus/_handoff.md`
ANTES — `/clear` no se puede deshacer. Recomienda: *"escribí/confirma el handoff, después corre
`/clear`"*. Nunca al revés.

## 2. `/compact <instrucción dirigida>` — podar conservando continuidad
**Cuándo:** la tarea sigue siendo la misma y el contexto temprano todavía importa, pero la
ventana se llenó de ruido (lecturas largas, salidas de tests, intentos descartados).
**Por qué:** un `/compact` a secas resume genérico y pierde lo que importa. La instrucción
dirigida le dice al resumen qué preservar.
**Cómo recomendarlo:** con la instrucción de preservación explícita, p.ej.:
`/compact preserva el contrato de tarea, los archivos modificados y las decisiones; enfocá en los cambios de la API`
**Nota:** el hook `PreCompact` ya vuelca el contrato al handoff; aun así, la instrucción dirigida
mejora el resumen del cuerpo de la conversación.

## 3. `Esc Esc` / `/rewind` — retroceder un tramo
**Cuándo:** solo un tramo reciente se desvió (una mala dirección de los últimos N pasos), pero el
resto de la sesión es sano.
**Por qué:** más quirúrgico que compactar o limpiar — descarta solo el tramo malo y conserva todo
lo bueno. Combinable con *Summarize from/up to here*.

## 4. Prevención — compactar antes del auto-compact
**Cuándo:** dispara un proxy de drift de P.B (≥8–10 tools sin avanzar, no puedes citar el
contrato, etc.). NO uses el "%" — no lo percibes.
**Por qué:** el auto-compact del harness es genérico y llega tarde; una poda dirigida temprana
preserva mejor y evita que el rot ya te haya desviado.

## Tabla rápida

| Señal | Intervención | Antes de recomendarla |
|---|---|---|
| supuesto incorrecto recurrente / pivote total | `/clear` | handoff escrito (DURO) |
| misma tarea, ventana ruidosa | `/compact <dirigido>` | nombra qué preservar |
| un tramo reciente se torció | `Esc Esc` / `/rewind` | identificá el checkpoint |
| proxy de drift disparó | `/compact` preventivo | re-ancla primero (P.C) |
