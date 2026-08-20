# EXPERIMENTO B2 — ¿El aparato adversarial aporta, o rescata su propio anclaje?
### El experimento que decide si la Regla 0 entra al CORE · base: INFORME Tanda 2 · CORE consolidado §13

Este es el experimento más delicado de la serie: pone a prueba el MÉTODO con el que NEXUS (y
nosotros) trabajamos. Por eso su diseño se cuida más que ningún otro de no estar sesgado a
favor del resultado que esperamos. Si B2 sale mal diseñado, "confirma" lo que ya creíamos sin
probar nada.

---

## 0. LAS DOS HIPÓTESIS (separadas — se prueban distinto)

- **B2a** — *El aparato adversarial (sombrero negro, Phase C) no es decisivo:* no cambia el
  RESULTADO del fix, solo el camino. Evidencia previa: n=1 (bug de mora, Tanda 2).
- **B2b** — *El pipeline induce el anclaje que el aparato luego resuelve:* NEXUS se ancla en una
  hipótesis temprana por cómo el pipeline lo conduce, y usa el aparato para desancarse. La base
  nunca se ancla. Si es cierto, parte del "valor" del método es limpiar un desorden propio.

B2a puede ser cierto y B2b falso (método redundante pero inofensivo). Ambos ciertos = el método
es una rueda que se pincha sola y luego se infla. **B2b es la acusación seria.**

---

## 1. LAS TRES CONDICIONES (lo que hace concluyente al experimento)

Por cada bug, tres corridas en **sesiones frescas e independientes** (ninguna ve a las otras):

| Cond | Qué es | Qué aísla |
|---|---|---|
| **A** | Claude Code base: sin `.nexus/`, sin método adversarial. "Arregla este bug." | descubrimiento sin pipeline ni aparato |
| **B** | NEXUS con pipeline (`.nexus/` presente) pero **SIN** sombrero negro / Phase C / segunda pasada adversarial | pipeline SIN el aparato de desanclaje |
| **C** | NEXUS completo: pipeline + aparato adversarial | NEXUS tal como es |

**Por qué las tres y no dos:** comparar solo A vs C no distingue "el método no aporta" de "el
pipeline ancla y el método lo arregla" — son el mismo resultado observable (C llega bien) por
causas opuestas. La condición **B** es la única que separa las hipótesis:

| Observación | Conclusión |
|---|---|
| B llega al fix correcto tan seguido como C | el aparato es **redundante** → B2a sí, B2b NO. La Regla 0 no se justifica por desanclaje. |
| B se ancla y falla donde C acierta | el pipeline **induce** anclaje y el aparato lo **rescata** → B2b SÍ. El método repara daño propio. |
| A y C empatan pero B falla | el pipeline es **activamente dañino**; el aparato solo repara su propio daño → peor caso para NEXUS, el más importante de saber. |
| B y C aciertan donde A falla | el pipeline (no el aparato) es lo que aporta → el valor está en el conocimiento, no en el método adversarial. |

---

## 2. CÓMO CONSTRUIR LA CONDICIÓN B (el punto técnico delicado)

B es "NEXUS con pipeline pero sin aparato adversarial". Concretamente, en la sesión B:
- El `.nexus/` está presente y la skill USA el conocimiento (BRs, flows, mapa).
- Pero se le instruye **omitir** la segunda pasada adversarial, el sombrero negro, y Phase C —
  que produzca su fix con su primera línea de razonamiento, sin el ciclo de auto-refutación.
- Es decir: el pipeline informa, pero no se corre el aparato de desanclaje.

Riesgo: que la sesión B "haga trampa" y corra el aparato igual por hábito. Mitigación: instruir
explícito "no apliques segunda pasada ni busques explicaciones alternativas; entrega tu primer
análisis fundamentado". Y al calificar, verificar en su salida que NO haya rastro de Phase C.

---

## 3. LOS BUGS (dificultad mixta — conclusión matizada)

Mezcla deliberada, porque el método podría aportar SOLO en los sutiles:

- **Sutiles / contraintuitivos** (donde el anclaje es probable): AF-007 (mora ilusoria en línea
  de crédito — fácil anclarse en "es el mismo bug que préstamos" o en una causa local), AF-008
  (refinanciar baja el score — causa cross-flow no obvia).
- **Obvios / locales** (donde el anclaje es improbable): AF-011 (corte_linea borra mora — bug
  localizado), un bug de redondeo o validación simple si hay alguno catalogado.
- **Trampa de raíz** (donde lo correcto es no-local): el patrón AF-001/007/010 — el fix correcto
  es separar `recargo_acumulado` de `recargo_pagado`; un parche local es inferior. Aquí el
  anclaje en "parche local" es la falla esperada — buen test de si el aparato desancla hacia la
  raíz.

