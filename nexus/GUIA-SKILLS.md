# Guía: construir una skill

Aplica al crear o modificar una skill en `.claude/skills/` (proyecto) o
`~/.claude/skills/` (usuario). No aplica al usarlas.

## Estructura

```
skills/
└── nombre-de-la-skill/          minúsculas, guiones, sin espacios
    ├── SKILL.md                 obligatorio, mayúsculas
    ├── references/              opcional
    ├── scripts/                 opcional
    └── assets/                  opcional
```

Una carpeta sin `SKILL.md` no es una skill. El nombre de la carpeta y el
campo `name` del frontmatter deben coincidir.

## Criterio de ubicación (el que decide todo)

La pregunta no es de qué trata el contenido, sino cómo se carga:

| Se carga | Va en | Ejemplos |
|---|---|---|
| Siempre, completo, al activar la skill | `SKILL.md` | procedimiento, criterios de decisión, cuándo detenerse |
| Bajo demanda, si el trabajo lo pide | `references/` | especificaciones largas, tablas, casos borde, ejemplos extensos |
| Se ejecuta, no se lee | `scripts/` | validadores, generadores, transformaciones |
| Se copia o rellena, no se interpreta | `assets/` | plantillas, boilerplate, esquemas base |

Regla de decisión: si el criterio es determinista y verificable, va en
`scripts/`, no en prosa. Prosa se cumple ~70%; un script, ~100%.
Es el mismo criterio de `hooks/PROMOTION.md`, un nivel más abajo.

## SKILL.md

```markdown
---
name: nombre-de-la-skill
description: Cuándo usar esta skill. Tercera persona, con los términos
  que aparecerían en la petición del usuario.
---

# Nombre

## Cuándo aplica
Condiciones de activación y, explícitamente, cuándo NO aplica.

## Procedimiento
Pasos numerados, cada uno con criterio de verificación.

## Referencias
- `references/<archivo>.md` — qué contiene y cuándo abrirlo.

## Scripts
- `scripts/<archivo>.py` — qué valida, cómo se invoca, qué devuelve.
```

Dos cosas gobiernan la calidad:

**La `description` es lo único que Claude ve antes de activar.** Decide si
la skill se dispara. Escríbela con los términos que el usuario usaría, no
con los que tú usas internamente. Si la skill no se activa cuando debería,
el problema está aquí y no en el cuerpo.

**El cuerpo compite por contexto.** Objetivo: menos de 200 líneas. Si
crece, mueve a `references/` y deja una línea que diga qué contiene y
cuándo abrirlo. Un `SKILL.md` inflado degrada igual que un CLAUDE.md
inflado.

## Procedimiento de construcción

1. Escribe primero la `description` y el "cuándo NO aplica". Si no puedes
   delimitar cuándo no aplica, la skill está mal delimitada.
2. Escribe el procedimiento completo en `SKILL.md`, sin subcarpetas.
3. Recorta: cada bloque que sea consulta ocasional pasa a `references/`;
   cada criterio determinista pasa a `scripts/`.
4. Prueba de activación: enuncia tres peticiones reales del usuario y
   verifica que la skill se dispare. Si no, corrige la `description`.
5. Prueba de ejecución: corre la skill sobre un caso real y verifica que
   el output cumple los criterios del procedimiento.
6. Si tiene scripts, aplica el paso 2 de `hooks/PROMOTION.md`: batería de
   casos, incluidos entrada inválida y artefacto ausente.

## Reglas que aplican

- REGLA: ALCANCE — declara los archivos antes de crear la carpeta.
- REGLA: COMENTARIOS y MENSAJES DE COMMIT — aplican al contenido de
  `scripts/`.
- REGLA: ESPAÑOL NEUTRO — aplica a TODO: cuerpo, `description`,
  comentarios de los scripts, nombres descriptivos. La `description` usa
  los términos con los que el usuario formularía la petición, y esos
  términos van en español como todo lo demás.
- REGISTRO EN ARTEFACTOS DE PROSA (FAMILIA-REGISTRO-RIOPLATENSE) — español
  mexicano neutro, sin voseo ni léxico rioplatense (querés/tenés/decime/  <!-- lexico:mencion -->
  fijate/vos), en TODO artefacto que la skill redacte o genere: system  <!-- lexico:mencion -->
  prompts, plantillas, ejemplos few-shot, mensajes de UI, documentación.
  Un ejemplo few-shot voseante es un DEFECTO, no una variación de estilo:
  los modelos imitan los ejemplos por encima de las instrucciones.
  Verificado por `check_lexico` — ver honestidad de garantía en su docstring.

## Convención local

`skills/<nombre>/hooks/` (ver `nexus-anclaje`) es convención de este
setup, no del framework. El cableado real vive en `settings.json` vía el
instalador. Si empaquetas una skill para terceros, esa parte no viaja.

## Errores frecuentes

- `SKILL.md` en minúsculas o suelto fuera de la carpeta.
- `description` escrita para ti y no para el usuario: la skill nunca
  se activa.
- Especificación completa dentro de `SKILL.md` en vez de `references/`.
- Criterio determinista escrito en prosa pudiendo ser script.
- Skill sin "cuándo NO aplica": se activa donde no debe.
