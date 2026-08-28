# DESIGN — procedencia mecánica de afirmaciones (pieza 1)

> **Spec. NO construido.** Independiente de toda herramienta: no requiere ast-grep,
> ni CodeQL, ni grafo. Va **antes** que cualquier adopción, porque es la que convierte
> «no barrió» de invisible en imposible.

## Qué ataca

De las tres partes del problema —forma, procedencia, depósito— esta ataca **procedencia**:

> *«Declaran inventarios completos sin barrerlos.»*
> Evidencia acumulada: 7 guardas que eran 8 · 5 escritores que eran 13 · 3 fuentes que
> eran 9. Cada vez que se exigió barrer por comando, el mapa hablado resultó falso.

El defecto no es que el agente no sepa: es que **puede escribir un número que no contó**.
La regla anti-teatro ya lo prohíbe en prosa, y la prosa se cumple ~70% (`hooks/PROMOTION.md`).

## Principio

> Una afirmación de cardinalidad o de completitud **no es escribible** sin el comando que
> la produjo y su salida. El gate no juzga si el número es correcto: verifica que **provenga**
> de una salida capturada. Procedencia, no verdad.

Es deliberadamente más débil que «verificar que el número sea correcto» — eso exigiría
re-ejecutar y comparar, y abre la puerta a falsos bloqueos por entorno. Verificar
procedencia es mecánico, barato y suficiente: un número inventado no aparece en ninguna
salida.

---

## 1. Campos que exigen comando + salida

Aplica a `_parte-*.yaml` (parte de exploración). Un campo **exige procedencia** si su
valor es una de estas tres formas:

| Forma | Ejemplo | Exige |
|---|---|---|
| **Cardinalidad** | `guardas: 7`, `escritores: 13` | sí |
| **Enumeración cerrada** | `archivos: [a.py, b.py, c.py]` | sí |
| **Completitud** | `barrido_completo: true`, `sin_otros_casos: true` | sí |
| **AUSENCIA** | `no hay otros X`, `0 coincidencias`, `ningun modulo lee Y` | sí — ver §1b |

**NO exigen procedencia** (afirmaciones legítimamente no-numéricas):
- Juicio del architect: `decision:`, `justificacion:`, `riesgo_percibido:`
- Hipótesis marcadas `[H]` — por definición no tienen evidencia todavía
- Testimonio citado: lo que el usuario reportó, que localiza pero no delimita
- Referencias a artefacto: `ver BR-144`, `segun operational_map.yaml`

Regla de borde: **si un campo declara "cuántos", "todos" o "ninguno", exige procedencia.**
Si declara "por qué" o "creo que", no.

## 1b. La clase de AUSENCIA — la que más ha mentido

> **Una afirmación de completitud ES una afirmación de ausencia.** «Barrí todo» equivale a
> «no hay nada más». Y la ausencia es la más fácil de afirmar sin haberla verificado,
> porque no exige mostrar nada: mostrar cero elementos se parece demasiado a no haber
> buscado.

Es exactamente el modo de fallo fundador: «7 guardas» **es** «no hay una octava». El
agente no mintió sobre lo que vio; afirmó sobre lo que no buscó.

**Exigencia especial: la salida vacía es la evidencia, y debe adjuntarse.**

```yaml
otros_escritores:
  n: 0
  procedencia:
    comando: "rg -l 'slots\[' src/ --glob '!tests/'"
    salida: ""                    # VACIA — y por eso mismo obligatoria
    salida_vacia_declarada: true  # marca explicita: el comando corrio y no devolvio nada
    exit_code: 1                  # rg devuelve 1 sin coincidencias, 2 en error
```

**Verificación específica de la clase de ausencia:**

1. `salida_vacia_declarada: true` es **obligatorio** cuando `n: 0` o cuando la afirmación
   es de la forma «no hay / ninguno / sin otros». Sin esa marca, `salida: ""` es
   indistinguible de un campo que nadie llenó → BLOQUEA.
2. **`exit_code` obligatorio en esta clase.** Es lo que separa «corrió y no encontró» de
   «no corrió» o «falló». Un `exit_code` de error (>=2 en `rg`, distinto de 0/1) con
   `n: 0` es **contradicción** → BLOQUEA. Esto ataca el caso peor: un comando mal escrito
   que falla silenciosamente y se lee como «no hay nada».
