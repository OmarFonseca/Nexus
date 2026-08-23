# Fixture — DEBE hacer TRONAR a check_lexico

Este archivo existe para probar que el check falla cuando debe. Si algun dia
`check_lexico.py` corre sobre este fixture y devuelve VERDE, el check esta roto
y su verde sobre el framework no vale nada.

Tres formas voseantes deliberadas, una de cada tipo:

1. pronombre     : lo decidis vos, no el sistema.
2. presente      : si querés cambiar el umbral, edita el YAML.
3. imperativo    : decime que archivo toco y sigo.

## Control negativo — estas NO deben marcarse

Imperfectos legitimos del espanol neutro que un `grep -E` byte-oriented marcaria
como falso positivo. Si alguna de estas aparece en la salida, el limite de
palabra Unicode se rompio:

  - el check seguía leyendo el archivo crudo
  - ninguna fase lo escribía en disco
  - tenía razón el architect
  - podía haber fallado antes
  - sabía que el hook no estaba cableado
  - la regla se cumplía sin excepción
