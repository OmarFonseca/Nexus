# NEXUS — REGLA CERO (nivel TRANSVERSAL)

**Versión 1.0 — Julio 2026 · Protocolo de COMPORTAMIENTO.**
**Estado: REFERENCIA — aún NO enforced.**
Nivel TRANSVERSAL de la jerarquía NEXUS: aplica a PROYECTO, SESIÓN y TAREA por igual.
Responde: **¿qué NO sabemos?**

Se llama **Cero** porque precede a toda otra regla: antes de decidir, diseñar o codificar, la primera pregunta es qué no sabes con evidencia.

---

## 0. Relación con lo que ya existe (anti-duplicación — leer primero)

NEXUS ya tiene un aparato de honestidad disperso. Regla Cero **no lo reemplaza** — le da un **artefacto** (`OPEN_QUESTIONS.md`) y una **regla positiva** (explicitar la incógnita, no adivinar). Lo que ya existe y Regla Cero articula:

| Pieza existente | Qué aporta | Relación |
|---|---|---|
| **R-05** ("Sin evidencia, detenerse", RULES.md) | detener ante falta de evidencia | Es el caso IRREVERSIBLE de Regla Cero. **R-05 ⊂ Regla Cero.** |
| **Garantía honesta (CORE §2.6)** | no afirmar más de lo que se sabe | Regla Cero es el lado proactivo: registrar lo que falta antes de que se vuelva afirmación falsa. |
| **Grados `[E]/[I]/[H]`** (evidencia/inferencia/hipótesis) | calibrar cada claim | Regla Cero los usa para marcar el nivel de una respuesta y disparar OQ cuando es `[H]`. |
| **Tarjeta de Skill §22, parte 3** ("¿qué no sé?") | exponer gaps por skill | Regla Cero generaliza esa parte a TODA actividad, no solo skills. |

---

## 1. La regla central

> Cuando una decisión depende de algo que **no sabes con evidencia**, NO la tomes en silencio. Explicita la incógnita como **Open Question (OQ)**. Luego, una de dos:
>
> - **Decisión IRREVERSIBLE o de alto costo** → **detenerse y preguntar a Omar.** *(Esto es R-05.)*
> - **Decisión REVERSIBLE** → registrar la OQ, marcar el supuesto `[SUPUESTO]` y seguir — dejando el supuesto **visible** para revisión posterior.
>
> **El pecado no es no saber. Es decidir como si supieras.**

La prueba de reversibilidad es la misma que gobierna toda acción autónoma: si deshacerlo es barato y local, seguí con supuesto visible; si es caro, externo o destructivo, detenete.

---

## 2. El artefacto: la Open Question (OQ)

Hogar: `<repo>/OPEN_QUESTIONS.md`. Mientras un proyecto no tenga uno separado, las OQ viven en la sección **`OQs abiertas` de `PROYECTO.md`** (así lo declara `NEXUS-ciclo-de-proyecto.md`).

Formato de una OQ:

```
OQ-NNN · <pregunta concreta> · estado: [abierta | resuelta | asumida]
  contexto:  <qué decisión bloquea o condiciona>
  supuesto:  [SUPUESTO] <lo que asumimos mientras tanto>   (solo si reversible)
  resolución: <respuesta + quién la dio + cuándo>          (al cerrar)
```

Estados:
- **abierta** — sin responder, la decisión que la generó está en pausa o corriendo bajo supuesto.
- **asumida** — se sigue con un `[SUPUESTO]` reversible explícito; se revisa en el próximo gate.
- **resuelta** — respondida con evidencia o por decisión de Omar; se registra quién y cuándo.

---

## 3. Marcadores (vocabulario compartido)

Alinean con lo que ya usan el framework y `NEXUS-ciclo-de-proyecto.md`:

| Marcador | Significado |
|---|---|
| `[E]` / `[D]` | dato/evidencia directa (en código o artefacto) |
| `[I]` | inferencia razonada desde evidencia |
| `[H]` | hipótesis sin confirmar — **dispara OQ si sostiene una decisión** |
| `[PROPUESTA]` | respuesta propuesta con su fuente (para que Omar apruebe) |
| `[SUPUESTO]` | asunción reversible vigente, visible para revisión |
| `[OQ]` | incógnita registrada como Open Question |

---

## 4. Cómo aplica en cada nivel (transversalidad)

- **PROYECTO** — toda sección P1–P8 sin evidencia → `[PROPUESTA]` con fuente u OQ; **prohibido dejarla vacía**. P7 se re-interroga en cada gate y lo que aparezca → OQ.
- **SESIÓN (POE)** — al **abrir**, revisar las OQs abiertas (paso A.3). Al **cerrar**, verificar que ninguna decisión de la sesión se tomó en silencio; las que quedaron con `[SUPUESTO]` se anotan como OQ `asumida`.
- **TAREA (Plan Vivo)** — un paso cuyo resultado depende de una incógnita **no se marca `[x]`** sin, o bien resolver la OQ, o bien declararla `asumida` con su `[SUPUESTO]`. Un desvío que revela ambigüedad de fondo → OQ antes de continuar (Plan Vivo §3).

---

## 5. Lo que este protocolo NO hace

- No sustituye a R-05 — la contiene y la generaliza al caso reversible.
- No es permiso para adivinar: el `[SUPUESTO]` es **visible y revisable**, no una excusa para no preguntar cuando el costo lo exige.
- No crea un tracker de tareas ni de bugs — la OQ es una **incógnita**, no un pendiente de trabajo (eso es Plan Vivo) ni un defecto (eso es `/nexus-fix`).
