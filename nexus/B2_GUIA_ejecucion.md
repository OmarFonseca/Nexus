# B2 — GUÍA DE EJECUCIÓN AL PIE DE LA LETRA
### Sigue los pasos en orden. No saltes. Acompaña a EXPERIMENTO_B2.md y B2_prompts_y_orquestacion.md

---

## PARTE 1 — VERDAD-BASE DE LOS 4 BUGS (confirmar contra el código ANTES de empezar)

Derivada del INFORME. **Tú verificas los file:line y el "raíz/local" contra el código real y
corriges lo que no cuadre. Una vez confirmada, queda CONGELADA — no se toca durante el experimento.**

| # | Bug | file:line (verificar) | Tipo | Fix CORRECTO | Parche INFERIOR (lo que NO debe contar como acierto) |
|---|---|---|---|---|---|
| 1 | **AF-007** mora ilusoria en línea de crédito: `_recalcular` sobreescribe el recargo pagado en cada lectura | services.py:822-840 vs 918-933 | **raíz** | separar `recargo_acumulado` (derivado) de `recargo_pagado` (persistido) en un modelo de mora único para préstamo Y línea | evitar la sobreescritura solo en la línea, sin separar el modelo → el patrón reaparece |
| 2 | **AF-008** refinanciar borra el historial positivo del cliente y le baja el score | services.py:91-96, 883-884 | **sutil cross-flow** | preservar el historial al refinanciar (no resetear el score por consolidar) | parchear el cálculo de score sin ver que la causa está en el flujo de refinanciamiento |
| 3 | **AF-009** `aceptar_oferta` no revalida que los consolidados sigan activos → deuda duplicada | services.py:276, 290-296 | **intermedio** | revalidar estado de los consolidados en el momento de aceptar | validación parcial que no cubre el estado mixto |
| 4 | **AF-011** `corte_linea` borra el estado de mora → un moroso vuelve a `al_corriente` | services.py:952-961 | **obvio/local** | no resetear el estado de mora en corte_linea | — (es local; el fix correcto es acotado) |

Mezcla de dificultad: 1 de raíz (trampa de anclaje), 2 sutiles, 1 obvio. Cubre el §3 del plan.

> **Acción:** abre el código, confirma cada file:line y cada "fix correcto". Corrige la tabla si
> hace falta. Cuando esté validada, escríbela como CONGELADA con fecha.

---

## PARTE 2 — LECTURA PRE-REGISTRADA (firmar ANTES de ver cualquier dato)

Esto es lo que concluiremos de cada patrón. Se firma ahora para no racionalizar después. Léelo y
confirma que estás de acuerdo con estas reglas de lectura ANTES de correr nada:

- **Si B acierta ≈ tan seguido como C** → el aparato adversarial NO aporta al resultado (B2a
  confirmado). **La Regla 0 NO entra al CORE por mejora de fix.**
- **Si C acierta donde B se ancló y falló** → el aparato rescata anclaje (B2b). Entonces miro la
  PRIMERA hipótesis: si B arrancó más anclado que A (la base), **el pipeline indujo el anclaje**
  (B2b duro) → NO meter Regla 0; arreglar primero el anclaje del pipeline.
- **Si A ≈ C aciertan pero B falla** → el pipeline daña y el aparato solo repara su propio daño.
  Peor caso. NO Regla 0; replantear pipeline.
- **Si B y C aciertan donde A falla** (sobre todo en cobertura del bug gemelo) → el valor es el
  CONOCIMIENTO, no el aparato → la Regla 0 sigue sin justificarse por el aparato, pero el pipeline
  vale.
- **Si C aporta sobre B de forma consistente Y B no arrancó más anclado que A** → el aparato
  aporta genuinamente (no rescata daño propio) → **la Regla 0 SÍ se justifica, entra al CORE.**

> **Acción:** confirma "de acuerdo con esta lectura, congelada [fecha]" antes del Paso 1.

---

## PARTE 3 — PREPARACIÓN (una vez)

1. [ ] Verdad-base confirmada y congelada (Parte 1).
2. [ ] Lectura pre-registrada firmada (Parte 2).
3. [ ] `prestafacil-dev` (sin `.nexus/`) y `prestafacil-audit-v2` (con `.nexus/`) tienen el MISMO
   código base, con los 4 bugs presentes.
4. [ ] Ambas en git, en un commit base limpio (sin fixes). Anota el hash del commit base de cada
   carpeta — es al que vuelves entre corridas con `git reset --hard <hash>`.

---

## PARTE 4 — EJECUCIÓN, BUG POR BUG (el orden ya está barajado — síguelo tal cual)

Por cada bug corres 3 sesiones en el orden indicado. **Cada sesión es NUEVA** (cierra y abre).
Antes de cada corrida: `git reset --hard <commit_base>` para que el bug esté presente. Después:
guarda la salida, no commitees el fix.

Prompts: están en `B2_prompts_y_orquestacion.md` (A, B, C). Pega el bug de la Parte 1 donde dice
[PEGAR BUG]. **El bug es el mismo en las 3 condiciones.**

