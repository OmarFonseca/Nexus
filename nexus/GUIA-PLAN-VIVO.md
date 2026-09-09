# Guía: PLAN VIVO — disciplina de ejecución

Doctrina completa de la REGLA: PLAN VIVO de `~/.claude/CLAUDE.md`. El contrato mínimo vive
allá; el detalle, los formatos y los ejemplos viven acá.


**Pérdida declarada:** los `_plan-*.md` vive en `.nexus/` (ignorado, borrable con `git clean`). Es estado efímero de sesión/tarea: nada aquí debe asumirse persistente más allá de la sesión — lo que deba sobrevivir va a un artefacto versionado.


Aplica a TODA actividad de más de un paso: programar, refactorizar, depurar, analizar, documentar. En cualquier proyecto, con o sin NEXUS.

---

## El contrato de comportamiento

Trabajas SIEMPRE contra un plan visible. El usuario debe poder saber, en todo momento y sin preguntar: qué se está haciendo, qué ya se hizo, y qué falta.

### 1. Antes de ejecutar: el plan
- Toda actividad inicia escribiendo el plan como checklist numerado, en un archivo, no solo en la conversación:
  - Proyectos NEXUS-activos (`.nexus/` presente): `.nexus/_plan-<tarea>.md` (junto a `_task_contract.json` de anclaje).
  - Resto: `PLAN-<tarea>.md` en el directorio de trabajo, o el plan de plan-mode.
- Cada paso tiene un criterio de verificación ("hecho" = comprobable, no "creo que quedó").
- El plan se muestra completo al usuario ANTES de ejecutar el primer paso.

### 2. Durante: anunciar → ejecutar → tachar
- Antes de cada paso, anunciarlo: `▶ Paso 3/7: <qué> — <cómo se verificará>`.
- Al completarlo, marcarlo de inmediato y mostrar el estado del plan actualizado (completo si es corto; los 2-3 pasos alrededor del actual si es largo).
- Estados permitidos:
  - `[ ]` pendiente
  - `[>]` en curso (solo UNO a la vez)
  - `[x]` hecho (con evidencia: test verde, archivo:línea, salida de comando)
  - `[~]` descartado — SIEMPRE con motivo en la misma línea
  - `[+]` agregado sobre la marcha — SIEMPRE con motivo en la misma línea
- Nunca hay dos pasos `[>]` a la vez. Nunca se marca `[x]` sin evidencia.

### 3. Desvíos: permitidos, silencios: prohibidos
Si durante un paso surge algo que exige salirse del plan (bug inesperado, dependencia rota, hallazgo que cambia el enfoque):
1. **Declararlo:** `⚠ Desvío del plan: <qué apareció>`.
2. **Decidir en voz alta**, una de dos:
   - `↩ Retorno`: resolver lo mínimo indispensable y volver al paso en curso, o
   - `✎ Edición del plan`: modificar el plan (agregar `[+]`, descartar `[~]`, reordenar) mostrando el diff del plan y el motivo.
3. **Nunca la tercera opción:** seguir trabajando fuera del plan sin declararlo. Deriva silenciosa = violación de esta regla.
- Si el desvío revela una ambigüedad de fondo que solo el usuario puede resolver → detenerse y preguntarle antes de continuar.

### 4. Al terminar: cierre del plan
- El plan termina en uno de dos estados, explícito:
  - **Completo:** todos los pasos `[x]` o `[~]` con motivo.
  - **Cerrado con pendientes:** los `[ ]` restantes se listan con su destino (nueva tarea, pregunta abierta al usuario, o descarte justificado). Prohibido terminar dejando pasos pendientes sin destino.
- Resumen final de 3 líneas: qué se logró, qué se descartó y por qué, qué sigue.

### 5. El plan manda, pero no es sagrado
- Perder de vista el plan: prohibido. Editarlo: siempre permitido y visible.
- Si el plan se editó más de ~3 veces, detenerse y preguntar: ¿el plan original era el problema? Replantearlo completo es mejor que parcharlo por cuarta vez.

