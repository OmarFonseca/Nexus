# ¿Cuánto del conocimiento declarado sigue siendo cierto? — reporte

> Corrida del **2026-08-26** sobre `adv` = `C:/Proyectos_MOFV/asistente-voz` @ `59689ad`.
> Banco y diseño en `.nexus/_plan-conocimiento-desfasado.md` (cerrado antes de verificar).
> Protocolo: `nexus/evaluation_protocol.md` — F-G0 con **L1** (nunca promediar), **L3**
> (condición ganable) y **L4** (control sin discriminantes ajenos).
> Convención: `[D]` medido · `[I]` inferido · `[H]` hipótesis.

---

## 1. El número

**`[D]` De 536 afirmaciones `file:line` en el conocimiento de `adv`, estimadas por muestra
estratificada de 48 auditadas a mano:**

| Clase | Estimado | % | IC95 aprox. |
|---|---|---|---|
| **vigente** | **243** | 45% | 188 – 298 |
| **rota** (deriva real) | **146** | **27%** | 91 – 201 |
| **nunca fue cierta** (procedencia) | **147** | **27%** | — *(determinista: toda V3)* |

**Menos de la mitad del conocimiento anclado de `adv` sigue siendo cierto.**

### Por artefacto — nunca promediado (L1)

| Artefacto | Citas | Vigente | Rota | Nunca fue cierta |
|---|---|---|---|---|
| **`flows.yaml`** | 303 | **91 (30%)** | **124 (41%)** | 88 (29%) |
| partes de exploración | 185 | **123 (66%)** | 22 (12%) | 40 (22%) |
| `registry/` (vivos) | 29 | 17 (59%) | 0 (0%) | 12 (41%) |
| `familias.yaml` | 19 | 12 (63%) | 0 (0%) | 7 (37%) |

**El promedio habría escondido lo único que importa:** `flows.yaml` tiene **41% de citas rotas**
y los partes **12%**. No es «el conocimiento está desfasado»: es **un artefacto** el que está
desfasado, y se sabe cuál y por qué.

**La causa, medida:** `flows.yaml` ancla en `decd8f0` — **74 commits** detrás de HEAD. Los
partes son de agosto y citan con símbolo exacto. La antigüedad del ancla predice la rotura.

**Salvedad de tamaño:** `registry` y `familias` aportan **3 citas cada uno** a la muestra. Sus
porcentajes son direccionales, no medidas. Se reportan por completitud, no como conclusión.

---

## 2. El hallazgo que reordena el problema: 27% nunca fue cierta

**Una de cada cuatro citas no es falsable, y no lo fue nunca.** Son las **V3 ambiguas**: la ruta
no identifica un archivo. `Agent.py:229` tiene **9 candidatos**; `Pipeline.py:1942` tiene **4**.

Eso **no es deriva** y **ningún mapa vivo lo arregla**. La cita fue escrita sin procedencia
suficiente para ser verificada — teatro de evidencia en el momento de escritura. Su remedio no
es un lazo de verificación continua: es un **gate de procedencia sobre las escrituras de
conocimiento**, que exija ruta resoluble desde la raíz del repo.

Es la clase que el architect exigió agregar a la taxonomía, y sin ella el número diría «54% roto»
mezclando dos problemas con dueños y remedios distintos.

---

## 3. Veredicto de instrumento — gana el script propio

Los tres instrumentos, contra la verdad `[D]` de las 48 auditadas a mano:

| Instrumento | Aciertos | **Falsos-vigentes** | Rotas detectadas | Vigentes confirmadas | Tiempo |
|---|---|---|---|---|---|
| **A — script AST propio** (~80 líneas) | 30 | **0** | **12/12** | 4/22 | **1.6 s** |
| **B — `nexus-sentinel`** (hash) | 36 | **11** | 1/12 | 21/22 | — |
| **C — `codegraph`** | 21 | **0** | 7/12 | 0/22 | 13.7 s |

**Criterio del banco, fijado antes: un solo falso-vigente descalifica.** Declarar sana una cita
rota es el único error que destruye el valor del número.

### B — `nexus-sentinel` cae, y con eso confirma el hueco

**Declara vigentes 11 de las 12 citas rotas.** No es un defecto de sentinel: es su diseño. Marca
`stale` por `content_hash` desde el ancla **del ledger** (`7e26440`), y esas 11 citas viven en
archivos que no cambiaron *en esa ventana* — pero sí después de que `flows.yaml` se escribiera,
74 commits antes.

