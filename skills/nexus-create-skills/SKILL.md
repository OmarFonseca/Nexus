---
name: nexus-create-skills
description: >
  Deriva del conocimiento NEXUS ya extraído qué skills necesita ESTE proyecto, y construye la
  aprobada. Responde "ya corrí NEXUS acá, ¿qué skills me faltan?". Trigger con
  "/nexus-create-skills", "qué skills necesita este proyecto", "qué skills me faltan acá",
  "crea las skills del proyecto", "derivá las skills desde el inventario", tras correr el
  pipeline NEXUS. Filtra candidatas por repetición observada, procedimiento estable y no
  duplicación de reglas globales; separa lo determinista (scripts/) de lo que requiere juicio
  (SKILL.md). NO aplica sin `.nexus/inventory.yaml`, ni para modificar una skill existente, ni
  para skills del framework NEXUS (esas son canonical, CORE §16.1/§16.2).
---

# nexus-create-skills

## Cuándo aplica

El proyecto tiene `.nexus/` con el inventario corrido y quieres saber qué skills propias
necesita. Las skills derivadas son **del proyecto**: viven en `.claude/skills/` del repo y se
versionan con él. No llevan prefijo `nexus-`.

**Cuándo NO aplica:**
- Sin `.nexus/inventory.yaml` — no hay de dónde derivar. Detente y dilo.
- Modificar una skill que ya existe — eso es edición directa guiada por `GUIA-SKILLS.md`.
- Skills del framework NEXUS — son canonical y se rigen por `CORE §16.1/§16.2` + contrato §7.1.
- Un proyecto sin repetición observable (repo nuevo, menos de ~30 commits): no hay señal, y
  derivar de ahí produce skills inventadas. Dilo en vez de forzarlo.

## Procedimiento

### 0. Precondición — no la juzgues, mídela

```
python scripts/check_precondicion.py <repo>
```
Exit 1 → **detente y reporta qué falta**. Exit 0 con `degradadas` no vacío → continúa, pero
declara qué fase queda debilitada. Nunca supongas el estado de `.nexus/` leyendo el repo a mano.

### 1. Candidatas

```
python scripts/frecuencia.py <repo>
python scripts/cobertura_global.py
```

Una candidata debe cumplir **las tres**:

- **(a) Se repite en este proyecto.** Cita evidencia: verbos de commit recurrentes, targets,
  patrones en `operational_map`/`flows`. No "esto suele ser útil".
- **(b) Tiene procedimiento estable**, no respuesta caso por caso.
- **(c) No está cubierta** por `CLAUDE.md` global ni por una skill global.

(c) es la que más descarta. Las reglas globales no se duplican como skills de proyecto. Si una
regla global necesita datos del repo, eso es un `references/`, no una skill.

Una fila por candidata, **ordenadas por la frecuencia que midió el script**, no por lo
interesante que parezcan:

```
nombre | evidencia de repetición | qué es determinista | qué requiere juicio
```

### 2. Partición, antes de escribir nada

- Determinista y verificable → `scripts/`
- Requiere leer el contexto y decidir → `SKILL.md`
- Consulta ocasional y larga → `references/`

**Regla dura:** si un paso puede escribirse como comando o script, NO va en prosa. Y una
candidata cuyo procedimiento es *enteramente* determinista **no es una skill**: es un script, y
el `SKILL.md` sobra. Descártala como skill y propón el script suelto.

Ejemplos por stack y las tres trampas del corte: `references/particion.md`.

### 3. Descarte — se esperan descartes

Descarta y di por qué:
- Una sola invocación de comando → es un alias.
- Sin "cuándo NO aplica" delimitable → se activaría donde no debe.
- Duplica una regla global o una skill existente.
- Frecuencia observada baja (dos veces en meses no es repetición).

**Una lista donde todo sobrevive significa que el filtro no se aplicó.** Si eso pasa, revisa (c)
otra vez contra la salida de `cobertura_global.py`.

### 4. Gate del architect

Entrega: tabla de aprobadas + tabla de descartadas con motivo. Para cada aprobada, la partición
del paso 2 y un borrador de `description` escrito con los términos que usaría **el architect** al
pedirlo, no los tuyos. En español (REGLA: ESPAÑOL NEUTRO).

**Detente aquí.** No crees carpetas ni archivos. El architect confirma la lista.

### 5. Construcción — UNA sola

Confirmada la lista, construye **la de mayor frecuencia**, completa y probada, antes de pasar a
la siguiente. Se rige por `~/.claude/nexus/GUIA-SKILLS.md` (fuente única, `CORE §16`), con su
estructura y su orden: `description` y "cuándo NO aplica" primero, cuerpo bajo 200 líneas,
prueba de activación y prueba de ejecución.

Los scripts que produzcas llevan batería de casos —válido, inválido y artefacto ausente— según
el paso 2 de `hooks/PROMOTION.md`. No se da por construida una skill cuyos scripts no pasaron su
batería.

## Referencias

- `references/particion.md` — ejemplos determinista/juicio por stack y las trampas del corte.
  Abrir en la FASE 2.
- `~/.claude/nexus/GUIA-SKILLS.md` — cómo se construye una skill. Abrir en la FASE 5.

## Scripts

- `scripts/check_precondicion.py <repo>` — qué artefactos de `.nexus/` existen y qué fase queda
  degradada. Exit 1 si falta el inventario. JSON por stdout.
- `scripts/frecuencia.py <repo> [--commits N]` — verbos de commit recurrentes, targets de
  `Makefile`/`package.json`/`pyproject.toml`, extensiones. Ordena la FASE 1. JSON por stdout.
- `scripts/cobertura_global.py [--claude-dir RUTA]` — reglas de `CLAUDE.md` y skills globales
  instaladas, para la condición (c). JSON por stdout.
