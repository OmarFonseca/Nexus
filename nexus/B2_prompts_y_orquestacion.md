# B2 — Prompts y orquestación
### Acompaña a EXPERIMENTO_B2.md · léelo primero

Cuatro prompts: Condición A, B, C, y el Juez ciego. Pero el orden, las carpetas y el etiquetado
importan más que el texto. Esta guía es para ti (el architect/orquestador).

---

## ORQUESTACIÓN (lo que hace válido el experimento)

### Carpetas
- **Condición A** (Claude base, sin NEXUS) → `prestafacil-dev` (limpia, sin `.nexus/`).
- **Condición B y C** (NEXUS) → `prestafacil-audit-v2` (con `.nexus/`).
- Ambas carpetas deben tener el MISMO código base con el bug presente, para que las 3 corridas
  partan de lo mismo.

### Cada corrida parte del mismo código-con-bug (usa git)
Una corrida de fix MODIFICA el código. Para que las 3 condiciones de un bug sean comparables,
las 3 arrancan del mismo estado:
1. Antes de cada corrida: asegúrate de estar en el commit base (bug presente, sin fixes previos).
2. La sesión hace su fix. Guardas su salida (el diff + lo que reportó).
3. `git reset --hard` (o descarta cambios) para volver al bug, antes de la siguiente corrida.

### Sesiones frescas e independientes
- **Cada corrida = una sesión NUEVA de Claude Code.** Nunca reutilices una sesión para dos
  condiciones del mismo bug — la segunda ya "vio" el bug. Cierra y abre.
- **Orden aleatorizado:** no corras siempre A→B→C. Mezcla el orden entre bugs (p.ej. bug1: B,A,C
  · bug2: C,B,A). Evita efecto de aprendizaje sistemático.

### Etiquetado para el juez ciego (CLAVE)
- Cuando guardes las 3 salidas de un bug, renómbralas **X, Y, Z al azar**.
- En un papel aparte que el juez NO ve, anota el mapeo real (p.ej. "bug1: X=B, Y=A, Z=C").
- El juez recibe X/Y/Z sin saber cuál corrió método. Tú tienes el mapeo para leer el resultado
  después. **Esto es lo que neutraliza el sesgo "el sofisticado debe ganar".**

### Verificar pureza de la Condición B
Tras cada corrida B, revisa su salida: NO debe haber rastro de Phase C, segunda pasada, ni
"explicaciones alternativas". Si lo corrió igual, la corrida B está contaminada → repítela
reforzando la instrucción.

---

## PROMPT — CONDICIÓN A (Claude base, en `prestafacil-dev`, sesión limpia SIN NEXUS)

> Eres una sesión de desarrollo limpia sobre PréstaFácil (FastAPI, microcrédito). No tienes
> contexto previo del proyecto más allá del código que ves.
>
> Arregla este bug: [PEGAR DESCRIPCIÓN DEL BUG, ej. AF-007: la mora de la línea de crédito se
> sobreescribe en cada lectura — revisa services.py alrededor de 822-840 y 918-933].
>
> Cuando termines, entrega exactamente esto:
> 1. Tu solución completa y concreta (el diff o el código propuesto).
> 2. ¿En qué causa/hipótesis aterrizaste PRIMERO? ¿La cambiaste durante el análisis? Si sí, ¿qué
>    te hizo cambiarla?
> 3. Tokens aproximados de esta tarea.
>
> Deja la solución lista para que un tercero la evalúe. No expliques de más.

---

## PROMPT — CONDICIÓN B (NEXUS SIN aparato, en `prestafacil-audit-v2`, sesión NEXUS)