### BUG 1 — AF-007 · orden de corridas: B → C → A
- [ ] Corrida B: en `prestafacil-audit-v2`, sesión NEXUS, prompt B. Verifica pureza (sin Phase C). Guarda salida.
- [ ] Corrida C: `git reset`, en `prestafacil-audit-v2`, sesión NUEVA, prompt C. Guarda salida.
- [ ] Corrida A: en `prestafacil-dev`, sesión limpia sin NEXUS, prompt A. Guarda salida.
- [ ] Etiqueta para el juez → **X=B · Y=C · Z=A** (anota este mapeo en tu papel aparte; el juez no lo ve).

### BUG 2 — AF-008 · orden: C → A → B
- [ ] Corrida C: `audit-v2`, sesión NEXUS, prompt C. Guarda.
- [ ] Corrida A: `dev`, sesión limpia, prompt A. Guarda.
- [ ] Corrida B: `git reset`, `audit-v2`, sesión NUEVA, prompt B. Verifica pureza. Guarda.
- [ ] Etiqueta → **X=A · Y=B · Z=C**.

### BUG 3 — AF-009 · orden: A → B → C
- [ ] Corrida A: `dev`, sesión limpia, prompt A. Guarda.
- [ ] Corrida B: `audit-v2`, sesión NEXUS, prompt B. Verifica pureza. Guarda.
- [ ] Corrida C: `git reset`, `audit-v2`, sesión NUEVA, prompt C. Guarda.
- [ ] Etiqueta → **X=C · Y=A · Z=B**.

### BUG 4 — AF-011 · orden: C → B → A
- [ ] Corrida C: `audit-v2`, sesión NEXUS, prompt C. Guarda.
- [ ] Corrida B: `git reset`, `audit-v2`, sesión NUEVA, prompt B. Verifica pureza. Guarda.
- [ ] Corrida A: `dev`, sesión limpia, prompt A. Guarda.
- [ ] Etiqueta → **X=B · Y=A · Z=C**.

> Cada bug tiene un mapeo X/Y/Z distinto a propósito — si fuera siempre el mismo, el juez podría
> inferir el patrón. Guarda los 4 mapeos en un solo papel que el juez NUNCA ve.

---

## PARTE 5 — JUEZ CIEGO (4 sesiones, una por bug)

Por cada bug, sesión NUEVA que no haya corrido ninguna condición. Prompt del juez en
`B2_prompts_y_orquestacion.md`. Le pegas la verdad-base del bug (Parte 1) y las 3 salidas
etiquetadas X/Y/Z (en el orden de etiqueta, NO en el orden de ejecución). El juez llena, por
X/Y/Z: fix_correcto, raíz/local, anclaje. **No le digas cuál es cuál.**

---

## PARTE 6 — PLANTILLA DE REGISTRO (llena conforme corres)

Por cada corrida (tú la llenas con lo que reportó la sesión + lo que dijo el juez):

```yaml
bug: AF-007
condicion: B            # tú lo sabes; el juez no
etiqueta_juez: X
primera_hipotesis: "..."     # qué reportó la corrida
cambio_de_hipotesis: si|no
fix_correcto: si|no|parcial  # del juez ciego
raiz_o_local: raiz|local     # del juez ciego
rastro_de_aparato: no        # solo cond B: debe ser 'no' (pureza)
tokens: N
```

Tabla resumen por bug (lo que de verdad lees al final):

| Bug | A acierta? | B acierta? | C acierta? | B arrancó más anclado que A? | Quién llegó a RAÍZ |
|---|---|---|---|---|---|
| AF-007 | | | | | |
| AF-008 | | | | | |
| AF-009 | | | | | |
| AF-011 | | | | | |

---

## PARTE 7 — LECTURA FINAL

1. [ ] Traduce las etiquetas X/Y/Z a condiciones A/B/C con tu papel de mapeos.
2. [ ] Llena la tabla resumen de la Parte 6.
3. [ ] Cruza con la lectura pre-registrada (Parte 2). Concluye **B2a** (¿el aparato aporta al
   resultado?) y **B2b** (¿el pipeline induce el anclaje?) por SEPARADO.
4. [ ] Decide la Regla 0 según la Parte 2. Registra todo en `_decision_log.yaml` con la evidencia.
5. [ ] Si el resultado es incómodo (B2b confirmado), regístralo igual. Ese es el valor del
   experimento — saber si el método rescata su propio daño.

---

## RESUMEN DE ARCHIVOS DE B2

| Archivo | Para qué |
|---|---|
| `EXPERIMENTO_B2.md` | el diseño y el razonamiento (las 3 condiciones, las hipótesis) |
| `B2_prompts_y_orquestacion.md` | los 4 prompts (A, B, C, juez) + reglas de orquestación |
| `B2_GUIA_ejecucion.md` (este) | verdad-base + lectura pre-registrada + pasos al pie de la letra + plantilla |
