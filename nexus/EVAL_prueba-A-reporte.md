# PRUEBA-A — corregir el conocimiento de adv y re-medir. Reporte

> Corrida del **2026-08-26** sobre `C:/Proyectos_MOFV/asistente-voz` @ `59689ad`.
> Criterios sellados **antes de corregir** en `nexus/EVAL_prueba-A-criterios-sellados.md`,
> commit **`278f981`**. Línea base: `nexus/EVAL_conocimiento-desfasado-reporte.md`.
> Protocolo: `evaluation_protocol.md` L1-L4. `[D]` medido · `[I]` inferido · `[H]` hipótesis.

---

# VEREDICTO: CORRECCIÓN INSUFICIENTE

**C-A1 falla.** Vigencia medida **34%** (piso IC95 **22%**) contra un umbral sellado de **≥80%
con piso por encima de 56%**. No es un fallo por margen: es un factor de dos.

Y el número **bajó** respecto de la línea base: 45% → 34%.

Conforme a la consecuencia comprometida: **no se re-muestrea hasta que salga, no se ajustan
criterios, no se promedia.** Se firma con el número real y se diagnostica por clase.

---

## 1. La tabla, al lado de la línea base

| Clase | Línea base | Ahora | IC95 | |
|---|---|---|---|---|
| **vigente** | 243 (45%) | **181 (34%)** | [120–243] | **baja** |
| **rota** | 146 (27%) | **309 (58%)** | [247–372] | **sube** |
| **nunca fue cierta** | 147 (27%) | **45 (8%)** | [17–74] | **baja mucho** |

### Por artefacto — nunca promediado (L1)

| Artefacto | Citas | Vigente | Rota | Nunca fue cierta |
|---|---|---|---|---|
| `flows.yaml` | 303 | **23%** | **68%** | 9% |
| partes | 185 | 42% | 50% | 8% |
| `registry/` | 29 | 52% | 34% | 14% |
| `familias.yaml` | 19 | **100%** | 0% | 0% |

---

## 2. Los cuatro criterios

| | Criterio | Resultado |
|---|---|---|
| **C-A1** vigencia | ≥80%, piso IC95 >56% | **FALLA** — 34%, piso 22% |
| **C-A2** deriva residual | ≈0 en `flows.yaml`, cada residual explicado | **FALLA** — 68% de `flows.yaml` roto |
| **C-A3** fabricación | cero ambiguas nuevas; las de `flows.yaml` desaparecidas | **PASA** — 147→23 globales, 88→15 en `flows.yaml`, cero introducidas |
| **C-A4** visibilidad | `citas_verificadas_at` visible en la guardia | **PASA** |

**Dos de cuatro.** Y los dos que pasan son los del remedio que sí se aplicó; los dos que fallan
son los del remedio que no.

---

## 3. Por qué falló — el diagnóstico, no la excusa

### La causa principal: se eligió el remedio que no ataca el problema dominante

`[D]` La corrección aplicada fue **de procedencia**: resolver rutas ambiguas a archivo único,
**preservando la línea**. Eso ataca la clase «nunca fue cierta», y **funcionó**: de 27% a 8%,
con `familias.yaml` en 100% vigente.

**Pero el problema dominante era otro.** El auditor independiente lo nombró con precisión:

> *«El patrón dominante es desplazamiento de línea, no borrado: `Pipeline.py` (3623 líneas) y
> `main.py` (1660) concentran casi todas las roturas, con corrimientos de +100 a +800 líneas —
> el símbolo o la condición siguen existiendo, pero el ancla ya no apunta ahí.»*

Una corrección que **preserva la línea** no puede reparar una rotura **de línea**. Por diseño.
La procedencia y la frescura son problemas distintos, y se atacó el que no dominaba.

**Responsabilidad del diseño:** el remedio quirúrgico lo propuse yo, con el argumento de que el
re-extract literal era el pipeline completo. El argumento sobre el costo era correcto y sigue
siéndolo; la conclusión de que la alternativa barata serviría, no. La estimación `[I]` que
escribí en el plan —«si `flows.yaml` quedara sano, la vigencia daría ≈85%»— asumía que
«corregir `flows.yaml`» y «corregir sus citas de procedencia» eran lo mismo. **No lo son**, y
esa confusión está en el origen del fallo.

### El confound que impide atribuir toda la caída a la corrección

**Se cambiaron dos cosas a la vez: el conocimiento y el auditor.** La línea base la audité yo
con el dossier; ésta la auditó un agente independiente que **verificó cada cita por comando** y
aplicó la regla de escepticismo ante coincidencias parciales.

Ese auditor es **más estricto**, y hay evidencia directa: en el caso #33 rechazó una cita cuyo
string aparecía literalmente en la línea citada, porque la afirmación completa —«tiene un
consumidor real»— no se sostenía: el string estaba dentro de un `lines.append()` de un
generador de reportes, no en código que consume el evento. Yo no habría hecho esa distinción.

**Aritmética del confound:** «nunca fue cierta» bajó 102 citas y «rota» subió 163. Si las 102
desambiguadas se hubieran ido todas a «rota», explicarían 102 del aumento; **los ~61 restantes
vienen de citas que yo llamé vigentes y el auditor llama rotas.**

