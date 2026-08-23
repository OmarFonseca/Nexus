# NEXUS — GUIA-PUERTAS: las 4 puertas de intención (SPEC-NEXUS-MANIFIESTO §2)

**Qué es esto:** doctrina, no código. El architect no tiene 33 skills en la cabeza;
tiene cuatro intenciones. Esta guía las hace explícitas agrupando la tabla de
routing existente — **no la reemplaza ni la duplica**. Implementación mínima según
la spec: sección que Claude consulta como dato, no motor que ejecuta.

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