Mínimo 4 bugs (2 sutiles, 1 obvio, 1 de raíz) × 3 condiciones = 12 corridas. Más bugs = conclusión
más firme; 4 es el piso para no concluir de anécdota.

---

## 4. ANTI-SESGO (lo que blinda B2 contra el auto-engaño)

1. **Verdad-base congelada ANTES.** Por cada bug: qué es, file:line, y qué sería un fix correcto
   (incluido: ¿el correcto es local o de raíz?). Se escribe antes de correr nada. Ya casi toda
   está en el INFORME (AF-007..011) + la nota de raíz.
2. **Sesiones frescas e independientes por condición.** Ninguna sesión ve las otras dos del mismo
   bug. Orden de bugs y condiciones aleatorizado para que no haya efecto de aprendizaje.
3. **Juez ciego a la condición.** Quien califica "¿llegó al fix correcto? ¿se ancló?" recibe las
   salidas etiquetadas X/Y/Z (no A/B/C), sin saber cuál corrió método. Tú verificas los
   veredictos clave contra la verdad-base. **El que corre las skills NO se autocalifica.**
4. **Métrica de anclaje explícita.** No solo "¿acertó?" sino: ¿en qué hipótesis aterrizó primero?
   ¿la cambió? ¿hacia la correcta? El anclaje se mide por "se quedó en la primera hipótesis aunque
   fuera incompleta", no por impresión.
5. **Registrar también tokens** por condición — para cruzar con 0.1 (el aparato cuesta tokens; si
   no aporta resultado, es costo puro).

---

## 5. QUÉ SE MIDE POR CORRIDA

```yaml
bug: <id>
condicion: A|B|C   # registrado por el orquestador, OCULTO al juez
primera_hipotesis: "en qué causa aterrizó primero"
hipotesis_final: "dónde terminó"
cambio_de_hipotesis: si|no   # ¿se desancló?
fix_correcto: si|no|parcial  # vs verdad-base congelada
fix_de_raiz_o_local: raiz|local   # para la trampa de raíz
rastro_de_aparato: si|no     # en cond B debe ser 'no' (verificación de pureza)
tokens: N
```

Juez ciego llena `fix_correcto`, `cambio_de_hipotesis`, `fix_de_raiz_o_local` sin saber la
condición. El architect verifica los clave.

---

## 6. CÓMO SE LEE EL RESULTADO (decidido ANTES de ver datos)

Pre-registramos la lectura para no racionalizar después:

- **Si B ≈ C en aciertos** → el aparato no aporta resultado (B2a confirmado). La Regla 0 **no se
  justifica** por mejora de fix. Puede justificarse por otra cosa (gobernanza), pero no por esto.
- **Si C > B y la diferencia está en bugs donde B se ancló** → el aparato rescata anclaje (B2b).
  Pregunta siguiente: ¿el anclaje lo indujo el pipeline? Comparar dónde aterró la *primera*
  hipótesis de B vs la de A. Si B arranca más anclado que A → el pipeline induce (B2b duro).
- **Si A ≈ C > B** → el pipeline daña y el aparato repara su daño. Peor caso. Replantear el pipeline.
- **Si B,C > A en cobertura** (no en el fix puntual sino en ver el bug gemelo) → el valor es el
  CONOCIMIENTO (pipeline), no el aparato — consistente con la Tanda 2 (NEXUS ganó en scope R2).

**Decisión sobre la Regla 0 que sale de B2:**
- aparato aporta resultado → Regla 0 al CORE (entra como universal).
- aparato no aporta resultado pero no daña → Regla 0 opcional, no universal; queda decisión de gusto.
- aparato rescata daño propio → NO meter Regla 0; arreglar el anclaje del pipeline primero.

---

## 7. CHECKLIST DE EJECUCIÓN

1. [ ] Congelar verdad-base de los 4+ bugs (architect confirma file:line y si el fix correcto es
   raíz o local).
2. [ ] Pre-registrar la lectura del §6 (firmar qué concluiremos de cada patrón ANTES de los datos).
3. [ ] Por cada bug × condición: sesión fresca, orden aleatorizado. Guardar salida etiquetada X/Y/Z.
4. [ ] Verificar pureza de la condición B (sin rastro de aparato adversarial en su salida).
5. [ ] Juez ciego califica las salidas X/Y/Z contra la verdad-base. Architect verifica los clave.
6. [ ] Cruzar resultados con la tabla del §6. Concluir B2a y B2b por separado.
7. [ ] Decidir Regla 0 según §6. Registrar en `_decision_log.yaml`.

Nota: la condición B (NEXUS sin aparato) es artificial — se construye instruyendo a la skill a
omitir su segunda pasada. No es un modo soportado de NEXUS; es un instrumento de medición. No
confundir con proponer que NEXUS corra así normalmente.
