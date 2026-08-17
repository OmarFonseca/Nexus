# Guía: exploración — el testimonio localiza, jamás delimita

Disciplina de territorio para cualquier proyecto con NEXUS. La petición del usuario dice por
dónde empezar, nunca dónde terminar: antes de modificar código se explora con comandos y se
produce un **parte de exploración**; el diff no puede tocar nada fuera de lo enumerado.
Origen: patrón medido — el agente trabaja sobre lo dicho en la conversación, no sobre lo que
existe (7 guardas que eran 8 · 5 escritores que eran 13 · 3 fuentes que eran 9 · 44 slots que
eran 47).

Tres actos, en orden, ninguno omisible dentro de su nivel:

1. **Interrogatorio** — agotar el testimonio: qué se pidió, qué archivos/símbolos nombra, qué asume.
2. **Exploración** — enumerar el territorio con comandos: qué existe alrededor, quién más
   escribe/lee/se comporta igual.
3. **Estudios** — medir lo que el ojo no ve: **ejecutar, no leer**, cuando la pregunta es de
   comportamiento.

**Regla anti-teatro:** toda enumeración cita el comando ejecutado y su salida, no una lista
plausible. "Los que encontré leyendo" y "todos los que hay" son enunciados distintos; solo el
segundo cierra un nivel, y solo un comando lo produce. (Al verificar presencia de texto en
prosa: colapsar `\s+` — grep línea a línea da falsos negativos; `hooks/PROMOTION.md`.)

## Triage de proporcionalidad

El nivel lo decide la **clase del cambio**, no el juicio del turno. Ante duda, el mayor. Se
declara en el parte antes de explorar.

| Nivel | Clase del cambio | Exploración obligatoria | Costo esperado |
|---|---|---|---|
| **L0** | Cosmético local: typo, string de UI, comentario, formato | lectura del archivo tocado; sin parte — una línea: `L0: <archivo>` | segundos |
| **L1** | Firma, rename, mover código, valor de configuración | llamadores y llamados directos del símbolo (grep del identificador + imports del módulo) | < 1 min |
| **L2** | Comportamiento: lógica nueva, condición modificada, bug fix funcional | L1 + **barrido de familia**: consulta `docs/nexus/familias.yaml`; si no está declarada, barrido por patrón (mismo sufijo/interfaz/campo/convención) y propuesta de familia nueva | minutos |
| **L3** | Contrato: interfaz compartida, formato de datos, escritura a estado compartido, prompt de producción, esquema | L2 + **inventario de subsistema**: enumeración exhaustiva por comando de todos los participantes (escritores, lectores, fuentes) con método de barrido declarado | el que tome |

**Regla de nivel L3 (no opcional):** el scope autoescrito es circular — el ejecutor escribe el
contrato que el hook le hace cumplir. Aceptable en L1/L2 (el valor está en atrapar expansión no
declarada). **En L3 el parte se presenta al architect y se aprueba o se corrige ANTES de
encender el contrato de anclaje.** Sin aprobación no hay edición L3.

Escalamiento: L1 que resulta alterar comportamiento → se re-declara L2 y se completa lo
faltante, con el trayecto en el parte. L2 que descubre contrato compartido → L3. **Nunca se
degrada nivel a mitad de tarea.**

## El parte de exploración

Un archivo por tarea: `.nexus/_parte-<tarea>.yaml` — efímero de tarea (pérdida declarada, como
`_plan-*`): lo que descubre se **deposita** en artefactos versionados antes de cerrar; el parte
en sí no se conserva. L1 usa la versión corta (testimonio + territorio + toco); L2/L3 la completa:

```yaml
parte_exploracion:
  tarea: <una línea>
  nivel: L2                        # con trayecto si hubo re-clasificación: "L1 -> L2 (motivo)"
  testimonio:
    simbolos_nombrados: []
    archivos_nombrados: []
    supuestos_del_pedido: []       # lo que el pedido asume cierto sin evidencia
  territorio:
    - pregunta: "¿quién escribe a X?"
      comando: "<el comando REAL ejecutado>"
      resultado: []                # la salida, no un resumen de memoria
  estudios:                        # solo si la pregunta es de comportamiento
    - pregunta: ""
      comando: ""
      resultado: "[D] ..."
  alcance:
    toco: []
    no_toco_deliberadamente: []    # miembros del territorio fuera, CON razón
    hallazgos_fuera_de_alcance: [] # va a registro (bugs/OQ), no a fix de paso
  divergencias_con_nexus: []       # lo que el territorio contradice de .nexus/
```