3. **El comando debe ser plausiblemente amplio.** El gate NO puede juzgar semántica, así
   que aplica una heurística declarada y débil: si el comando contiene un filtro de ruta
   más restrictivo que el alcance declarado en el parte, **avisa** (no bloquea). Buscar en
   un solo archivo y concluir «no hay otros» es el fallo típico.

**Límite declarado de esta clase:** el gate verifica que hubo búsqueda, **nunca** que la
búsqueda fue la correcta. Un `rg` sobre el directorio equivocado produce ausencia
verdadera de un universo irrelevante. Eso lo cubre el nivel de triage L0-L3, no este gate.

## 2. Formato del bloque de procedencia

```yaml
guardas:
  n: 8
  procedencia:
    comando: "rg -c 'def guard_' src/ --stats"
    salida: |
      src/a.py:3
      src/b.py:5
      8 matches
    capturado_en: "2026-08-24T10:12:03Z"
```

## 3. Qué verifica el gate

Mecánico, sin re-ejecutar:

1. **Presencia** — todo campo de la clase §1 tiene bloque `procedencia` con `comando`
   y `salida` no vacíos. Falta uno → BLOQUEA.
2. **Correspondencia** — el valor declarado aparece en la salida capturada.
   - Cardinalidad: el número aparece como token en `salida`.
   - Enumeración: **cada** elemento de la lista aparece en `salida`.
   - Completitud (`true`): exige `salida` no vacía; el gate no puede validar "todo",
     así que solo verifica que hubo barrido. **Límite declarado.**
   - Ausencia (`n: 0` / «no hay»): exige `salida_vacia_declarada: true` **y** `exit_code`
     compatible con "corrió sin encontrar". Ver §1b.
3. **No-vacuidad** — `salida` vacía con `n > 0` es contradicción → BLOQUEA.

Lo que **NO** verifica, declarado: que el comando sea el correcto para la pregunta, que
la salida sea real y no fabricada, y que el barrido haya sido exhaustivo. Un agente
decidido a mentir puede fabricar salida. Esto eleva el costo de mentir de cero a
deliberado — no lo vuelve imposible. **El gate mide procedencia, no honestidad.**

## 4. Fail-safe: comando no re-ejecutable

El gate **no re-ejecuta** por diseño (evita falsos bloqueos por entorno, red o estado).
Pero el comando debe quedar registrado para auditoría posterior. Casos:

| Situación | Comportamiento |
|---|---|
| `comando` presente, `salida` presente, correspondencia OK | pasa |
| `comando` presente pero no re-ejecutable (rutas absolutas, entorno ajeno) | **pasa con aviso** + `evlog outcome=fired, motivo=comando_no_portable`. No bloquea: el barrido pudo ser legítimo. |
| `salida` presente sin `comando` | BLOQUEA — sin procedencia no hay afirmación |
| el gate mismo no puede correr | **pasa con aviso**, `outcome=error`. Un guard caído no debe volverse un guard que bloquea (mismo fail-safe que `lexico_guard`). |

## 5. Instrumentación desde el nacimiento

`actor=procedencia_gate`, con los 4 outcomes del contrato de evlog:

| outcome | cuándo |
|---|---|
| `fired` | bloqueó, o pasó con aviso de no-portabilidad |
| `passed` | parte con todos los campos de la clase §1 con procedencia válida |
| `precondition_absent` | no hay `_parte-*.yaml` en la tarea — nada que verificar |
| `error` | el gate no pudo correr |

Nace en el peldaño **instrumentado** de la escalera. La métrica que decide su valor:
**cuántas veces `fired` con bloqueo real** — si a las N sesiones nunca bloqueó, o la
regla no hacía falta o el gate no la está viendo, y ambas cosas se reportan.

## 6. Lo que esta pieza NO resuelve

- **FORMA** — no ayuda a encontrar la clase; solo obliga a declarar cómo se contó lo que
  se contó. Esa es la pieza 2 (resolver como patrón).
- **DEPÓSITO** — no fuerza que lo descubierto llegue a `familias.yaml`. Pieza aparte.
- **Honestidad** — §3 lo declara: eleva el costo de mentir, no lo impide.
