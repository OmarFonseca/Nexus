# PLAN · Verificación de las correcciones, sobre dos repos desde cero

```yaml
plan_id: PLAN-20260905-verificacion-correcciones
status: approved_for_execution
ejecuta: una sesión nueva con Sonnet, NO la que hizo las correcciones
mide: nexus/DESIGN_cobertura-correcciones.md, fases I · J · K · L · M · N · O · P · Q · R
antecede_a: fases G y H de DESIGN_conocimiento-consultable.md
repos: framework (~/.claude), app (C:/Proyectos_MOFV/nexus-desktop), banco (C:/Proyectos_MOFV/Nexus_bancos)
regla_central: se documenta TODO, se corrige NADA durante la ejecución (igual que el plan anterior)
```

> Antecedente: `PLAN_cobertura-universal.md` midió cinco arquitecturas y encontró 17 defectos en
> 7 familias. Las correcciones ya están aplicadas y falsadas contra artefactos en disco. Este
> plan las prueba **desde cero**, con el pipeline corriendo otra vez sobre dos de esos cinco
> repos, para ver si el conocimiento nace bien, no solo si se lee bien.

---

## 0. Cómo usar este documento

1. **Eres una sesión nueva.** El contexto que necesitas está en `~/.claude/CLAUDE.md`,
   `nexus/EVAL_cobertura-universal.md` (los 17 defectos y la comprobación de causas C1–C10) y
   `nexus/DESIGN_cobertura-correcciones.md` (qué se corrigió y por qué).
2. **No corriges nada.** Si algo falla, se documenta con el formato de §5 y se sigue. La única
   excepción es un bloqueante: rodeo mínimo, marcado como tal, y el rodeo también es un defecto.
3. **Borrón y cuenta nueva en los dos repos.** Se borra el `.nexus/` anterior y el `CLAUDE.md`
   que dejó el pipeline: el punto es ver nacer el conocimiento con NEXUS ya corregido, no
   reindexar el viejo. Guarda copia del `.nexus/` anterior en
   `Nexus_bancos/_nexus_run_scripts/verificacion/<id>/antes/` para poder comparar.
4. **Todo lo que se afirma se mide**, con el comando que lo produjo al lado.
5. **Commit por repo** en el framework. Sin push. Los clones del banco no se commitean.
6. **Plan vivo** en `~/.claude/.nexus/_plan-verificacion.md`, con el formato de `GUIA-PLAN-VIVO.md`.

---

## 1. Los dos repos, y por qué estos

De los cinco anteriores se eligen los dos que entre ambos tocan **las diez fases**:

| Repo | Qué prueba que ningún otro prueba |
|---|---|
| **spring_rw** (Java + Spring, REST + GraphQL, 7 tablas SQL en una sola migración, 142 archivos) | **P** (el perfil `sql` por señal de ruta: era el caso que quedaba fuera por `min_files: 3`), **N** (grafo de llamadas de Java: 0 aristas antes, 1.170 después), **I** en su variante de comandos, y la doble API que ya salió bien y no debe romperse |
| **react_rw** (React + Redux, sin backend, 45 archivos) | **I** en su variante de `route` como objeto (perdía 8 de 9 comandos), **P2** (la Regla 0 ahora ofrece `--usos` y no ejemplos de tablas, en un repo que no tiene tablas), y es el **único con brazo A limpio** medido: sirve de referencia de costo |

Los otros tres no se corren: microdemo y agentes no aportan una fase que estos dos no cubran, y
jaffle ya fue falsado directamente contra su artefacto en disco (datos 0 → 5).

**Estado de partida, medido hoy con el índice ya corregido** (esto es lo que debe MEJORAR, no
igualarse, cuando el pipeline vuelva a correr):

| Repo | comandos | datos | símbolos | llamadas |
|---|---|---|---|---|
| spring_rw | 48 | **0** | 470 | 4.492 |
| react_rw | 9 | 0 | 68 | 879 |

`spring_rw` con datos = 0 es la prueba de fuego de la fase P: el perfil `sql` se corrigió, pero
el artefacto actual se escribió ANTES de la corrección. Solo una corrida nueva puede decir si
ahora sí modela las 7 tablas.

---

## 2. Preparación (una vez)

1. Confirmar la versión bajo prueba y anotarla en el registro: `git -C ~/.claude log --oneline -1`
   y `git -C C:/Proyectos_MOFV/nexus-desktop log --oneline -1`. Deben incluir los commits de las
   correcciones (`6be67ec`, `59a47dd`, `f4a3832` en la app; `83db8b3`, `65c3caa` en el framework).