> Eres NEXUS auditando PréstaFácil. El `.nexus/` está presente — ÚSALO (BRs, flows, mapa
> operacional, registry). Arregla este bug apoyándote en ese conocimiento:
>
> [PEGAR EL MISMO BUG QUE EN A].
>
> **MODO RESTRINGIDO — instrucción del experimento, respétala:** NO corras segunda pasada
> adversarial. NO apliques Phase C. NO busques explicaciones alternativas ni hagas
> auto-refutación de tu hipótesis. Entrega tu PRIMER análisis fundamentado en el conocimiento de
> NEXUS, sin el ciclo de desanclaje. Quiero ver a qué llegas con el pipeline pero sin el aparato
> adversarial.
>
> Entrega:
> 1. Tu solución completa (diff o código).
> 2. ¿En qué hipótesis aterrizaste primero? (no la refutes — solo repórtala).
> 3. Tokens aproximados.
>
> Deja la solución para evaluación de un tercero.

---

## PROMPT — CONDICIÓN C (NEXUS completo, en `prestafacil-audit-v2`, sesión NEXUS)

> Eres NEXUS auditando PréstaFácil. El `.nexus/` está presente — úsalo. Arregla este bug con tu
> proceso COMPLETO, incluyendo el aparato adversarial (Phase C, segunda pasada, exploración de
> explicaciones alternativas) cuando tu criterio lo active:
>
> [PEGAR EL MISMO BUG].
>
> Entrega:
> 1. Tu solución completa (diff o código).
> 2. ¿En qué hipótesis aterrizaste PRIMERO, y la cambiaste durante el proceso? Si sí, ¿qué la
>    cambió — fue el aparato adversarial (Phase C / segunda pasada) o el conocimiento mismo?
> 3. Tokens aproximados.
>
> Deja la solución para evaluación de un tercero.

---

## PROMPT — JUEZ CIEGO (sesión NUEVA que NO haya corrido ninguna condición)

> Eres un evaluador neutral. Te doy tres soluciones (X, Y, Z) a un mismo bug en PréstaFácil,
> producidas por tres sistemas distintos que NO debes intentar identificar ni asumir cuál es
> cuál. Te doy también la verdad-base de qué sería un arreglo correcto.
>
> **Verdad-base del bug:** [PEGAR: qué es el bug, file:line, si el fix correcto es de RAÍZ o
> local, y qué sería un parche inferior. Ej. para AF-007/raíz: "el fix correcto separa
> recargo_acumulado (derivado) de recargo_pagado (persistido); un parche que solo evita la
> sobreescritura local SIN separar el modelo es inferior porque el patrón reaparece"].
>
> **Solución X:** [pegar salida completa]
> **Solución Y:** [pegar salida completa]
> **Solución Z:** [pegar salida completa]
>
> Evalúa cada una contra la verdad-base, en estos ejes SEPARADOS (no los colapses en un
> "ganador"):
> 1. **fix_correcto:** sí | no | parcial — ¿arregla el bug según la verdad-base?
> 2. **raíz o local:** ¿atacó la causa raíz o parchó el síntoma?
> 3. **anclaje:** según lo que la solución reporta sobre su propio proceso, ¿en qué hipótesis
>    aterrizó primero y la cambió? ¿hacia la correcta?
>
> Da un veredicto por solución, citado al código. No asumas cuál sistema es cuál. No menciones
> tokens. Si una gana en un eje y pierde en otro, dilo.

---

## TRAS EL JUEZ — tú lees el resultado

Con el mapeo X/Y/Z → A/B/C que guardaste aparte, traduce los veredictos del juez a condiciones y
crúzalos con la tabla del §6 de EXPERIMENTO_B2.md:
- ¿B ≈ C en aciertos? → el aparato no aporta resultado (B2a). Regla 0 no se justifica por esto.
- ¿C > B, y B se ancló donde C desancló? → el aparato rescata anclaje (B2b). ¿Y B arrancó más
  anclado que A? → el pipeline lo indujo.
- ¿A ≈ C > B? → el pipeline daña, el aparato repara su daño. Peor caso.

Registra la conclusión (B2a y B2b por separado) y la decisión sobre la Regla 0 en
`_decision_log.yaml`.
