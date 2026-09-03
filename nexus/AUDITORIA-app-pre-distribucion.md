# AUDITORÍA — NEXUS Desktop antes de distribuirlo

> Escrita el 2026-09-02, a pedido del architect, antes de dar el instalador a más personas y
> presentar la idea. Cada afirmación de aquí se midió hoy; lo que no se midió lo dice.

---

## 0. Veredicto

> **Actualización, misma tarde.** B1, B2, B3 y B4 quedaron cerrados y verificados; el framework
> se publicó al remoto del equipo en `833f8a4` con el motor, el CI y la skill nueva. Queda B5 (firma). Lo que se agregó después de la auditoría está en la sección 8.

**Veredicto original: no distribuir hoy. Sí distribuir en cuanto se cierren cinco cosas chicas, y a una sola
persona primero.** La app existe, compila, abre y hace lo que dice en esta máquina. Pero tiene
tres defectos de interfaz que en la máquina de otra persona se ven en el primer minuto, el
framework que instala **todavía no está publicado**, y el instalador no está firmado.

Ninguna de las cinco es grande. Todas son visibles para quien la reciba.

---

## 1. Dónde quedó el instalador

| | |
|---|---|
| Archivo | `C:\Proyectos_MOFV\nexus-desktop\src-tauri\target\release\bundle\msi\NEXUS Desktop_0.1.0_x64_en-US.msi` |
| Tamaño | 2.8 MB |
| Hash sha256, primeros 16 | `d8ad83b84160528d` |
| Firma | **NotSigned** |
| En git | **No**, y es correcto: `src-tauri/target/` está ignorado. Los binarios no se versionan |
| Contenido, verificado extrayéndolo | `app.exe` (8.5 MB), `engine/engine.py`, `engine/install.py` y un `.pyc` que sobra |
| Corre desde esa disposición | Sí: se ejecutó desde la carpeta extraída, encontró su motor y mostró datos reales |

El `.pyc` entra porque el empaquetado copia `engine/` completo y Python deja su caché al
correr. Es inofensivo; se evita compilando sin haber ejecutado el motor desde ese directorio, o
con `PYTHONDONTWRITEBYTECODE=1`.

---

## 2. Lo que se verificó hoy, con evidencia

| Verificación | Resultado |
|---|---|
| Banco del motor, 10 casos | 10/10 en Windows |
| Gates del framework (consistencia, manifiesto, léxico, cableado, acoplamiento, guía, firmas) | Todos en verde, y bloquearon tres commits hasta que se cumplieron |
| App desde la carpeta extraída del `.msi` | Abre, encuentra `engine/`, lee la máquina real |
| Puente interfaz-motor en la app empaquetada | `detect` y `verify` responden con datos reales |
| Intérprete que elige la app | Con manifiesto, el del manifiesto; sin él, el primero del PATH |
| Repositorio de la app | 5 commits locales, árbol limpio, **sin remoto** |
| Repositorio del framework | 9 commits locales que el equipo no tiene, árbol limpio |
| `engine.py` en el GitLab del equipo | **Ausente** |

---

## 3. Bloqueantes antes de dárselo a alguien

### B1 · RESUELTO · El framework que la app instala ya está publicado
La app clona `skills-nexus` del GitLab del equipo y copia lo que encuentra. Hoy ese remoto va
nueve commits atrás: sin el motor, sin el guard de framework, sin `nexus-solicitar`, sin los
packs. La app instalaría un NEXUS distinto al que se probó, y el manifiesto lo daría por bueno.
También los envoltorios `install.ps1` e `install.sh` abortan hasta que el clon traiga el motor.

**Cierre:** `git push equipo main` desde `~/.claude`. Lo decides tú.

