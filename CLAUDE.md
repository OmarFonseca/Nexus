# REGLA: SYNC DE FRAMEWORK NEXUS — consultar el manifiesto de acoplamiento

Antes de **agregar, editar o quitar cualquier cosa del framework NEXUS** —archivos en
`nexus/`, `skills/nexus-*/`, `hooks/`, los instaladores (`install.ps1`/`install.sh`), o el
template del `CLAUDE.md` de proyecto— **consultá `nexus/framework_coupling.md`** para saber
qué más hay que sincronizar. Ese manifiesto es la fuente única de "si tocás X, actualizá Y":
cubre lo mecánico (que el gate `pre-commit` bloquea igual) **y lo semántico** (que el gate NO
ve — cambiar el output de una skill que otra consume, agregar un hook sin cablearlo, etc.).

El `pre-commit` (`check-encoding.py` + `check-consistency.py`) es la red reactiva; el
manifiesto es el mapa proactivo. Si descubrís un acoplamiento que no está en el manifiesto,
**agregalo ahí** antes de cerrar la tarea. Aplica solo al trabajar sobre el repo del framework
(`~/.claude`); en proyectos normales, ignorá esta regla.

---

# REGLA: PLAN VIVO — disciplina de ejecución (obligatoria en toda actividad)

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