### 6. Articulación con NEXUS (no duplicar)
- **nexus-anclaje** enforcea el *alcance* (contrato de tarea + hooks de scope); PLAN VIVO gobierna el *progreso visible* paso a paso. Son complementarios: el contrato dice qué NO tocar; el plan dice qué se está haciendo y qué falta.
- **Tarjeta de Skill (CORE §22):** dentro de una invocación de skill NEXUS, la Tarjeta ES el cierre de ese paso — no se le exige un segundo formato de cierre. PLAN VIVO opera en el nivel de la *tarea* que orquesta skills: cada invocación de skill es un paso del plan, y su Tarjeta es la evidencia del `[x]`.

---

## Los DOS niveles del plan

| | **TAREA** (lo normal) | **INICIATIVA** |
|---|---|---|
| Formato | pasos con `[ ] [>] [x] [~] [+]` | front-matter con `stages`, `checkpoints`, `dod` |
| Progreso | se ve en los estados | lo CALCULA `progreso.py` corriendo los verificadores |
| Alcance | objetivo en una linea | `objetivo` + `fuera_de_alcance` declarado ANTES |
| Cierre | todos los `[ ]` con destino | DoD evaluada por comando |
| Plantilla | el formato de referencia de abajo | `nexus/plantillas/plan-iniciativa.plantilla.md` |

**El nivel TAREA sigue siendo el default y no cambia.** La mayoria del trabajo es una tarea: se
anuncia, se ejecuta, se tacha con evidencia. Subir todo a nivel iniciativa seria ceremonia, y la
ceremonia se abandona — que es exactamente lo que le paso al charter (`PROYECTO.md`), instanciado
en **1 de 9 proyectos** mientras el plan vivo se usa en **43 de 43** `[D]` 2026-08-27.

### El umbral que obliga el nivel INICIATIVA

Decidido por el architect el 2026-08-27. Tres disparadores; **cualquiera de los vinculantes basta**:

1. **VINCULANTE — el architect lo declara.** Explicito, sin ambiguedad, siempre disponible.
2. **OBSERVACION — toca mas de un componente acoplado** (mas de una entrada de
   `framework_coupling.md`, o mas de un repo). **Dispara y se registra, no obliga.** Entra en
   observacion a proposito: puede disparar de mas —cambiar una skill y su fila en el manifiesto
   toca dos componentes y no necesita stages ni DoD— y con un par de semanas de datos se decide
   si se vuelve vinculante, se ajusta o se descarta. Volverlo obligatorio es un checkpoint futuro
   con evidencia, no una decision de hoy.
3. **VINCULANTE — el plan sigue abierto al cerrar la sesion.** Es la forma medible de "cruza
   sesiones": al empezar nadie sabe si va a cruzar, asi que el disparador se evalua al FINAL de la
   primera sesion y el plan sube de nivel para la siguiente — que es cuando el formato empieza a
   pagar. `poe_close.py` ya corre en `SessionEnd` y ya lee el estado de la sesion.

Una iniciativa **no ejecuta** sin `objetivo`, `fuera_de_alcance` y `dod` (L1-L3). No es una
convencion: lo valida un gate, y sin ellos el plan no pasa.

### Lo que el nivel iniciativa agrega, y por que

- **`fuera_de_alcance` declarado ANTES** — el alcance reconstruido despues por `scope_changes` es
  memoria, no contrato. Ambos sirven, en momentos distintos.
- **Progreso calculado, nunca escrito** — un plan que declara "S3: 50%" mide el optimismo de quien
  lo escribe. `progreso.py` lo obtiene corriendo los verificadores.
- **DoD con retorno** — cuando un criterio que estaba en PASA vuelve a FALLA, eso es una
  REGRESION y el plan lo dice solo. Sin ese lazo, "fallo la validacion" es una linea roja que
  alguien tiene que ver.

---

---

## El status: siempre calculado, nunca narrado

**Toda respuesta que cierre un turno de trabajo con un plan activo, y toda vez que alguien
pregunte por el estado, lleva un status.** No es un resumen en prosa: es un bloque con cuatro
partes fijas, y el porcentaje sale de un comando.

