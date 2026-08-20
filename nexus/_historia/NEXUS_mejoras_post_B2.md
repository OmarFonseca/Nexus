# NEXUS — Set de mejoras post-B2 (M1 + M2 + M3)
### Para Claude Code · origen: experimento empírico B2 · aplicar en `C:\Users\mixtli.fonseca\.claude\`

Tres mejoras al framework, derivadas de B2. **Son un conjunto coherente, no tres parches.**
Léelas como un todo antes de aplicar la primera — comparten una sola tesis y podrían parecer
contradictorias si se leen sueltas.

---

## 0. EL PRINCIPIO QUE LAS UNIFICA (léelo primero)

B2 mostró una cosa, en una frase: **NEXUS confió en su propia maquinaria (la ceremonia
adversarial y el conocimiento persistido como si fuera verdad) en vez de verificar contra el
código real — y eso lo hizo más caro y, en un caso, lo desvió hacia la respuesta equivocada,
mientras Claude base acertó reproduciendo el código.**

Las tres mejoras aplican esa única lección a tres puntos:
- **M1** — menos ceremonia que no aporta (aparato adversarial condicional, no default).
- **M2** — menos fe ciega en el conocimiento propio (BRs como hipótesis, no verdad).
- **M3** — más verificación empírica (reproducir antes de concluir la causa).

**Por qué NO se contradicen** (esto es clave — no las apliques como fuerzas opuestas):
M1 *quita* esfuerzo ceremonial (seis sombreros, Phase C corrida siempre); M3 *añade* esfuerzo
empírico (reproducir). No es "menos trabajo vs más trabajo" — es **reemplazar esfuerzo ritual
por esfuerzo que toca la realidad.** El total de tokens probablemente baja (el aparato era el
caro); lo que sube es la fracción de ese esfuerzo que verifica contra el código en vez de
razonar en el vacío. Si al aplicarlas sientes que M1 y M3 chocan, vuelve a esta frase.

---

## 1. LÍMITE DE LA EVIDENCIA (no sobre-concluyas)

B2 fue n=4 bugs, y **solo 1 (AF-008) discriminó** entre condiciones — los otros 3 los acertaron
todas. Y AF-008 tuvo un problema metodológico: su verdad-base se corrigió tras las corridas
adoptando la causa que halló la condición ganadora (circularidad parcial). **La evidencia es
sugestiva, no abrumadora.**

Por eso las tres mejoras están diseñadas para ser **seguras incluso si la evidencia fuera
débil**: M1 hace el aparato condicional (no lo elimina — si en alta incertidumbre sí valía, se
conserva); M2/M3 son de método general (no memorizan respuestas). Ninguna apuesta fuerte a que
B2 sea definitivo. Si más datos contradicen esto luego, ninguna mejora habrá hecho daño.

---

## 2. M1 — Aparato adversarial condicional, no default

**Hallazgo:** Phase C / seis sombreros / auto-refutación corridos por default no mejoraron la
corrección de ningún fix vs Claude base, costaron hasta 3× más tokens (pico 101k en AF-008), y
en AF-008 desviaron hacia la respuesta incorrecta.

**Mejora:** en fix, debug, validate, correct — el ciclo adversarial pasa de **obligatorio a
condicional**, disparado por los Cognitive Risk Indicators de CORE §2.5 (confianza baja,
contradicción, severidad alta), no en cada corrida.

**NO es:** eliminar el aparato. En alta incertidumbre puede valer; B2 refutó correrlo SIEMPRE,
no su existencia.

**Verificar antes:** ¿el gate de Cognitive Risk Indicators (§2.5) ya existe y puede ser el
disparador, o hay que definir el umbral? Dímelo, no lo asumas.

---

## 3. M2 — BRs del `.nexus` como hipótesis, no como verdad

**Hallazgo:** en AF-008, la BR-012 del `.nexus` ancló a NEXUS en una causa falsa que Claude base
(sin esa BR) evitó. El conocimiento persistido se trató como hecho cuando era una inferencia
previa.

**Mejora:** las skills que consumen BRs deben (a) tratarlas con su etiqueta de confianza
[E]/[I]/[H], no como verdad establecida, y (b) poder **contradecirlas** si el código actual las
refuta. Esto es aplicar el propio §2.3 HVP de NEXUS a su propio conocimiento — que hoy no hace.

**NO es:** ignorar las BRs. Siguen siendo la guía valiosa; lo que cambia es que dejan de ser
incuestionables. Una BR [I] o [H] es una pista, no un veredicto.

---

## 4. M3 — Reproducir antes de concluir la causa