No negociables en L2/L3: `no_toco_deliberadamente` (la omisión silenciosa se vuelve decisión
visible) y `divergencias_con_nexus` (alimenta la reconciliación — es cómo el mapa se corrige).

## Frescura del conocimiento — delegada, no duplicada

La propiedad es: **no consultar anatomía vieja con confianza**. El mecanismo YA existe:
`repo_hash_at_update` en los artefactos (B13: valores resueltos, nunca placeholders) + el hook
`nexus_map_sessionstart` que avisa al abrir sesión si el mapa está viejo + sentinel. Si el aviso
dispara, la exploración baja al territorio en vez de confiar en `.nexus/`. No se agrega un
segundo mecanismo de frescura (B10). Regenerar el mapa es tarea aparte, nunca implícita.

## Depósito — la exploración de hoy es la anatomía que se hereda

Todo parte L2/L3 con `divergencias_con_nexus` no vacío, o con territorio que `.nexus/` no
conocía, **deposita antes de cerrar la tarea**: la divergencia va a reconciliación; la familia
propuesta va a `docs/nexus/familias.yaml` (versionado — es conocimiento declarado). Población
**reactiva**: se declara familia cuando un error la revela, nunca por enumeración preventiva.

Formato de familia (definido por el architect, 2026-08-17):

```yaml
familia: <nombre>
invariante: |
  qué debe ser idéntico entre los miembros — y explícitamente qué NO
resolver: "<comando ejecutable que enumera los miembros>"   # nunca lista estática
verificador: "<comando que FALLA si algún miembro diverge del invariante>"
excepciones:
  - miembro: <x>
    justificacion: |
      por escrito, o no es excepción
```

## Métricas — desde la tarea 1, en `docs/nexus/metricas-exploracion.yaml`

Se registran aunque no haya hooks: el gate F-B necesita la tasa de hallazgo de las 5 tareas de
F-A, y sin registro desde el inicio se reconstruye de memoria — justo lo que no se hace.
Sobre 20 tareas L2/L3:

| métrica | lectura |
|---|---|
| tasa de hallazgo (territorio ∖ testimonio) | alta → paga su costo. **Cero → sobre-aplicación: recalibrar triage a la baja**, no celebrarlo |
| capturas del hook post-diff (desde F-B) | cada una es un instancia-no-familia que NO llegó a producción |
| depósitos (familias + divergencias) | cero sostenido con hallazgo alto → descubre pero no acumula: el modo de fallo principal |
| costo por nivel vs columna "esperado" | L2 promediando lo de L3 → triage mal calibrado |
| fugas (instancia-no-familia en producción CON parte) | la métrica de verdad; debe caer contra la línea base |

## Despliegue

- **F-A (tareas 1-5):** por instrucción, **cero hooks nuevos**. Se produce el parte, se registran
  métricas, se ajusta el formato barato.
- **F-B (6+):** gate — territorio no testimoniado en ≥2 de 5. Si pasa, se conecta `alcance.toco`
  → `scope_in` del contrato de **nexus-anclaje**: el enforcement son `scope_guard.py` y
  `track_touched.py`, que YA existen y están cableados — no se escriben hooks nuevos.
- **F-C (tras 20):** recalibración con las métricas. La guía que no se recalibra con sus propios
  números es ritual.

## Límites declarados

- No cura la percepción acotada: cada familia no declarada falla una vez; la garantía es que se
  vuelve estructura, no que no ocurre.
- No aplica a exploración de requisitos (qué quiere el usuario) — eso se pregunta, no se barre.
- El enforcement es tan bueno como la declaración de nivel: una L2 declarada L0 lo esquiva. La
  clase es observable en el diff (¿tocó lógica? → era ≥L2), así que la sub-clasificación se
  detecta ex post y se promueve por la mecánica violación→hook de `hooks/PROMOTION.md`.
- Si el parte se vuelve ritual copiado (partes idénticos, hallazgos cero), la métrica lo delata:
  recalibrar, no insistir.