> **No puedo separar los dos efectos con este diseño, y no voy a estimarlos.** El control que
> habría hecho falta —auditar la muestra ORIGINAL con el auditor nuevo— no se corrió. Es un
> defecto de mi diseño de la re-medición, no del resultado.

**Lo que el confound NO explica:** que `flows.yaml` tenga 68% de citas rotas. Ese número es de
un auditor que verificó cada una por comando, y es la medida más confiable que existe hoy sobre
ese artefacto — más que la línea base, no menos.

---

## 4. El hallazgo que vale más que el veredicto

El auditor observó, sin que nadie se lo pidiera, **qué distingue a las citas que sobreviven**:

> *«Las citas que sobreviven son casi siempre las ancladas a una **definición de símbolo**
> (`_RELIABLE_PATTERNS:38`, `_backend_pending:471`, `_disambig_no_match_count:95`) o a un
> **literal distintivo** (`"input_grounding_shadow"`, `"event": "environment_banner"`,
> `limit=10000`); las que se rompen son las ancladas a una **línea interior de una función
> larga**.»*

`[D]` Es consistente con toda la tabla: `familias.yaml` —el artefacto que cita definiciones de
símbolo— dio **100% vigente**; `flows.yaml` —que cita líneas interiores de `Pipeline.py`— dio
23%.

**Esto es una regla de escritura de conocimiento, derivada de datos y no de opinión:**

> **Ancla a símbolos, no a líneas interiores.** Una cita a `def X` o a un literal distintivo
> sobrevive al refactor; una cita a la línea 2183 de una función de 400 líneas muere con el
> primer `insert` que ocurra arriba.

Es más barata y más duradera que cualquier lazo de verificación: **cambia lo que se escribe, no
lo que se vigila.** Y explica por qué el 58% de rotura no es incompetencia de nadie: es la
consecuencia previsible de anclar por número de línea en archivos que crecen.

---

## 5. Qué se hizo, enumerado

| Fase | Acción | Evidencia |
|---|---|---|
| **P0** | campo fijado; los dos colaterales *high* resultaron **no ser precondiciones** | uno **falso** (registry ya anclado al vivo, entrada retirada con causa raíz), otro ya mitigado (`check_citas.py:58`) |
| **P1** | criterios sellados y commiteados antes de corregir | `278f981` |
| **P2** | `check_procedencia_citas.py`, escrito y **NO cableado** | 389 legítimas pasan, **0 falsos positivos**; controles + y − verdes |
| **P3** | corrección quirúrgica de procedencia | **147 ambiguas → 23**; todos los YAML parsean; respaldos `.pre_prueba_A` |
| **P4** | re-medición con universo re-derivado, muestra fresca (4% solapamiento) y **auditor independiente** | 48 citas verificadas por comando |

### El fallo del instrumento que se atrapó antes de escribir

La primera versión del corrector desambiguaba la ruta **y además movía la línea** al primer
sitio de un símbolo tomado del contexto. Con símbolos genéricos (`memory`, `data_json`,
`intent`) proponía citas apuntando a lugares arbitrarios: **202 ediciones, fabricación a
escala**, sobre el conocimiento de otro proyecto.

Se detectó corriéndolo **en seco** y auditando la muestra de propuestas. La regla `R2` (mover
líneas) quedó **desactivada** por lo mismo: colapsaba las citas 285, 320 y 323 a la misma línea
330. **Preferir no tocar antes que tocar mal** — y por eso `C-A3` pasa.

---

## 6. El remedio que faltó, y lo que se propone

**Falta el re-extract**, que es lo único que re-deriva el contenido y por lo tanto lo único que
puede reparar una rotura de línea. Su costo medido sigue en pie: 30 flujos, uno por invocación,
más `nexus-map` como precondición.

`[I]` Pero el hallazgo de §4 cambia el cálculo: re-extraer produciría citas **con la misma
fragilidad** si se siguen anclando líneas interiores. **Re-extraer sin cambiar cómo se ancla es
comprar dos años de vigencia al precio del pipeline completo.**

Propuesta para la entrega siguiente, con plan propio:

1. **Regla de anclaje en el generador** — que `nexus-extract` prefiera `archivo.py:def_simbolo`
   o un literal distintivo sobre `archivo.py:NNN` cuando el sitio esté dentro de una función.
2. **Re-extract después**, no antes: primero el generador, luego regenerar. Al revés se paga
   dos veces.
3. El check de procedencia (P2) ya existe y no está cableado; su gate natural es el mismo
   momento.

---

## 7. Límites de este reporte

- **El confound auditor/corrección**, declarado en §3, es el límite principal. La comparación
  con la línea base **no es limpia** y ninguna conclusión debe apoyarse solo en el delta.
- **Auditor independiente, no ciego del todo:** mismo modelo, mismo framework, y recibió el
  dossier que yo generé. Baja un escalón el límite de la línea base; no lo elimina.
- **Muestra de 48 sobre 536** (~9%): IC95 anchos. La vigencia real está entre 120 y 243 citas.
- **Solo `adv`**, solo citas `file:line`. **La prosa sin anclar —la mayoría del conocimiento—
  sigue sin medirse.**
- `C-A2` se evaluó sobre el remedio aplicado, que no era el que la instrucción suponía. Su
  fallo no dice que el re-extract no funcionaría: dice que **la corrección de procedencia no
  repara frescura**, que era predecible y no se predijo.
