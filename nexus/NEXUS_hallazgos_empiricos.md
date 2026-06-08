# NEXUS — Registro de hallazgos para corregir y mejorar
### Fuente: experimento empírico sobre PréstaFácil (Tanda 1 + Tanda 2) · 2026-06-06/07
### Base documental previa: AUDIT-2026-06-05 · CORE v1.19.0

Este registro lista SOLO hallazgos sobre NEXUS mismo (no sobre la app), con evidencia de
ejecución, para corregir y mejorar el framework. Cada uno: qué se observó, dónde, severidad,
y la mejora propuesta. Ordenado por prioridad de acción.

Leyenda severidad: 🔴 corregir ya · 🟡 mejorar pronto · 🔵 considerar.

---

## A. INSTALACIÓN / INTEGRIDAD (lo más barato y lo más urgente)

### A1 🔴 CORE instalado desincronizado del CORE corregido
- **Observado:** el `~/.claude/nexus/CORE.md` instalado tenía BOM + 38 líneas stale ("Header de
  Ejecucion" sin acento, stamps `1.6.0`) — las correcciones de AUDIT-2026-06-05 nunca llegaron a
  la copia activa. Apareció en Tanda 1 (meta-6.2) y se confirmó en Tanda 2 (T2.0).
- **Además:** Regla 0 / gate 95% / §13 "Pre-fase de skill" **no existían en ningún archivo del
  disco** — se redactaron pero nunca se materializaron en la instalación (T2.0).
- **Estado:** reinstalado en T2.0 desde la copia v1.19.0 sin BOM (backup `.bak-20260606-190502`).
- **Mejora:** verificar que la instalación activa = los archivos corregidos. Idealmente, un check
  de HEALTH `core_install_matches_canonical` que compare hash del CORE instalado vs el de
  referencia. **Causa raíz: no hay verificación de que "lo corregido" = "lo instalado".**

### A2 🟡 Gate de git duro sin mensaje claro
- **Observado:** sin `git init`, NEXUS rehúsa auditar una carpeta suelta (Tanda 1 meta-6.1).
- **Mejora:** está bien que lo exija (necesita git para drift), pero debe **decirlo al inicio**
  con la instrucción exacta (`git init`), no fallar a media corrida. Mensaje de pre-fase.

---

## B. SESGOS DE AUTO-VALIDACIÓN (lo que el experimento cazó — el corazón de "mejorar NEXUS")

### B1 🔴 Phase C ceremonial en validate (no volteó nada)
- **Observado:** validate corrió Phase C pero no cambió ninguna conclusión (T2.5 #2). El método
  adversarial se ejecutó como rito, sin efecto.
- **Conexión:** es el riesgo de anti-simulación que ya temíamos. Aquí confirmado empíricamente.
- **Mejora:** aplicar la regla de anti-simulación — si Phase C no cambia nada, declararlo
  explícitamente ("Phase C corrida, 0 conclusiones alteradas") en vez de presentarla como rigor.
  Un Phase C que nunca voltea nada es señal de teatro, no de robustez.

### B2 🔴 El aparato adversarial (sombrero negro) NO fue decisivo — y NEXUS lo necesitó para
       corregir SU PROPIO error
- **Observado (A/B ciego, T2.10, H2 REFUTADA):** NEXUS usó el sombrero negro para pasar de su
  opción-A a la opción-B correcta. La **base llegó directo a la opción-B sin sombrero negro.** El
  anti-sesgo que la Tanda 2 vendía como "lo que mueve la aguja" resolvió un anclaje que el propio
  NEXUS creó; la base nunca se ancló.
- **Implicación seria:** parte del valor que NEXUS se atribuye (R5 anti-sesgo) puede ser el
  framework resolviendo problemas que el framework mismo introduce.
- **Mejora:** no es eliminar el método, pero sí **dejar de contar como "valor único" el
  desanclaje de errores auto-inducidos.** Medir el método contra un baseline sin método, no
  contra la primera hipótesis de NEXUS. Investigar si el pipeline induce anclaje temprano.

### B3 🟡 RPE auto-validado por su propio dogfood
- **Observado:** rpe se validó corriéndose sobre sí mismo (T2.5 #3); además disparó su gate
  `WARN_LOW_VALUE_OVERHEAD` (1 raíz/5 nodos = orden obvio) salvo con ≥8 hallazgos (T2.8).
- **Y:** rpe modela `fix→fix`, no `decisión→información` — el verdadero primer paso (una
  bifurcación/decisión) queda invisible en el orden topológico (T2.8, sesgo RPE-L1).
- **Mejora:** candidata fuerte de la decisión 1.1 (adelgazar). Su caso de uso es estrecho
  (≥8 hallazgos cross-fix) y su modelo no captura decisiones. Evaluar convertirla en modo de
  otra skill, no skill independiente.

### B4 🟡 testing cazó el false_fix pero informado por el pipeline previo
- **Observado:** testing detectó correctamente que el parche anterior era el false_fix (su
  examen estrella, T2.3) — PERO estaba informado por el pipeline que ya había hallado el bug
  (T2.5 #10). No prueba descubrimiento independiente.
- **Matiz a favor:** sí pasó su examen; el cap [I] de debug demostró no ser vacío (su falso
  `PASSED` lo validó, T2.5 #9).
- **Mejora:** medir testing en un escenario donde el false_fix NO haya sido pre-señalado por
  otra skill, para aislar su valor de descubrimiento real.

---

## C. SESGO DEL MONOLITO (apareció 3 veces — patrón, no incidente)

### C1 🟡 Scoping file-level inútil cuando un archivo concentra el código
- **Observado (3 apariciones):** `services.py` (~1000 líneas, 60% del código) re-dispara el falso
  `impact_explosion` file-level en REGISTRY (T2.5 #7: marcaría 29/31 pending), en SENTINEL en cada
  fix (T2.9), y la invalidación a nivel-unit es **no-op** porque los 24 units son endpoints en
  `understanding: unknown` — la comprensión real vive en flows + registry (T2.9).
- **Mitigación aplicada manualmente:** proximidad de línea en vez de archivo.
- **Mejora:** el scoping de impacto debe operar a **nivel de función/bloque o de flow**, no de
  archivo. Cuando un archivo supera un umbral de tamaño, el file-level pierde sentido. Esto
  afecta a registry, sentinel, y la fórmula de impact_set (§10.1).

---

## D. ECONOMÍA DEL PIPELINE (dónde se concentra el costo y el valor)

### D1 🟡 EXTRACT es el cuello de botella económico
- **Observado:** EXTRACT procesa 1 flujo/invocación, ~12k tokens c/u (Tanda 1 meta-6.3). En la
  app, 7 flujos = ~72k solo en extract. Es la pieza más cara del pipeline.
- **Mejora:** evaluar batching de flujos por invocación, o un modo "extract ligero" para flujos
  de baja criticidad. El valor del pipeline se concentra en MAP→EXTRACT→AUDIT; el resto es
  andamiaje.

### D2 🟡 REGISTRY es estéril sin EXTRACT exhaustivo
- **Observado:** con 1 flujo, registry dio 0 ACs, 0 INVs, 7 BRs pending (Tanda 1 meta-6.3); se
  negó a congelar con 1/5 flujos (sección 2). Funciona, pero solo aporta si extract fue completo.
- **Mejora:** registry debería **declarar su esterilidad** cuando extract fue parcial, en vez de
  producir un resultado vacío que parece output. "0 ACs porque extract cubrió 1/7 flujos."

---

## E. LÍMITE ESTRUCTURAL CONFIRMADO (no es bug, es naturaleza — documentarlo)

### E1 🔵 El scoping incremental arrastra puntos ciegos
- **Observado:** NEXUS no re-examina código no cambiado → omitió AF-009 y AF-011 que el baseline
  cold-read sí encontró (Tanda 1, secciones 4 y 5). Confirma el hilo H18 documental.
- **No es corregible sin perder la ventaja** (el ahorro de drift VIENE de no re-examinar todo).
- **Mejora:** documentar como límite conocido en CORE y en la recomendación de uso:
  **complementar cada audit de NEXUS con un cold-read amplio periódico.** El ciclo vivo es
  preciso y barato pero no sustituye una re-lectura amplia.

---

## F. LO QUE FUNCIONÓ (no tocar — valor confirmado empíricamente)

- **Cobertura cross-flow (R2):** NEXUS halló AF-007 (bug gemelo en la línea de crédito) que la
  base dejó vivo. Valor único real, difícil de replicar sin el mapa. **El caso más fuerte de NEXUS.**
- **code-review CR-1:** detectó divergencia código↔bitácora (fix_log cobraba AF-004 muerto cuando
  vivía). Ninguna otra skill compara contra fix_log. Valor único, especialmente en dominios
  regulados.
- **Ciclo de drift (sentinel):** detectó el hunk exacto, clasificó bien, knowledge_debt_score con
  fórmula §15.3 exacta, invalidó solo lo afectado (3/7 flujos), capturó la regresión AF-010
  vinculada a commit. Preciso y barato.
- **Honestidad epistémica en acción:** la decisión "rama B" (corregir la bitácora en vez de
  fingir el fix) es §2.6 funcionando. NEXUS distingue "arreglé el código" de "arreglé el registro".
- **Estabilidad cognitiva:** discover reprodujo Tanda 1 sin mismatches — la capa cognitiva es
  estable entre corridas (T2.1).

---

## G. VEREDICTO EMPÍRICO GLOBAL (para la decisión de adopción)

- **NEXUS NO arregla mejor un bug conocido.** A/B ciego con rúbrica pre-registrada: empate 6/6
  en causa raíz + fix correcto + verificación (R1/R4/R6), a 3-4× el costo en tokens.
- **NEXUS SÍ aporta en:** cobertura cross-flow (R2), gobernanza/trazabilidad (R5/R7), detección
  de divergencia código↔registro (CR-1), y mantenimiento incremental barato (drift).
- **La pregunta de producto, recalibrada:** no "¿NEXUS arregla mejor?" (no), sino "¿el
  blast-radius cross-flow + el audit trail valen el sobrecosto en este proyecto?". Sí para
  sistemas mantenidos, regulados, con acoplamiento cross-flow. No para bugs de un solo sitio en
  proyectos de pocos cambios.

---

## H. ACCIONES PRIORIZADAS

1. 🔴 **A1** — verificar/garantizar que el CORE instalado = el corregido (check en HEALTH).
2. 🔴 **B1** — aplicar anti-simulación a Phase C (declarar cuando no cambia nada).
3. 🔴 **B2** — dejar de contar el desanclaje auto-inducido como valor único; investigar anclaje
   temprano del pipeline.
4. 🟡 **C1** — scoping a nivel función/flow, no archivo (afecta registry, sentinel, §10.1).
5. 🟡 **D1/D2** — economía de EXTRACT (batching) + REGISTRY declara esterilidad.
6. 🟡 **B3** — decisión 1.1: rpe candidata a recortar (gate de bajo valor + modelo fix→fix).
7. 🔵 **E1** — documentar el límite del scoping incremental + recomendar cold-read periódico.

Nota: las acciones que tocan CORE o skills (C1, D2, B1) son de alto costo-de-error → pasan por
el protocolo (6 fases + M1-M4) y se registran en `_decision_log.yaml` antes de aplicarse.
