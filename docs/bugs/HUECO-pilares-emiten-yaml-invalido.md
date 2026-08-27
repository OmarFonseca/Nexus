---
id: HUECO-pilares-emiten-yaml-invalido
tipo: hueco
ambito: framework
titulo: Los pilares escriben YAML sin validar que parsee, y el artefacto roto no avisa
estado: detectado
clase: skill_aplico_mal
skills: [nexus-inventory, nexus-extract]
familia: pilar-escribe-yaml-sin-validar-el-parse
severidad: alta
detectado:
  fecha: "2026-08-27"
  por: verificacion_manual_durante_commits
  evidencia: >-
    `nexus/registry_of_projects.yaml` no parsea. `yaml.safe_load` da ParserError en la linea 138:
    "expected <block end>, but found '?'". La entrada `orderflow`, escrita por nexus-inventory el
    2026-08-27T06:23:48Z (run prep-20260827T001900), usa formato de MAPA (`orderflow:` como clave)
    mientras las demas entradas de `projects:` son una LISTA (`- project_id: ...`). La skill
    reporto exito y dejo el registro global del framework ilegible para cualquier lector.
verificador: python -c "import yaml,sys; yaml.safe_load(open('nexus/registry_of_projects.yaml',encoding='utf-8')); print('registry_of_projects.yaml parsea')"
verificador_clase: unitario
fallo_registrado:
  fecha: "2026-08-27"
  sha: sin-commitear
  salida: "yaml.parser.ParserError: while parsing a block collection ... expected <block end>, but found '?' in nexus/registry_of_projects.yaml, line 138, column 3"
precondiciones:
  - {cmd: "python -c \"import yaml\"", razon: "el verificador necesita PyYAML para poder parsear"}
condicion_activacion:
  forma: atribucion
  valor: nexus-inventory
---

## Por que es un hueco y no solo un bug

El defecto puntual es de una entrada. El hueco es que **ningun pilar valida el parse de lo que
escribe**, asi que la clase entera puede repetirse en cualquier proyecto sin que nadie se entere
hasta que un lector falla — y los lectores fallan tarde, en otra sesion y por otro motivo.

## Segundo caso de la misma familia

`flows.yaml` malformado por `nexus-extract`: escribia excerpts de codigo sin escapar y dejaba el
archivo no parseable **en todos los proyectos**. Mismo patron exacto: la skill corrio, reporto
exito, y el artefacto quedo ilegible. Dos pilares distintos, dos formas distintas de romper el
YAML, un solo defecto de fondo — nadie relee lo que acaba de escribir.

Que los dos casos sean de pilares distintos es lo que convierte esto en familia: no es un bug de
`nexus-inventory` ni de `nexus-extract`, es la ausencia de una guarda que ninguno de los dos tiene.

## Cobertura propuesta

**Validacion al escribir, en TODO pilar que emita YAML** —inventory, discover, map, extract,
registry— como paso obligatorio posterior a la escritura: releer el archivo, parsearlo, y fallar
ruidoso si no parsea, antes de reportar exito.

**NO es la cobertura arreglar la entrada `orderflow`.** Eso repara el sintoma de hoy y deja la
familia abierta: manana otro pilar la reproduce de otra forma. La entrada la corrige el architect
por separado; este hueco solo se cubre cuando exista la guarda.

## Historial

- **2026-08-27** — detectado durante los commits de la capa de control de skills, al intentar
  leer el registro por otro motivo. Estado: `detectado`. La entrada malformada se deja intacta a
  pedido del architect: es su correccion, y ademas sirve como caso vivo para probar el verificador.