**Hallazgo:** Claude base ganó AF-008 reproduciendo el comportamiento (corriendo el código,
observando); NEXUS razonó desde el modelo y no verificó contra la ejecución.

**Mejora:** en fix y debug, antes de CONCLUIR la causa de un bug, si el código se puede ejecutar,
reproducir y confirmar la causa contra la ejecución real. El conocimiento persistido (y las BRs
de M2) informan la hipótesis; la reproducción la confirma o la refuta. Anclar a §2.3 HVP:
reproducir es obtener evidencia [E] en vez de quedarse en [I]/[H].

**NO es (crítico):** un prompt que guíe hacia las respuestas de los bugs conocidos
(AF-007..011). Eso sería teaching-to-the-test — la skill memorizaría esos bugs y fallaría en
bugs nuevos. M3 es de método, debe servir para bugs que la skill nunca vio, y **debe poder
fallar** (si reproduce y aun así concluye mal, lo veremos). Si te encuentras escribiendo la
causa de un bug específico en el SKILL.md, detente — ese es el error que M3 previene, no comete.

---

## 5. ORDEN DE APLICACIÓN Y POR QUÉ

Aplica en este orden — **una a la vez, cada una por protocolo completo, deteniéndote para que el
architect confirme entre cada una:**

1. **M1 primero** — mayor impacto, mejor evidencia (el costo 3× es dato duro), y es "quitar"
   (más simple). Define el "menos ceremonia".
2. **M2 segundo** — la base epistémica: deja de tratar el conocimiento como verdad. M3 se apoya
   en esto.
3. **M3 tercero** — la verificación empírica que reemplaza la ceremonia que M1 quitó. Cierra el
   set: M1 sacó el ritual, M3 pone el empirismo en su lugar.

M2 y M3 son **las dos caras del fallo de AF-008** (M2: no le creas ciego al conocimiento; M3:
verifícalo reproduciendo) — tócalas como par, sobre las mismas skills (fix, debug). M1 es del
mismo espíritu pero independiente.

**Coherencia entre las tres:** las tres tocan fix/debug/validate/correct. NO las rediseñes tres
veces — al aplicar M1, ten presente que M2 y M3 vienen sobre las mismas skills, y deja el cambio
de M1 de forma que M2/M3 encajen encima sin reescribir.

---

## 6. REGLAS DE APLICACIÓN (para las tres)

1. Alto costo-de-error (tocan skills + rozan CORE §2.3/§2.5). **Protocolo completo por cada una:**
   M1 descomponer, M2 atacar tu propia propuesta, M4 etiquetar, veredicto. Muestra el análisis
   ANTES de tocar archivos. Espera confirmación del architect.
2. Backup de cada skill antes de editar. Una skill a la vez.
3. Tras cada cambio: verifica que `nexus-health` siga corriendo. Si se rompe, revierte del backup.
4. Registra cada una en `_decision_log.yaml` con B2 (y AF-008 para M2/M3) como origen, incluido
   el límite de evidencia de §1.
5. No commitees hasta que el architect apruebe cada mejora. La fuente de verdad es el repo
   committeado, no exports externos (lección de las divergencias de CORE de esta sesión).
6. Si el análisis con el método refuta alguna de estas propuestas (como pasó con A1), dilo y
   propón la correcta — estas son el punto de partida, no dogma.

---

## 7. ATAQUES QUE EL MÉTODO DEBE CONSIDERAR (te los adelanto para que no los omitas)

- **M1:** ¿hay un tipo de bug donde correr el aparato SIEMPRE sí valía y lo condicional lo
  pierde? ¿El gate de §2.5 captura ese caso?
- **M2:** ¿qué pasa cuando una BR está etiquetada [E] (verificada) — sigue siendo cuestionable
  si el código cambió desde su verificación? (sí — conecta con drift/sentinel).
- **M3:** ¿qué cuando el código NO se puede reproducir fácilmente (efectos externos, datos que
  no tienes)? La reproducción no puede ser obligatoria si es imposible — debe degradar a "marca
  la causa como [I] no confirmada" en vez de bloquear.

---

## RESUMEN

| | Quita / Añade | Skills | Evidencia |
|---|---|---|---|
| M1 | quita ceremonia adversarial por default | fix, debug, validate, correct | costo 3×, 0 mejora de fix |
| M2 | quita fe ciega en BRs propias | skills que consumen BRs | AF-008: BR ancló a causa falsa |
| M3 | añade reproducción empírica | fix, debug | AF-008: base ganó reproduciendo |

Principio único: **reemplazar confianza en la maquinaria propia por verificación contra el
código real.** Empieza por M1, con el análisis del método, sin tocar archivos hasta confirmar.
