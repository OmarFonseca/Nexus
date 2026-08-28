---
id: HUECO-charter-instanciado-1-de-9
tipo: hueco
ambito: framework
titulo: El charter tiene el mecanismo mas completo y se instancia en 1 de 9 proyectos
estado: registrado
clase: ninguna_aplico
skills: [nexus-charter]
familia: mecanismo-completo-sin-adopcion
severidad: media
detectado:
  fecha: "2026-08-27"
  por: matriz_L1_L7
  evidencia: >-
    9 proyectos en registry_of_projects.yaml, 1 con PROYECTO.md (agents-template). El gate que
    lo enforcea, proyecto_gate.py, acumula 1,355 evaluaciones con outcome precondition_absent y
    CERO disparos: evalua en cada Edit/Write y su precondicion —que exista un charter— no se da
    nunca. No esta roto: esta inerte por falta de aquello que vigila.
    El contraste que hace la clase: el plan vivo se usa en 43 de 43 tareas.
verificador: python nexus/tools/progreso.py --contar-charters
verificador_clase: unitario
fallo_registrado:
  fecha: "2026-08-27"
  sha: 0cb42d0
  salida: "charters: 1/9 proyectos (agents-template) · proyecto_gate: 1355 precondition_absent, 0 fired"
precondiciones:
  - {cmd: "python -c \"import yaml;yaml.safe_load(open('nexus/registry_of_projects.yaml',encoding='utf-8'));print('registry parsea')\"", razon: "el conteo de charters se hace sobre el registry; si no parsea no se puede medir, y un rc distinto de 0 no significaria que el hueco existe"}
condicion_activacion:
  forma: evento
  valor: "proyecto_gate/codigo_gate/precondition_absent"
---

## Por que es `ninguna_aplico` y no un defecto de la skill

`nexus-charter` funciona: el unico `PROYECTO.md` que existe esta completo, con P1-P8 y un P7 que
declara fuera de alcance de verdad. `proyecto_gate` tambien funciona: bloquearia si hubiera un
charter sin aprobar. **Ninguna de las dos piezas esta rota — lo que falta es la situacion en la
que aplican.** Esa es exactamente la clase `ninguna_aplico`: existe la skill, existe el gate, y
el trabajo ocurre por otro lado sin que nadie se entere.

El dato que lo vuelve un hueco y no una preferencia: **1,355 evaluaciones con cero disparos**.
Un mecanismo que se evalua mil veces y nunca actua no es enforcement, es costo.

## Cobertura

La iniciativa `puerta-de-entrada`. La decision de diseno que la funda es precisamente esta: el
formato de L1-L7 viaja en el **plan vivo** (43/43 de uso) y no en el charter (1/9), porque el
mecanismo mas completo no sirve si no se instancia.

**NO es la cobertura forzar el charter a los 8 proyectos restantes.** Esta declarado como fuera
de alcance de esa iniciativa: genera rebelion, no adopcion. El charter se reutiliza tal cual
donde ya existe (P1/P2 cubren L1, P7 cubre L2), y lo nuevo se monta donde la gente ya escribe.

Se estampa `cubierto` con la version de `puerta-de-entrada` cuando esa iniciativa cierre, no antes.

## Historial

- **2026-08-27** — detectado por la matriz L1-L7. `registrado` el mismo dia, con su verificador
  ejecutable y su fallo registrado (C5: ambas direcciones probadas al crearlo).