**Ese es el hueco de P1, probado con el caso discriminante y no con una corrida genérica.**

### C — `codegraph` pierde contra un script de 80 líneas

Cero falsos-vigentes (la restricción de `score` heredada de P0 funcionó: degradó a
*no concluyente* en vez de inventar), pero **detecta 7 de 12 rotas contra 12 de 12 de A**, no
confirma **ninguna** vigente, y tarda **8× más**.

**La razón es estructural, no un defecto:** `codegraph query` busca por nombre y devuelve nodos
rankeados; el AST propio tiene la ubicación **exacta** de cada símbolo. Para «¿dónde está este
símbolo hoy?» la indirección del índice no aporta nada y pierde precisión.

> **La adopción de `codegraph` se sostiene y su alcance se recorta con dato:** no es el
> instrumento para verificar citas. Su rol medido sigue siendo el de F-G1 —llamadores y blast
> radius— más el de verificación cruzada.

### El límite de A, declarado

A **no produce el número por sí solo**. Detecta las 12 rotas (recall 100%) pero marca 30 donde
hay 12: **precisión ~40%**. Sobre las 536 marca **347 sospechas**, más del doble de las ~146
reales estimadas.

**A sirve como cedazo, no como veredicto.** El número de §1 sale de la **muestra auditada a
mano**, no del cedazo. Cualquier uso futuro de A es «esto merece revisión humana», nunca «esto
está roto».

---

## 4. Contra qué se comparó, y por qué el costo no decidió

L3 exige comparar a información equivalente. Acá **el costo no fue el criterio**: A cuesta 1.6 s
y C 13.7 s, ambos despreciables, y ninguno consume tokens de LLM. **La precisión decidió**, y
por eso la comparación se reporta en falsos-vigentes y recall, no en tokens.

Declarar esto importa: en F-G1 el costo casi decide un veredicto con una condición inganable.
Acá se verificó primero que el costo fuera irrelevante antes de ignorarlo.

---

## 5. Consecuencia condicional — aplicada

El plan comprometió tres destinos antes de ver el número (§7). **Se cumplen dos, y no el que se
esperaba.**

### Deriva material: SÍ, pero acotada a un artefacto

**27% rota (146 citas)** no es trivial. Pero **el 85% de esa deriva vive en `flows.yaml`** (124
de 146), cuyo ancla está 74 commits atrás.

**El lazo de verificación continua NO se justifica con este dato**, y esto contradice lo que yo
esperaba encontrar. Razón: la deriva no está distribuida —lo que un lazo periódico atraparía—
sino **concentrada en un artefacto que no se re-extrae desde hace 74 commits**. El remedio
proporcionado es **re-correr `nexus-extract` sobre `flows.yaml`**, no montar vigilancia
permanente sobre 536 citas de las que 185 (los partes) están sanas al 66%.

> Construir el lazo acá sería **apparatus**: costo permanente y ceremonia de vigilancia para un
> problema que un `extract` resuelve de una vez. El plan comprometió firmar eso si aparecía, y
> aparece.

### Procedencia: el destino real, y no estaba en la fila esperada

**147 citas (27%) nunca fueron ciertas.** Ese número **no baja con ningún lazo de frescura**, y
va a seguir creciendo mientras se puedan escribir citas ambiguas.

**Entrega siguiente propuesta (aparte, con su plan): gate de procedencia sobre escrituras de
conocimiento** — que una cita `file:line` no se acepte si su ruta no resuelve a un archivo único
desde la raíz del repo. Es mecánico, barato, y ataca la clase más grande junto con la deriva.

---

## 6. Límites de este reporte

- **Sin juez ciego.** Las 48 las audité yo, y yo elegí la taxonomía. Mitigaciones: muestra
  **estratificada y determinista** (reproducible contra `59689ad`), veredictos escritos **antes**
  de correr instrumento alguno, y **6 de 48 marcadas de confianza media** — declaradas, no
  ocultas. Vale como **coherencia interna, no como eficacia probada**.
- **Muestra de 48 sobre 536** (~9%). Los IC95 son anchos: la rotura real está entre **91 y 201**
  citas. El número es un orden de magnitud confiable, no una cifra exacta.
- **Solo `adv`.** No se midió `~/.claude` ni ningún otro proyecto.
- **Solo citas `file:line`.** Las afirmaciones en prosa sin ancla quedan fuera del universo, y
  son la mayoría del conocimiento. **Esto mide lo anclado, no todo lo declarado.**
