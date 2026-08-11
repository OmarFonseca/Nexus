# Guía: notebooks (.ipynb)

Doctrina completa de la REGLA: NOTEBOOKS de `~/.claude/CLAUDE.md`. El contrato mínimo vive allá.



## Estado del kernel

El archivo en disco no refleja el estado del kernel. Antes de razonar sobre el
valor de cualquier variable, verifícalo ejecutando, no leyendo la celda que la
define.

Si vas a ejecutar más de tres celdas o el diagnóstico depende del orden,
reinicia el kernel y ejecuta desde arriba. Un notebook cuyo resultado no
sobrevive a "restart & run all" no está terminado, aunque las celdas muestren
output verde.

Al reportar un resultado, declara el estado bajo el que se obtuvo: "tras
restart & run all" o "sobre el kernel de la sesión". Sin esa declaración, el
resultado no cuenta como evidencia para marcar `[x]` en PLAN VIVO.

## Orden de ejecución

Prohibido dejar el notebook en un estado que solo funciona ejecutando celdas
fuera de orden. Si al depurar ejecutas una celda a destiempo, anótalo y
restablece antes de cerrar.

## Edición

- Una celda es la unidad de edición. No refactorices celdas vecinas que ya
  funcionan (aplica REGLA: ALCANCE DE EDICIÓN, sin excepción).
- No agregues celdas de prueba desechables sin marcarlas. Si las agregas, van
  con `# scratch` en la primera línea y se eliminan antes de cerrar la tarea.
- No reordenes celdas para "limpiar". Reordenar cambia semántica.
- No toques outputs a mano.

## Antes de commitear

1. Restart & run all. Si falla, no se commitea.
2. Limpia outputs, salvo que el repo versione outputs a propósito (verifica el
   historial antes de asumirlo).
3. Verifica que no queden celdas `# scratch`.

En el mensaje de commit, describe el cambio semántico, no el diff: "corrige el
filtro de fechas en la celda de carga", no "modifica notebook". El diff JSON no
es legible para un revisor y el mensaje es la única descripción utilizable.

## Cuándo NO usar notebook

Código que se importa desde otro lado, se prueba con pytest o corre en
producción no vive en un notebook. Si al depurar el notebook crece a lógica
reutilizable, extráela a un módulo `.py` y deja en el notebook solo la llamada.
Declara esa extracción como desvío de PLAN VIVO antes de hacerla.