### B2 · RESUELTO · Sin Python, la app se quedaba "Revisando qué hay en esta máquina…" para siempre
Medido leyendo el flujo: la cáscara devuelve un error legible ("No hay Python en esta
máquina") y la interfaz lo descarta. Una máquina nueva del equipo, sin Python, ve un
indicador que nunca termina. Es el peor primer minuto posible.

**Cierre:** mostrar el error del motor en Bienvenida y decir qué hacer. Diez líneas.

### B3 · RESUELTO · Bienvenida decía "Se instalará" Claude Code y no lo instalaba
No hay ninguna llamada al instalador oficial en el código de la app: la única mención es un
comentario. Quien no tenga Claude Code ve la promesa, pulsa "Preparar esta máquina", y el paso
nunca ocurre.

**Cierre:** dos opciones. Implementar el paso, que es una llamada al script oficial de
Anthropic y un sondeo, como dice la Fase 1 del plan. O decir la verdad en pantalla: "instala
Claude Code con este comando y vuelve". La segunda es honesta y cabe hoy.

### B4 · RESUELTO · Bienvenida mostraba Python como "Listo" aunque no estuviera
El estado está fijo en verde. Es consecuencia de B2 y se cierra con él.

### B5 · El instalador no está firmado
Al abrirlo, Windows muestra "Windows protegió su PC" con el botón de ejecutar escondido tras
"Más información". Es esperado y es la Fase 5 del plan, que necesita un certificado.

**Mitigación para el piloto:** publicar el hash junto al archivo e incluir en las
instrucciones los dos clics para pasar la advertencia. Si TI lo pide, la lista blanca por hash
evita la advertencia sin certificado.

---

## 4. Cómo probarlo, en orden

Cada nivel se cierra antes de pasar al siguiente. La regla de todos: **instalar el `.msi` de
verdad**, no correr `app.exe` desde una carpeta, porque lo que cambia entre ambos es
justamente lo que falla en la máquina de otro.

### Nivel 0 · Tu máquina, hoy
1. Doble clic en el `.msi`. Aparece la advertencia de firma; pasa por "Más información".
2. Pide permisos de administrador: el paquete instala en Archivos de programa.
3. Abre la app desde el menú de inicio. Debe mostrar tu máquina con "Sin manifiesto".
4. Diagnóstico debe listar 18 hooks cableados.
5. Desinstala desde Aplicaciones. Verifica que `~/.claude` quedó intacto: la app no lo toca
   al desinstalarse, y eso hay que verlo una vez.

### Nivel 1 · Una máquina limpia
Una máquina virtual de Windows 10 u 11 sin Python, sin Claude Code, sin NEXUS. Es la máquina
de la persona nueva del equipo.

- **Hoy** el resultado esperado es B2: el indicador que no termina. Sirve para confirmar el
  defecto antes de arreglarlo.
- **Después de B2 y B3**, el resultado esperado es un mensaje claro: instala Python y Claude
  Code, aquí están los comandos, y vuelve.
- Con Python y Claude Code puestos a mano: "Preparar esta máquina" con un rol, cinco pasos en
  verde, reiniciar Claude Code, `/nexus-health` en verde.

### Nivel 2 · Tu compañera
Ya tiene NEXUS instalado por script. Es el caso "adoptar": la app debe reconocerlo, ofrecer
reinstalar desde ella para tener manifiesto, y después de eso mostrar integridad verificable.
Es la primera persona real. Que anote todo lo que la confunda, sin filtrarlo.

### Nivel 3 · Piloto
Tres a cinco personas, dos áreas, dos semanas. Lo que se mide: solicitudes registradas,
derivas detectadas, fallos de instalación, y cuánto tardó cada persona sin ayuda.

**Mac queda fuera del piloto.** No hay `.dmg`, el motor nunca corrió en macOS, y no hay una
Mac disponible para construirlo. Decirlo desde el principio evita que alguien lo espere.

### Lista de cada prueba
Sistema y versión · si tenía Python y cuál · si tenía Claude Code · si tenía NEXUS · rol
elegido · resultado de los cinco pasos · resultado de `/nexus-health` después de reiniciar ·
tiempo total · lo que confundió.

---

## 5. Cómo lo descargan, y qué va a git

**El `.msi` no se sube al repositorio.** Un binario de 3 MB por versión en el historial de git
lo engorda para siempre y no da nada a cambio. Ya está ignorado.

**Va a GitLab Releases.** El repositorio de la app necesita existir en el grupo del equipo,
porque hoy no tiene remoto. Cada versión es un release con etiqueta `v0.1.0`, el `.msi` como
adjunto y su hash sha256 en la descripción. La persona descarga desde ahí, compara el hash si
quiere, e instala. En la Fase 5 el CI construye y sube el adjunto solo; hoy es manual y son
cinco minutos.

**Para el piloto vale una carpeta compartida** con el `.msi`, un `.txt` con el hash y las
instrucciones de dos párrafos. Más rápido que crear el repositorio, y el hash da la misma
garantía de que nadie recibió otro archivo.

**Quien no use la app** sigue teniendo `install.ps1` e `install.sh`, que ahora son
envoltorios del mismo motor. Producen la misma instalación, sin interfaz. Funcionan en cuanto
B1 esté cerrado.

**Actualizaciones.** No hay. Hasta la Fase 2, una versión nueva es descargar otro `.msi`. La
pantalla de Actualizaciones ya lo dice en vez de fingir.

---

## 6. Qué presentar, y qué no prometer

**Mostrar:** la app abierta en tu máquina, las nueve pantallas del Figma, el motor
detectando una alteración y restaurándola en vivo, y el plan por fases. Es material real.

**Decir sin rodeos:** hoy es Windows, sin firma y sin actualización automática. Mac y las
actualizaciones son las siguientes fases, y las fechas dependen de una Mac y de un certificado.

**No prometer:** que se instala sola sin Python, que instala Claude Code, ni que actualiza
sola. Las tres son cosas que el plan contempla y que hoy no están.

---

## 7. Orden recomendado

1. Cerrar B2, B3 y B4 en la app. Una hora.
2. Recompilar y hacer el Nivel 0 en tu máquina, instalando de verdad.
3. `git push` del framework al GitLab del equipo. Cierra B1.
4. Crear el repositorio de la app en el mismo grupo y pushear.
5. Nivel 1 en una máquina virtual limpia.
6. Nivel 2 con tu compañera.
7. Presentar. Después del piloto, no antes.


---

## 8. Lo que se agregó después, y las ocho preguntas

Todo esto se construyó y midió la misma tarde. Banco del motor: 12 de 12.

**1 y 2 · Claude Code.** La app lo detecta; si está, lo omite y va a NEXUS. Si no está, corre
el **instalador oficial de Anthropic** tal cual lo documentan, espera, y vuelve a comprobar.
Después abre el inicio de sesión (`claude auth login`, en el navegador, lo hace la persona) y
sondea `claude auth status`. Se puede continuar sin sesión: NEXUS no la necesita para
instalarse, solo para usarse. Verificado el flujo en código y compilado; **no verificado en una
máquina sin Claude Code**, que es el Nivel 1 del plan de pruebas.

**3 · Desinstalar.** Botón en Ajustes, con confirmación. Quita NEXUS y solo NEXUS: archivos del
manifiesto, cableado y doctrina. No toca Claude Code, el resto del `CLAUDE.md` ni el `.nexus/`
de ningún proyecto. Caso B11 del banco lo comprueba con una regla ajena que debe sobrevivir.

**4 y 5 · Quién lo tiene y quién lo usa.** El motor ya genera el reporte: equipo, usuario,
sistema, versiones, integridad, y **qué skills se usaron en 30 días**, que sale del lector de
uso real que el framework ya tenía. Es **identificado, no anónimo**, y se dice en pantalla. Lo
que falta es **a dónde enviarlo**: la app lo manda por HTTP a la URL que se configure en
Ajustes y, si no hay URL, lo guarda en la máquina. Un receptor mínimo es un endpoint que
acepte un JSON y lo guarde; el colector de telemetría de la fase 3 lo cubre, o un script de
veinte líneas en cualquier servidor interno. Hasta entonces, para el piloto, se les puede pedir
el archivo `nexus/.installed/reporte.json`.

**6 · Actualizaciones automáticas.** El motor consulta un `feed.json`, compara versiones, baja
el paquete del rol, **rechaza cualquiera cuyo sha256 no coincida**, y aplica con respaldo y
rollback. La app lo consulta al abrirse y aplica cuando se pide. El feed puede vivir en el
servidor (GitLab Releases) **o en una carpeta compartida de la red**, con `file://`, que no
necesita servidor ni credenciales y en una red corporativa es un canal legítimo. Lo que falta
es el agente del sistema que consulte cada seis horas con la app cerrada: fase 2, y la pantalla
lo declara.

**7 · ¿Las skills y perfiles nuevos llegan al actualizar?** Sí, por diseño. Una actualización
instala el paquete completo del rol; lo que se agregó al pack, llega. Lo que se retiró queda
señalado como sobrante hasta que se purgue. La condición es que la skill nueva esté en el pack
del rol: una skill que no está en ningún pack no llega a nadie, y hay una fila de acoplamiento
que lo recuerda.

**8 · Qué más medir, y para qué.** Lo que cambia decisiones, no lo que se puede contar:

| Medir | Para decidir |
|---|---|
| Tiempo de instalación por máquina y dónde se traba | Qué paso del asistente simplificar |
| Solicitudes por tipo y por rol | Qué perfil o skill construir primero |
| Derivas detectadas y en qué archivos | Si alguien está parcheando NEXUS a mano y por qué |
| Actualizaciones aplicadas, revertidas y cuánto tardan | Si el canal es confiable antes de automatizarlo |
| Skills instaladas y nunca usadas por rol | Si los packs están bien armados |
| Hooks que nunca disparan en una máquina | Enforcement fantasma en el equipo, no solo aquí |
| Versión de Claude Code y de NEXUS por máquina | Dónde se rompe la compatibilidad |

Lo que **no** se mide, y es decisión: contenido de prompts, código, nombres de proyecto.

**Sobre git.** El framework se publica con `git push equipo main`, en el mismo `main` de
siempre: no hay razón para otra rama. El `.msi` **no** va al repositorio; va a GitLab Releases
como adjunto, o a la carpeta compartida junto al feed. El repositorio de la app todavía no
existe en el GitLab del equipo.


---

## 9. La presentación del 2026-09-03

**La historia en tres frases.** NEXUS es el framework de conocimiento del equipo para Claude
Code. Con dos personas se instalaba por script y funcionaba. Con toda la dirección, en Windows y
Mac, el problema deja de ser instalar y pasa a ser saber qué tiene cada máquina, mantenerlo igual
en todas, y que lo que a NEXUS le falta llegue a quien lo mantiene en vez de arreglarse a mano en
una sola computadora. NEXUS Desktop existe para eso, y para nada más.

**Qué mostrar, en este orden, con la app abierta.**

1. Inicio: qué versión tiene esta máquina, si está íntegra, qué hooks están activos. Es la
   respuesta a "¿qué tengo instalado?", que antes nadie podía dar.
2. Diagnóstico: la bitácora de lo que la app hizo y el cableado hook por hook con su intérprete.
   Y el paquete de soporte: un zip sin prompts ni código.
3. Solicitudes: la regla de producto. NEXUS no se parchea a mano; lo que falta se pide, con el
   contexto ya medido. Mencionar que un hook lo hace cumplir dentro de Claude Code.
4. Actualizaciones: **simular una en vivo** (abajo). Es la parte que convence.
5. Acerca de: qué hace y qué no. Decir en voz alta lo que no hace: no lee prompts, no toca
   código, no cambia nada fuera de su carpeta.

**Cómo simular una actualización en vivo sin tocar tu instalación.** Tu máquina es un clon del
framework y la app se niega a actualizarla; es correcto y conviene decirlo. La demo corre contra
un destino de prueba con el mismo motor. En PowerShell:

```powershell
$SB = "$env:TEMP\demo_nexus"; $V2 = "$env:TEMP\demo_v2"; $FD = "$env:TEMP\demo_feed"
python $HOME\.claude\hooks\install\engine.py install --source $HOME\.claude --role dev-backend --claude-dir $SB
robocopy $HOME\.claude $V2 /E /XD .git .installed __pycache__ .nexus projects plugins solo_temporal /NFL /NDL /NJH /NJS
(Get-Content "$V2\nexus\CORE.md") -replace 'version: 1.29.0','version: 1.29.1' | Set-Content "$V2\nexus\CORE.md" -Encoding utf8
python $HOME\.claude\hooks\install\build_feed.py --source $V2 --out $FD
'{"feed_url":"file:///' + ($FD -replace '\\','/') + '/feed.json"}' | Set-Content "$SB\nexus\.installed\config.json" -Encoding utf8
$env:NEXUS_CLAUDE_DIR = $SB
& "C:\Program Files\NEXUS Desktop\app.exe"
```

En la app: Actualizaciones muestra 1.29.1 disponible, Aplicar la instala con respaldo, e Inicio
pasa a 1.29.1. Medido el 2026-09-02 de punta a punta desde la interfaz, con un archivo sobrante de
la versión anterior señalado en Inicio. Al terminar, cierra la app y quita la variable:
`Remove-Item Env:\NEXUS_CLAUDE_DIR`.

**Qué decir sin rodeos.** Hoy es Windows, sin firma, sin actualización automática en segundo
plano, y sin receptor de reportes. Mac y el agente son las siguientes fases. Lo que sí está
medido: el banco del motor en 13 de 13, y todo lo que la app muestra viene del motor, no de la
interfaz.

**Cómo lo obtienen.** Hoy, el `.msi` con su hash desde la carpeta compartida. Cuando exista el
repositorio de la app en el GitLab, desde Releases.
