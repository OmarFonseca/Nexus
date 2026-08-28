# Guion para presentar NEXUS al equipo — 10 minutos más preguntas

Página de apoyo: `nexus/docs/nexus-overview.html` (el enlace compartido apunta a la misma).
Repo para la demo en vivo: uno con `.nexus/` completo y conocimiento commiteado (`asistente-voz`
sirve: es el piloto, tiene flows, registry y fichas de bugs). **No correr `/nexus-prepare` en vivo**:
es la corrida cara y no está medida en tiempo.

## Antes de la meet (5 min)

- Abrir Claude Code en el repo de la demo y **dejar que arranque**: el parte de guardia tiene que
  estar en pantalla cuando compartas. Es el primer gancho y no cuesta nada.
- Tener abiertos en pestañas: la página HTML en la sección 04 ("Cómo se ve, de punta a punta"),
  `.nexus/flows.yaml` del repo, y `docs/bugs/` con una ficha.
- Terminal aparte con `python ~/.claude/nexus/tools/skill_metrics.py` ya corrido (tarda ~20 s).

## Los 10 minutos

| min | qué | qué decir en una frase |
|---|---|---|
| 0–2 | **El problema** (HTML §01) | Tres dolores: sin memoria, sin grados, sin caducidad. "El asistente no sabía poco: no había forma de auditar lo que creía saber." |
| 2–3 | **El parte de guardia** (terminal, ya en pantalla) | "Esto lo escribió un script al abrir la sesión, no el modelo. Fichas, huecos, skills sin uso, enforcement: 7.283 evaluaciones, 393 disparos." |
| 3–4 | **`/nexus`** (dashboard) | "Qué sabe del proyecto y cuál es la siguiente acción razonable. Solo lectura." |
| 4–6 | **Conocimiento con evidencia** (`flows.yaml`) | Mostrar una regla con `archivo:línea` y su grado. "Cada afirmación cita. Lo que no cita, lleva [H]. Y cuando ese archivo cambie, sentinel lo baja a obsoleto solo." |
| 6–8 | **La puerta «roto» y el bloqueo** (HTML §04) | Recorrer los pasos 01→04. Si hay tiempo: escribir "esto falla al guardar", ver el contrato, e intentar editar fuera de scope para que el hook deniegue. "Las reglas que importan no dependen de que el modelo se acuerde." |
| 8–9 | **Medido por sí mismo** (HTML §09, el caso rpe) | "Una skill estuvo a un día de retirarse por un método de medición equivocado. Contar comandos escritos subcuenta 16×." |
| 9–10 | **Qué cuesta y cuándo no conviene** (HTML §10) | "2 a 4× tokens. En bugs sin relación con lo modelado empata o pierde. Está en la página porque un framework que exige evidencia no puede esconder la suya." |

Cierre: sección 12 en pantalla. "Requisitos: Claude Code, git, Python 3. Un clon y un script.
Si alguien quiere probar la instalación ahora, lo hacemos en vivo" — y buscar un voluntario:
el smoke test y `check_wiring` tienen que dar VERDE en su máquina, no en la mía.

## Preguntas que van a salir (las respuestas largas están en HTML §11)

- "¿Por qué no un CLAUDE.md?" → no cita, no tiene grado, no caduca.
- "¿Puede romper mi código?" → pipeline de solo lectura; build/correct en working tree; commit tuyo.
- "¿Manda datos afuera?" → nada; telemetría opcional, sin rutas, con check que falla si las hay.
- "¿Sirve con Cursor/Copilot?" → el YAML sí; skills y hooks son de Claude Code [I].
- "¿Y en mi stack?" → FastAPI/Flask/Express; fuera de eso degrada y lo declara. Aporte más valioso.
- "¿Cuánto tarda la primera corrida?" → **no está medido**; decirlo así.

## Lo que NO prometer

- Tiempos de la primera corrida en repos grandes: [H].
- Comportamiento en monorepos: [H], sin medición.
- Uso fuera del piloto: un solo evaluador. Está declarado como el límite principal.