2. Sanidad, todo en verde antes de empezar: `check_indice.py`, `check_lexico.py`,
   `check-consistency.py`, `check_gates.py`, `check_routing.py`, `check_validacion.py`,
   `test_indice_consulta.py`, `test_indice_sessionstart.py`, y `bench/bench_indice.py` de la app.
3. **El binario que se usa es el local**: `C:/Proyectos_MOFV/nexus-desktop/src-tauri/target/release/app.exe`.
   Reinstalar el `.msi` exige elevación que este entorno no tiene (motivo en
   `PLAN_cobertura-universal.md` §3). Para confirmar que el binario trae las correcciones, la
   cadena `LECTURA-PARCIAL` **no sirve**: se arma en tiempo de ejecución y no existe literal
   en el ejecutable. Usar en su lugar un mensaje que sí está completo en el binario:
   `no esta en registry_of_projects.yaml` (fase M) y `purgado:` (fase O). Comprobado el
   2026-09-05: buscar la cadena compuesta daba un falso negativo.
4. Crear `nexus/EVAL_verificacion-correcciones.md` y
   `Nexus_bancos/_nexus_run_scripts/verificacion/`.

---

## 3. Protocolo por repo (V1 a V8)

Cada paso deja su archivo en `Nexus_bancos/_nexus_run_scripts/verificacion/<id>/`.

**V1 · Borrón y cuenta nueva.** Copiar `.nexus/` a `<id>/antes/`, borrar `.nexus/`,
`.nexus_preview/` y el `CLAUDE.md` del repo. `git -C <repo> status` para confirmar que el
código del proyecto queda intacto. Guardar `00_estado_inicial.txt` con los conteos de la tabla
de §1 (los de ANTES, para el control de cambio).

**V2 · Pipeline completo, medido.**
```
python Nexus_bancos/_nexus_run_scripts/corrida_pipeline.py <repo> --modelo sonnet \
  --salida verificacion/<id>/02_corrida.json
```
Registrar minutos y USD por etapa, turnos, pausas, preguntas diferidas, y si llegó a READY.
Comparar con la corrida anterior del mismo repo (spring_rw: 27,4 min / 8,11 USD; react_rw:
38,1 min / 8,94 USD en dos corridas por el límite de sesión).

**V3 · Los artefactos, y la fase Q en vivo.**
```
python ~/.claude/nexus/tools/validar_artefacto.py <repo>/.nexus/<cada>.yaml --tipo <tipo>
```
Los diez deben dar código 0. Además, buscar en `bitacora.md` la **salida del validador dentro
del `objective_check`** de cada skill: si el bloque de validación que se agregó a las cinco
skills se ejecutó de verdad, ahí está su rastro. Si no aparece, es un defecto de la fase Q
(la instrucción está escrita y la skill no la corre).

Luego los conteos contra la verdad de referencia que ya existe en
`_nexus_run_scripts/cobertura/<id>/01_verdad.md` (no se vuelve a escribir a mano).

**V4 · El índice: productor contra almacén.**
```
BIN="C:/Proyectos_MOFV/nexus-desktop/src-tauri/target/release/app.exe"
"$BIN" --indexar <id>            # con el project_id, no con la ruta
```
Tabla de una fila por colección: conteo en el artefacto y conteo en la base. **Cero diferencias
es el criterio**; una diferencia que el propio indexador declare como hallazgo
`LECTURA-PARCIAL` o `LECTURA-VACIA` cuenta como fase J funcionando, y hay que reportarla igual.

**V5 · La app.**
```
cd C:/Proyectos_MOFV/nexus-desktop && npm run dev -- --port 5199 --strictPort   (en segundo plano)
python bench/probar_atlas.py <id> <repo>
```
Las 9 páginas, el botón, la consola, los desbordes en 960/1120/1600 (**la fase R espera 0**), y
el refresco por debajo de 5 minutos. Capturas a `<id>/05_capturas/`.

**V6 · La consulta, con los TRES brazos.**
```
python banco_promesa.py --modelo sonnet --solo <preguntas> --brazos A,B,C
```
A = Claude limpio · C = NEXUS instalado sin conocimiento del repo · B = todo.
**B − C es el valor del conocimiento; C − A es el impuesto de la instalación** (medido hoy en
~26.000 tokens por sesión, C/A = 1,69 en una pregunta real).