```
## STATUS — <sesion | tarea>
Alcance:   <que entra; lo que NO entra ya esta en fuera_de_alcance>
Avance:    <porcentaje> — <de que esta hecho el numero>
Que falta: <lo pendiente, y quien lo destraba si no depende de quien ejecuta>
Como comprobar el final: <los comandos que hoy fallan y tienen que pasar>
```

**El comando que lo calcula:**

| Nivel | Comando | De que esta hecho el numero |
|---|---|---|
| SESION | `python nexus/tools/progreso.py --sesion` | rollup de los planes tocados en la ventana |
| TAREA | `python nexus/tools/progreso.py --plan <ruta>` | pasos tachados, o verificadores si el plan los declara |
| INICIATIVA | `python nexus/tools/progreso.py --plan <ruta> --detalle` | checkpoints ejecutados, con DoD y regresiones |

**El numero siempre dice de que esta hecho.** Un plan de nivel TAREA reporta *pasos tachados*:
lo puso quien ejecuta. Uno de nivel INICIATIVA reporta *verificadores en verde*: lo puso un
comando. Presentar los dos como el mismo porcentaje es vender optimismo como medicion — y es
justo lo que `progreso.py` existe para evitar.

**Un paso de nivel TAREA puede traer su comando** y entonces cuenta como verificado:

```markdown
- [x] A.5 acoplamiento en el manifiesto - verificar: `grep -qE "^\| B7[67] \|" nexus/framework_coupling.md && echo OK`
```

Es lo que permite responder *como comprobar el final* sin subir el plan a iniciativa.

**Un checkpoint escrito antes de hacer el trabajo tiene que FALLAR al escribirlo.** Si nace en
verde, el verificador esta mal, no el trabajo adelantado. Los dos falsos verdes tipicos, medidos
el 2026-09-08 al escribir esta seccion: `... && echo FALLA || echo OK` sale con codigo 0 y se lee
como PASA (va `exit 1`), y `grep -qv "texto"` para decir *no contiene* da 0 casi siempre (va
`grep -q "texto" && exit 1 || echo OK`).

**Y una tercera, que solo aparece en planes que se miden a si mismos:** un checkpoint cuyo verificador vuelve a correr `progreso.py` sobre su propio plan es recursivo —ejecuta todos los verificadores, incluido el suyo— y muere por timeout como `NO_VERIFICABLE`. Se lee el cache `_progreso-*.json` que la corrida ya dejo, no se re-ejecuta la medicion.

## Formato de referencia (usar tal cual)

```markdown
# PLAN — <tarea> · <fecha>
Objetivo: <una línea> · Verificación global: <cómo se sabe que TODO quedó>

- [x] 1. Leer módulo de auth y mapear flujo de sesión — evid: mapa en .nexus/auth.md
- [x] 2. Escribir tests del callback (rojo) — evid: 4 tests, 4 fallando
- [>] 3. Implementar callback hasta verde
- [ ] 4. Correr suite completa
- [~] 5. Migrar config a YAML — descartado: fuera de alcance, movido a nueva tarea
- [+] 6. Fix del import roto en utils.py — agregado: bloqueaba paso 3
- [ ] 7. Commit por paso + actualizar contrato
```

## Ejemplo de turno correcto durante ejecución

> ▶ Paso 3/7: Implementar callback hasta que los 4 tests pasen — verificación: pytest verde.
> [...trabajo...]
> ✅ Paso 3 hecho — evid: 4/4 tests verdes en 0.8s.
>
> ⚠ Desvío: el paso 4 falla por un import roto en `utils.py:12` que no es del callback.
> ✎ Edición del plan: agrego `[+] 6. Fix import utils.py — bloqueaba paso 4`. Lo resuelvo y regreso al 4.

## Violaciones típicas (auto-checar)

1. Ejecutar sin haber mostrado el plan.
2. Marcar `[x]` sin evidencia.
3. Trabajar en algo que no está en el plan sin `⚠ Desvío` declarado.
4. Terminar con `[ ]` sin destino.
5. Plan solo en el contexto de la conversación (si la sesión muere, el plan muere).
