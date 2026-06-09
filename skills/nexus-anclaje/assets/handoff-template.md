# Handoff — <TAREA EN UNA LÍNEA>

_Estado durable para continuidad entre sesiones / a través de compactación._
_Lo arranca el hook PreCompact desde `.nexus/_task_contract.json`; completá las secciones de estado a mano o al re-anclar._

## Contrato de tarea (vigente)
- **Tarea:** <qué se está haciendo>
- **Criterio de éxito:** <condición verificable de "listo">
- **Scope IN:** <archivos/áreas que SÍ se tocan>
- **Scope OUT:** <lo que NO se toca>

## Archivos tocados
_(lo mantiene el hook PostToolUse — no lo edites a mano)_
- <ruta>

## Decisiones clave de esta sesión (con su porqué)
- <decisión> — <justificación / grado [E/I/H]>

## Estado actual / próximos pasos
1. <qué falta>
2. <siguiente acción concreta>

## Comandos de verificación
```
<comando de test / lint / build que prueba el criterio de éxito>
```

## Invariantes
No copiados aquí (anti-duplicación). Re-entran vía `CLAUDE.md`. Ver
`references/invariantes-nexus.md`. Recordatorio: grados `[E]/[I]/[H]` · *el código manda* (M2) ·
garantía honesta §2.6 · Knowledge-First.

---
_Para reanudar en sesión fresca: abrí esta sesión apuntando a este archivo. `SessionStart` lo
carga como contexto. No dejes correr una sesión indefinidamente — externalizá acá._