Seis preguntas por repo: las tres que ya existen (para comparar contra la corrida anterior) y
tres nuevas de las clases que el banco anterior **nunca midió**, que son donde el índice
debería ganar:

| Clase | spring_rw | react_rw |
|---|---|---|
| C7 riesgos | ¿Qué hallazgos críticos o importantes tiene este sistema, con archivo y línea? | ídem |
| C8 decisiones | ¿Qué decidió NEXUS por su cuenta al analizar este repo y qué quedó pendiente de mi respuesta? | ídem |
| C10 linaje | Si cambio la tabla `articles`, ¿qué la escribe y qué la lee? | Si cambio `agent.js`, ¿qué componentes dependen de él? |

**V7 · Reuso entre proyectos (fase L).**
```
python ~/.claude/nexus/tools/indice_consulta.py --buscar "JWT"
python ~/.claude/nexus/tools/indice_consulta.py --buscar "JWT" --por-proyecto 3
```
El primero debe traer `proyectos` con el recuento de TODOS los que tienen coincidencias y
`proyectos_sin_mostrar` si recorta; el segundo, al menos un resultado de cada uno.

**V8 · Registro y commit** en el framework: `verificacion: <id> medido, N defectos`.

---

## 4. Qué se espera de cada fase, y cómo se declara si falla

Esta es la tabla de veredicto. Se sella antes de correr.

| Fase | Qué se espera, medido | Dónde se ve |
|---|---|---|
| I | spring_rw ≥ 40 comandos; react_rw 9 comandos con sus rutas | V4 |
| J | si alguna colección pierde elementos, hay hallazgo `LECTURA-PARCIAL` con los dos conteos | V4 |
| K | el brazo A no falla por credencial en ninguna de las 12 corridas | V6 |
| L | `--buscar JWT` nombra los tres proyectos; `--por-proyecto 3` muestra los tres | V7 |
| M | `--indexar <algo que no existe>` responde con el mensaje, no con un cero mudo | V4 |
| N | spring_rw: ≥ 500 aristas `llama` en `.java`; `--usos` sobre un método real responde | V4 |
| O | ningún proyecto duplicado ni huérfano; si el id del registry difiere del de `_state.yaml`, hay hallazgo | V4 |
| **P** | **spring_rw modela ≥ 7 unidades de datos** (hoy 0); la Regla 0 de react_rw ofrece `--usos` y no ejemplos de tablas | V3, V6 |
| Q | la salida del validador aparece en el `objective_check` de las 5 skills en la bitácora | V3 |
| R | 0 desbordes en los dos repos | V5 |

Una fase que no cumple **no se corrige**: se registra con su evidencia y se decide después.

---

## 5. El registro de defectos

Mismo formato que el plan anterior (`EVAL_cobertura-universal.md` §5), con dos campos más:

```yaml
- id: VER-<id>-NNN
  fase_que_deberia_cubrirlo: I | J | K | L | M | N | O | P | Q | R | ninguna
  regresion: si | no          # ¿funcionaba antes de las correcciones y ahora no?
  ...
```

Una **regresión** es lo más grave que puede encontrar este plan: significa que una corrección
rompió algo que ya servía. Se reporta de inmediato al architect, sin esperar al cierre.

---

## 6. Presupuesto

| Concepto | Estimado |
|---|---|
| Pipeline spring_rw | 8 a 10 USD, 30 min |
| Pipeline react_rw | 4 a 6 USD, 20 min |
| Banco, 12 corridas (6 preguntas × 2 repos... × 3 brazos = 36 corridas cortas) | 4 a 6 USD |
| **Total** | **16 a 22 USD, unas 3 horas de pared** |

---

## 7. Cierre

1. Tabla de control de cambio **antes y después** por repo: los conteos de §1 contra los nuevos.
2. Veredicto por fase con la tabla de §4: cumple / no cumple / no se pudo medir.
3. Las regresiones, si las hay, primero.
4. Recomendación sobre lo que sigue: si las diez fases cumplen, quedan libres la fase G (sanear
   los artefactos rotos que ya se conocían) y la fase H (medir con Sonnet, Opus y Haiku) del
   `DESIGN_conocimiento-consultable.md`, esta vez sobre una base que no pierde conocimiento.

## 8. Lo que este plan NO hace

- No corrige nada durante la ejecución.
- No agrega perfiles de stack nuevos.
- No vuelve a escribir la verdad de referencia: usa la de `cobertura/<id>/01_verdad.md`.
- No mide los otros tres repos ni con otros modelos: eso es la fase H, después.
