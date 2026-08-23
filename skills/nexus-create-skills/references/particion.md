# Partición determinista / juicio — ejemplos por stack

Se abre al ejecutar la FASE 2, no antes. La regla que gobierna está en el `SKILL.md`; esto son
solo ejemplos para calibrar el corte.

## El corte

La pregunta no es "¿es difícil?" sino **"¿puede escribirse como comando o script?"**. Si la
respuesta es sí, va a `scripts/`, aunque escribirlo cueste. Prosa se cumple ~70%; script, ~100%.

Señal de que algo es determinista: dos personas con el mismo input producen el mismo output sin
discutir. Señal de que es juicio: hay que leer el resto del repo para decidir.

## Python

| Tarea | Determinista → `scripts/` | Juicio → `SKILL.md` |
|---|---|---|
| Revisión de código | `ruff check`, `mypy`, funciones >N líneas, imports sin usar, complejidad ciclomática | priorizar hallazgos; decidir qué anti-patrón importa **en este** código; cuándo un `# noqa` es legítimo |
| Endpoint nuevo (FastAPI/Flask) | generar router+schema+service+test desde plantilla; verificar que el router quede registrado; `pytest` del módulo | a qué router pertenece; si toca migración; qué BR del registry aplica |
| Migración (Alembic) | generar revisión; verificar `down_revision`; correr upgrade+downgrade en base efímera | si el cambio es destructivo; si necesita backfill; si se puede desplegar sin ventana |

## JavaScript / TypeScript

| Tarea | Determinista → `scripts/` | Juicio → `SKILL.md` |
|---|---|---|
| Componente nuevo | `eslint`, `tsc --noEmit`, existencia de test y story, convención de nombre de archivo | dónde vive en la jerarquía; qué estado sube y qué baja; si ya existe uno que sirve |
| Bundle | `size-limit`, diff de tamaño contra `main` | si el aumento se justifica por la funcionalidad |

## Transversal a cualquier stack

| Tarea | Determinista → `scripts/` | Juicio → `SKILL.md` |
|---|---|---|
| Release | versión sincronizada entre archivos; CHANGELOG con la entrada; tag inexistente | si el cambio es MAJOR o MINOR |
| Datos de prueba | esquema válido; FKs resueltas | qué caso representa el fixture |

## Tres trampas

**El script que valida algo distinto de lo que la regla quiere.** Un check verde que certifica
otra cosa es peor que no tener check: tranquiliza. Caso real de este repo — validar que
`execution_count` de un notebook sea secuencial NO prueba que el notebook corra: un notebook con
todas las celdas reventadas pasa igual (`hooks/PROMOTION.md`, nota de notebooks).

**El script que se anula con otro paso del procedimiento.** Mismo caso: si el procedimiento
manda limpiar outputs, `execution_count` queda en `null` y el check se vuelve un no-op. Verifica
que el script siga midiendo algo después de que corran los demás pasos.

**El guard que frustra.** Un check que agrega minutos a cada iteración se desactiva, y
desactivado vale 0%. Si algo es caro (arrancar servicios, correr la suite completa), va a CI o a
un paso manual declarado — no al camino crítico.
