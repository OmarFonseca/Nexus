---
name: nexus-explorar
description: >
  Disciplina de exploración de territorio antes de editar: el testimonio localiza, jamás
  delimita. Úsala al INICIAR cualquier tarea que modifique código en un proyecto con NEXUS —
  declara el nivel de triage (L0-L3) por la clase del cambio, enumera el territorio con
  comandos (no de memoria), y produce el parte de exploración que delimita el diff. Trigger
  con "/nexus-explorar", "explora antes de tocar", "¿quién más escribe esto?", "¿qué familia
  tiene este símbolo?", "delimita el alcance", o al detectar que un cambio toca lógica o un
  contrato compartido. NO aplica a exploración de requisitos (qué quiere el usuario — eso se
  pregunta, no se barre) ni a repos sin NEXUS (ahí es /atlas).
---

# nexus-explorar

Toda la doctrina vive en **`~/.claude/nexus/GUIA-EXPLORACION.md`** — leerla es el paso 0.
Esta skill es la superficie de invocación; no re-enuncia la guía.

## Procedimiento

0. **Verificar el territorio** — ¿existe `.nexus/` acá? Esta disciplina asume conocimiento
   NEXUS (el barrido L2 consulta `docs/nexus/familias.yaml`, las divergencias van a
   reconciliación). **Sin `.nexus/`**: decirlo y ofrecer `/atlas`, que es la skill de repos
   sin NEXUS; si el architect quiere explorar igual, se corre en modo degradado y se declara
   (no hay familias contra qué barrer). Aviso, no bloqueo — sin evidencia de daño no se
   endurece (`hooks/PROMOTION.md`, contador en 0).
1. **Declarar el nivel** (L0-L3) por la clase del cambio, ANTES de explorar. Duda → el mayor.
   L0: una línea y listo. L1+: sigue.
2. **Interrogatorio** — vaciar el testimonio en el parte: símbolos, archivos, supuestos.
3. **Exploración** — enumerar el territorio POR COMANDO (anti-teatro: comando + salida, nunca
   lista plausible). L2: barrido de familia contra `docs/nexus/familias.yaml`. L3: inventario
   de subsistema con método declarado.
4. **Estudios** — si la pregunta es de comportamiento: ejecutar, no leer.
5. **Escribir el parte** en `.nexus/_parte-<tarea>.yaml` (plantilla en `assets/_parte.yaml`).
   **L3: presentarlo al architect y esperar aprobación ANTES de editar** — regla de nivel.
6. **Depositar antes de cerrar**: divergencias → reconciliación; familias nuevas →
   `docs/nexus/familias.yaml`. Registrar la tarea en `docs/nexus/metricas-exploracion.yaml`
   (desde la tarea 1 — el gate F-B se decide con esos números, no de memoria).

## Estado de despliegue

**F-A (en sombra):** corre por instrucción; CERO hooks nuevos. El enforcement futuro (F-B, si
su gate pasa) es conectar `alcance.toco` → `scope_in` del contrato de **nexus-anclaje**, cuyos
hooks (`scope_guard`, `track_touched`) ya existen y están cableados.
