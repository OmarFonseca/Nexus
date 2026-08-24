# NEXUS — GUIA-PUERTAS: las 4 puertas de intención (SPEC-NEXUS-MANIFIESTO §2)

**Qué es esto:** doctrina — con **una** residencia ejecutable, desde 2026-08-24. El architect
no tiene 33 skills en la cabeza; tiene cuatro intenciones. Esta guía las hace explícitas
agrupando la tabla de routing existente — **no la reemplaza ni la duplica**. Para el routing
sigue siendo lo que era: sección que Claude consulta como dato, no motor que ejecuta.

**Lo que cambió:** la puerta ya no es solo algo que se piensa. `_task_contract.json` declara
`"puerta": "roto|construir|entender|revisar"`, y los guards la leen — ver §"La puerta como
campo". Sin ese campo, las cuatro puertas eran doctrina que nada leía: nombrar bien una
intención no la vuelve verificable, y este archivo no tenía forma de saber si alguien las
estaba respetando.

**Fuente única del routing:** `nexus/CORE.md §24.1`. Esta guía es una LECTURA de
esa tabla agrupada en 4 categorías estables; si `§24.1` cambia, esta guía se relee,
no se edita en paralelo (evita el problema que resuelve H-11, ver abajo).

---

## Las 4 puertas

| Puerta | Intención del architect | Filas de §24.1 que caen ahí |
|---|---|---|
| **roto** | algo no funciona como debía | Error/bug/falla → fix · Implementar fix → correct · Debug/trazado → debug · Estado/registro de un defecto conocido → bugs |
| **construir** | crear o cambiar capacidad | Función nueva/feature → design→build · Proyecto nuevo/greenfield → refine-hu→rule-validator→bootstrap · Charter de proyecto → charter |
| **entender** | mapear, explorar, diagnosticar | Estado/overview → entrypoint · Modelar flujo → extract · Pipeline/terreno → prepare · Blast radius → impact · Trazabilidad → trace |
| **revisar** | auditar, verificar, medir | Cambios/drift → sentinel · Validar → validate · Fix aplicado/cambio listo → testing · Calidad/deuda técnica → code-review · Planificación de remediación → rpe |
| *(sin puerta — captura conocimiento, no rutea intención)* | "guarda esto", "recuerda que" | Capturar decisión → capture |

Las puertas son estables aunque el catálogo de skills crezca o se contraiga: una
skill nueva cae en una de las 4 (o en la excepción de captura), nunca crea una
quinta. Si una skill no encaja en ninguna, es señal de que su propósito no está
bien acotado (spec: "propósito de una línea").

## La puerta como campo — residencia ejecutable

`_task_contract.json` (lo escribe `nexus-anclaje` al anclar la tarea) declara:

```json
{ "active": true, "puerta": "roto", "task": "...", "scope_in": [...] }
```

Es el único campo del contrato que describe **la intención** y no el alcance. Existe para que
los guards sepan **qué exigirle a la tarea**, que es algo que `scope_in` no puede decir: dos
tareas con los mismos archivos no piden lo mismo si una arregla y la otra explora.

| Puerta | Qué exige hoy |
|---|---|
| **roto** | `parte_bug_guard` **avisa** si se edita sin un `_parte-bug-*.yaml` válido (`nexus/SPEC-PARTE-BUG.md`). Avisa, no bloquea — la promoción espera sus ≥2 avisos ignorados |
| **construir** · **entender** · **revisar** | nada todavía. **Declarado, no omitido:** cada una podría ganar su exigencia, y ninguna la tiene |

Se empezó por `roto` porque es la puerta donde el protocolo más se salta —el bug urgente es
la excusa perfecta para no barrer— y donde saltárselo cuesta más: se arregla la instancia
nombrada y la clase queda viva. Las otras tres se agregan **cuando haya evidencia de que su
ausencia duele**, no por simetría: un guard sin daño documentado detrás es fricción sin causa,
y la fricción sin causa es cómo se desactivan los guards que sí importan.

## Cómo se usa

1. El architect expresa una intención en lenguaje natural.
2. Claude identifica la puerta (no necesita el catálogo — la tabla de arriba
   basta para saber la categoría).
3. Claude consulta `CORE §24.1` para la fila exacta (skill concreta, no la puerta)
   y actúa según el protocolo normal de esa skill.
4. Si el conocimiento requerido para esa skill no existe (`nexus/skills.yaml#requiere`),
   Claude lo dice y señala qué lo produce — no improvisa saltándose la cadena.

Esto es **menú, no motor**: no hay código que ejecute este mapeo; es la sección
de doctrina que el spec pide como implementación mínima (§2, "Implementación
mínima primero"). Se mecaniza (comando/hook de session-start) solo si F-M3
encuentra evidencia de que la versión doctrinal se ignora — mecánica PROMOTION.

## H-11 — el template de PREPARE no es una segunda fuente

`nexus-prepare/SKILL.md §4.1` materializa esta misma tabla dentro del `CLAUDE.md`
de cada proyecto (`CORE §24.3`: "PREPARE §4.1 es el único productor de la sección
`## NEXUS`"). Esto **no es duplicación de fuente** — es una copia sincronizada:
`check-consistency.py` (gate C3) compara ambas tablas en cada commit del framework
y bloquea si divergen. `CORE §24.1` sigue siendo la única fuente editable; el
template de PREPARE y esta guía son proyecciones de esa fuente para dos públicos
distintos (el `CLAUDE.md` del proyecto cliente vs. el architect trabajando en el
framework). H-11 queda resuelto por documentación: no había hueco de gobernanza,
había ausencia de esta aclaración.
