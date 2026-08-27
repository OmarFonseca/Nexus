---
iniciativa: banco-progreso
objetivo: "Fixture del autotest de progreso.py: un checkpoint por cada estado posible"
inicio: "2026-08-27"
baseline: ninguno
stages:

  - id: S0
    nombre: TodosLosEstados
    peso: 60
    entrada: null
    salida: "Cada estado del calculador tiene un checkpoint que lo produce"
    checkpoints:
      - id: S0.1
        nombre: "PASA — corre, rc 0, con salida"
        peso: 20
        verificador: 'python -c "print(''ok'')"'
      - id: S0.2
        nombre: "FALLA — corre de verdad y devuelve rc != 0 sin señal de entorno"
        peso: 20
        verificador: 'python -c "import sys; print(''el checkpoint no se cumple''); sys.exit(1)"'
      - id: S0.3
        nombre: "NO_VERIFICABLE — el comando no puede ejecutarse"
        peso: 20
        verificador: 'python nexus/tools/NO_EXISTE_JAMAS.py'
      - id: S0.4
        nombre: "NO_VERIFICABLE — rc 0 pero sin ninguna salida"
        peso: 20
        verificador: 'python -c "pass"'
      - id: S0.5
        nombre: "pendiente — el comando no existe todavía"
        peso: 20
        verificador: pendiente

  - id: S1
    nombre: SoloManuales
    peso: 40
    entrada: "S0 al 100%"
    salida: "Un stage cuyo avance es todo manual no puede declararse terminado"
    checkpoints:
      - id: S1.1
        nombre: "manual con evidencia completa"
        peso: 100
        verificador: manual
        evidencia: {fecha: "2026-08-27", quien: architect, artefacto: "fixture del banco"}

scope_changes:
  - id: SC-01
    fecha: "2026-08-27"
    surgio_en: S0
    descripcion: "absorbido con checkpoint declarado — no debe generar aviso"
    destino: "S0.1"
    decision: absorbido:S0
    checkpoint: S0.1
  - id: SC-02
    fecha: "2026-08-27"
    surgio_en: S0
    descripcion: "absorbido sin declarar checkpoint — debe generar aviso"
    destino: "ninguno"
    decision: absorbido:S0

dod:
  - id: D1
    criterio: "un DoD que pasa"
    verificador: 'python -c "print(''ok'')"'
  - id: D2
    criterio: "un DoD que falla"
    verificador: 'python -c "import sys; sys.exit(1)"'
---

## Narrativa

Fixture del `--autotest` de `progreso.py`. No es una iniciativa real: existe para que cada estado
del calculador tenga un caso que lo produzca, incluido **FALLA**, que la prueba (b) sobre el plan
real no llegaba a ejercitar — romper un verificador apuntándolo a un archivo inexistente produce
`NO_VERIFICABLE`, no `FALLA`, porque el mensaje del intérprete cae en las señales de entorno.

Aritmética esperada: S0 = 20 (sólo S0.1 suma) y S1 = 99 (todo su avance es manual, así que topea
en 99 con aviso). Global = 60x0.20 + 40x0.99 = 12 + 39.6 = 51.6 -> 52%.
