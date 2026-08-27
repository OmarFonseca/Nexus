---
id: BUG-PRECONDICION
estado: cerrado
verificador: python -c "print('NO DEBI EJECUTARME'); raise SystemExit(0)"
verificador_clase: unitario
precondiciones:
  - {cmd: "test -f no_existe_jamas.env", razon: "el repro necesita el entorno cargado"}
---
cuerpo intacto precondicion
