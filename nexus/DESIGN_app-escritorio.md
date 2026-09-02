# DESIGN — NEXUS Desktop: plan de construcción de la app de escritorio

> **Documento de diseño y plan de ejecución. NO construido.** Escrito el 2026-09-02 para que
> lo ejecute otro modelo sin acceso a la conversación que lo originó. Todo lo que el ejecutor
> necesita saber está aquí o en los archivos que este documento nombra.
>
> Diseño UX/UI: archivo de Figma **NEXUS Desktop**
> `https://www.figma.com/design/JyYmd7GR7v6uNr7F2uZgAI` (equipo del architect). Los
> identificadores de nodo de cada pantalla están en §6.3.

---

## 0. Cómo usar este documento (léelo completo antes de la primera acción)

**Quién decide.** El architect (Omar Fonseca) aprueba cada fase antes de que empiece la
siguiente. Este documento no autoriza a saltar fases ni a reordenarlas.

**Reglas que gobiernan la ejecución.** Son las del `~/.claude/CLAUDE.md` global y no se
repiten aquí: alcance de edición (listar archivos y esperar confirmación), plan vivo por fase
(`.nexus/_plan-app-<fase>.md`), español neutro sin voseo, comentarios que explican por qué,
commits de una oración sin firma, el código que no se escribe (subir la escalera antes de
escribir), y el workspace temporal (`solo_temporal/`). Al tocar el repo del framework aplica
además `nexus/framework_coupling.md`. Al tocar la app aplica el `CLAUDE.md` de su propio repo,
que se escribe en la fase 1.

**Dos repositorios, dos disciplinas.**

| Repo | Qué contiene | Quién publica |
|---|---|---|
| Framework (`~/.claude`, remoto `equipo` en el GitLab del equipo) | NEXUS: `nexus/`, `skills/`, `hooks/`, instaladores, el motor de instalación | El architect. El ejecutor deja commits locales y **nunca hace push**: el destino de cada push lo decide el architect |
| App (`nexus-desktop`, repo nuevo en el mismo grupo del GitLab) | Cliente Tauri, agente en segundo plano, empaquetado, CI de compilación | Igual: commits locales, push del architect |

**Lo que este plan no decide** (§2.3) se pregunta al architect en el momento en que la fase lo
necesita, no antes. Todo lo demás está decidido y no se vuelve a discutir en la ejecución.

**Prohibido en todo artefacto que se produzca:** guiones largos como puntuación, voseo,
emojis, firmas de IA, y mencionar otros remotos que no sean el del equipo.

---

## 1. Contexto y decisión

### 1.1 Qué es NEXUS y por qué necesita una app

NEXUS es un conjunto de skills, hooks y herramientas que **Claude Code lee y dispara**. No hay
un proceso NEXUS corriendo. Se instala copiando archivos a `~/.claude` y cableando hooks en
`settings.json`; hoy lo hace `install.ps1` / `install.sh` clonando el repo a un directorio
temporal y copiando. Funcionó en la instalación con la primera compañera el 2026-09-01.

Hoy lo usan 2 personas. La decisión del architect es que lo use **toda la dirección**, con
paquetes de skills distintos por rol (front, back, base de datos, datos), en Windows y macOS.
La proyección es más de 100 personas. A esa escala el problema deja de ser "cómo instalo" y
pasa a ser distribución, deriva de versiones, canal de vuelta y control. Eso justifica un
**agente de instalación y actualización por máquina con interfaz**: la app de escritorio.

### 1.2 Lo que la app es y lo que no es

La app es **tres piezas**, y la interfaz es la más visible pero no la más grande:

```
┌──────────────────────────┐    ┌──────────────────────────┐    ┌──────────────────────────┐
│  CLIENTE (Tauri 2)       │    │  MOTOR (Python, stdlib)  │    │  SERVICIO CENTRAL        │
│  interfaz + agente de    │───▶│  detect · install ·      │───▶│  GitLab del equipo:      │
│  segundo plano           │    │  verify · update ·       │    │  feed de versiones (tags │
│  Windows + macOS         │◀───│  restore · request ·     │◀───│  firmados), issues       │
│                          │    │  support-bundle          │    │  (solicitudes), CI       │
│  habla JSON con el motor │    │  el mismo motor que hoy  │    │  Colector OpenTelemetry  │
│  nunca copia archivos    │    │  usa install.ps1/.sh     │    │  (fase 3)                │
└──────────────────────────┘    └──────────────────────────┘    └──────────────────────────┘
```

La app **no**:

- Inicia sesión en Claude Code por la persona. El login es OAuth interactivo por usuario; la
  app lo abre, espera y verifica, pero no lo hace.
- Impide cambios dentro de una sesión de Claude. Eso lo hace un hook (`framework_guard`,
  fase 0): la app no ve las llamadas a herramientas de Claude.
- Vence a un usuario con permisos de administrador en su propia máquina. Con políticas
  administradas desplegadas por TI el control es real; sin TI, es detección y restauración.
- Reemplaza a git como gobierno del framework: rama protegida, `CODEOWNERS` y CI siguen siendo
  la puerta para cambiar NEXUS.

### 1.3 Los seis beneficios que pidió el architect, y dónde vive cada uno

| # | Beneficio | Dónde vive | Fase |
|---|---|---|---|
| 1 | Instalar Claude Code y su PATH | Cliente invoca el instalador oficial por SO | 1 |
| 2 | Instalar NEXUS igual que la instalación manual de hoy | Motor (el mismo `install.py`, en modo silencioso) | 0, 1 |
| 3 | Actualizaciones automáticas | Agente en segundo plano + feed firmado | 2 |
| 4 | Interfaz de solicitudes | Cliente + issues del GitLab | 3 |
| 5 | Errores, mejoras, logs | Eventos del motor + OpenTelemetry de Claude Code | 3 |
| 6 | Que nadie pueda hacer cambios | Manifiesto de hashes + restauración + hook + políticas administradas | 0, 2, 4 |

---

## 2. Decisiones

### 2.1 Decisiones tomadas (no se reabren durante la ejecución)

| ID | Decisión | Motivo |
|---|---|---|
| D1 | **Cliente en Tauri 2** con interfaz en TypeScript + React + Vite | Un solo código para Windows y macOS, binarios pequeños, actualizador propio con verificación de firma (sirve para actualizar la app misma), y soporte de *sidecar* para llevar Python. Rust solo en la cáscara, que Tauri genera |
| D2 | **El motor es Python y es el que ya existe** (`hooks/install/install.py` y los instaladores). La app lo empaqueta y lo invoca; no lo reescribe | Es lo que funcionó el 2026-09-01. Reescribirlo en Rust o TypeScript sería un segundo instalador con sus propios defectos. Las herramientas de NEXUS usan solo la librería estándar: no hay `pip` que resolver |
| D3 | **Python va incluido en la app** (build de `python-build-standalone`, una por SO y arquitectura) | Windows no trae Python; macOS trae solo `python3` y no siempre. Con Python incluido, el motor escribe la ruta absoluta del intérprete en cada hook (ya lo hace `install.py` con `sys.executable`) y el problema de `python` inexistente en macOS desaparece |
| D4 | **El servicio central es el GitLab del equipo** para las fases 1 a 3: tags firmados como feed, issues como bandeja de solicitudes, CI para compilar | Ya existe, ya tiene a las personas, y evita construir un backend antes de tener datos. Un servicio propio se evalúa después de la fase 3 con solicitudes reales |
| D5 | **Contrato entre cliente y motor: línea de comandos con JSON** por stdin/stdout, un subcomando por operación | Permite probar el motor sin la app (CI, VM limpia) y a la app sin el motor (mocks). Ni el cliente ni el agente copian archivos jamás |
| D6 | **La instalación es por usuario**, en `~/.claude` y `~/.local/bin`, sin permisos de administrador | Es el único modo documentado del instalador oficial de Claude Code y es como NEXUS ya funciona. Las políticas administradas (fase 4) son la única pieza que exige administrador y la despliega TI |
| D7 | **Control por capas**: hook en sesión (fase 0) + manifiesto de hashes con restauración (fase 2) + políticas administradas con `allowManagedHooksOnly` (fase 4) | Cada capa cubre un atacante distinto: Claude, la persona sin querer, la persona con intención. Ninguna sola alcanza |
| D8 | **Paquetes por rol** como manifiestos en el repo del framework (`nexus/packs/<rol>.yaml`): núcleo obligatorio + skills y perfiles del rol | Lo que distingue a front de base de datos es qué skills llevan, no qué motor. El feed publica un artefacto por rol |
| D9 | **Zonas de cambio**: núcleo (CORE, contratos, invariantes, hooks) exige aprobación del architect; extensiones (perfiles, skills, packs) exigen CI en verde y un revisor de área | Con 100 personas el cuello de botella es la revisión, no la distribución. Esta separación ya estaba propuesta antes de la app |
| D10 | **La app nunca invita a modificar NEXUS.** Toda carencia lleva a "Crear solicitud" | Es la regla de producto que motivó todo esto. Aparece en Fundamentos del Figma y en el `CLAUDE.md` de la app |
| D11 | **Telemetría sin contenido**: métricas, errores y eventos sí; prompts y código del proyecto no, y fijado por el administrador | Es lo que permite pedir consentimiento una sola vez y sostenerlo con 100 personas |

### 2.2 Alternativas descartadas

- **Plugin de Claude Code como canal de distribución.** Resuelve instalación y actualización
  de skills y hooks, pero no instala Claude Code, no inyecta el bloque de doctrina en el
  `CLAUDE.md` global, no incluye Python y no da interfaz de solicitudes ni de estado. El
  architect lo descartó a favor de la app. Sus piezas nativas que sí se aprovechan:
  políticas administradas (fase 4) y OpenTelemetry (fase 3).
- **Electron.** Válido; se descartó por tamaño de binario y por no traer actualizador con
  firma integrado. Si el equipo mantenedor solo sabe JavaScript, es la alternativa a D1 y la
  única decisión que el architect puede reabrir antes de la fase 1.
- **App en Python (PySide/Flet) empaquetada con PyInstaller.** Un solo lenguaje, pero sin
  actualizador, con problemas de firma en macOS y sin bandeja del sistema madura.

### 2.3 Decisiones pendientes del architect (se preguntan cuando la fase las necesita)

| ID | Pregunta | Fase que la necesita |
|---|---|---|
| P1 | Plan de asientos de Claude Code para 100 personas (Team o Enterprise) y SSO. Sin esto, el paso "Iniciar sesión" de la fase 1 solo funciona con cuentas individuales | 1 |
| P2 | ¿TI desplegará `managed-settings.json` y el `CLAUDE.md` administrado por MDM o directiva de grupo? Si no, la fase 4 se reduce a "detectar y restaurar" | 4 |
| P3 | Quién revisa las extensiones por área (D9). Nombres, no roles | 3 |
| P4 | Quién mantiene la app después de construida y en qué lenguaje se siente cómodo (confirma o reabre D1) | antes de 1 |
| P5 | Firma de código: certificado Authenticode para Windows y cuenta de desarrollador de Apple para notarizar. Sin ellos la app se distribuye con advertencias que TI debe autorizar | 5 |
| P6 | Token de servicio del GitLab para crear issues desde la app (proyecto, alcance mínimo `api` sobre issues, rotación) | 3 |
| P7 | Colector OpenTelemetry: ¿existe uno en la infraestructura de la dirección o se levanta uno? | 3 |

---

## 3. Arquitectura

### 3.1 Componentes y responsabilidades

**Cliente (Tauri 2).** Ventana principal con cinco vistas (§6), asistente de primera
instalación, icono en bandeja del sistema, notificaciones. Solo habla con el motor y con el
servicio central. Guarda su estado en el directorio de datos de la app, nunca en `~/.claude`.

**Agente en segundo plano.** El mismo binario del cliente arrancado con `--agent`: sin
ventana, registrado como tarea programada (Windows) o agente de `launchd` (macOS) en la
fase 2. Cada 6 horas y al iniciar sesión de usuario: verifica integridad, consulta el feed,
aplica según la política, sincroniza estados de solicitudes, envía eventos pendientes.

**Motor (`nexus-engine`).** Python, dentro del repo del framework en `hooks/install/`, con
un punto de entrada único `engine.py` que envuelve lo que ya existe. Subcomandos en §4.1.
Se distribuye dentro de cada release del framework y la app lo ejecuta con el Python incluido.

**Servicio central (GitLab del equipo).**
- Feed: un tag por versión (`v1.30.0`), con un job de CI que genera por cada rol un `.zip`
  y un `feed.json` firmado (§4.2), publicados como *release assets*.
- Solicitudes: issues del proyecto del framework con etiquetas `solicitud`, tipo y rol.
- Compilación de la app: CI del repo de la app con *runners* Windows y macOS (P5).

**Colector OpenTelemetry** (fase 3): recibe lo que Claude Code exporta de forma nativa y
lo que el motor emite. Fuera del alcance de la app más allá de configurarlo.

### 3.2 Qué escribe cada pieza y dónde (frontera de escritura)

| Ruta | Quién escribe | Contenido |
|---|---|---|
| `~/.claude/nexus/`, `~/.claude/skills/nexus-*/`, `~/.claude/hooks/` | Solo el motor | El framework. Nada más lo toca; el hook `framework_guard` lo hace cumplir en sesión |
| `~/.claude/settings.json` | Solo el motor (`install.py`, con respaldo y escritura atómica, como hoy) | Cableado de hooks |
| `~/.claude/CLAUDE.md` | Solo el motor (bloque firmado, como hoy) | Doctrina. En fase 4 puede migrar al `CLAUDE.md` administrado |
| `~/.claude/nexus/.installed/manifest.json` | Solo el motor | Manifiesto de hashes de la instalación vigente (§4.3) |
| `~/.claude/nexus/.installed/cache/<version>/` | Solo el motor | Copia íntegra de la versión aplicada, para restaurar sin red |
| Directorio de datos de la app (`%APPDATA%\nexus-desktop`, `~/Library/Application Support/nexus-desktop`) | Cliente y agente | Estado de la app, cola de solicitudes, eventos pendientes, preferencias |
| Carpeta de políticas administradas del SO | TI (fase 4) | `managed-settings.json`, `CLAUDE.md` administrado |
| `<proyecto>/.nexus/solicitudes/` | El motor, cuando la solicitud nace de un proyecto | Copia versionable de la solicitud (conocimiento del proyecto) |

### 3.3 Flujo de una operación (ejemplo: aplicar una versión)

1. El agente consulta `feed.json`; compara con el manifiesto instalado y la política (canal,
   versión mínima, ventana horaria).
2. Descarga el `.zip` del rol, verifica la firma con la clave pública embebida en la app.
3. Invoca `engine.py update --package <zip> --json`. El motor: respalda la versión vigente en
   `cache/`, copia de forma atómica, recablea hooks, escribe el manifiesto nuevo, corre la
   prueba de humo de hooks.
4. Si la prueba falla, el motor restaura desde `cache/` y devuelve `{"ok": false, "rolled_back": true}`.
5. El agente registra el evento, notifica a la persona y encola el reporte al colector.

---

## 4. Contratos

Los contratos se escriben primero, con su verificador, y las fases construyen contra ellos.

### 4.1 Interfaz del motor (`engine.py`)

Invocación: `<python-incluido> engine.py <subcomando> [opciones] --json`. Entrada opcional
por stdin en JSON. Salida siempre JSON en stdout, con `{"ok": bool, "events": [...], ...}`.
Código de salida 0 si `ok`, 2 si falló la operación, 3 si falló y se restauró.

| Subcomando | Qué hace | Salida principal |
|---|---|---|
| `detect` | Detecta Claude Code (versión, ruta, PATH, sesión iniciada), NEXUS instalado (versión, manifiesto), Git, SO y arquitectura | `{claude_code, nexus, git, os}` |
| `install --package <zip> --role <rol>` | Instalación completa sobre una máquina sin NEXUS. Equivale a lo que hoy hacen `install.ps1`/`install.sh` sin interacción | `{version, files, hooks_wired, smoke}` |
| `verify` | Compara cada archivo del manifiesto con el disco. Verifica cableado de hooks y bloque de doctrina | `{integrity: "ok"|"drift", drift: [{path, expected, actual, mtime}]}` |
| `update --package <zip>` | Aplica una versión con respaldo, prueba de humo y restauración automática | `{from, to, rolled_back}` |
| `restore [--version <v>]` | Restaura la versión vigente (o una del caché) sobre archivos con deriva | `{restored: [...]}` |
| `request --type <t> --title <s> --body <s> [--project <ruta>]` | Arma la solicitud con el contexto medido (§4.4); la escribe en `<proyecto>/.nexus/solicitudes/` si hay proyecto y en la cola de la app | `{request_id_local, payload}` |
| `support-bundle --out <zip>` | Eventos, manifiesto, versiones, `settings.json` con rutas, sin prompts ni código | `{path, size}` |
| `smoke` | La prueba de humo de hooks que ya existe en `install.py`, expuesta | `{hooks: N, passed: N}` |

Regla de implementación: cada subcomando reutiliza funciones de `install.py` y de los
instaladores actuales. Si un subcomando necesita lógica que hoy vive en PowerShell o Bash, se
mueve a Python **una sola vez** y los scripts `.ps1`/`.sh` pasan a llamar al motor. Los tres
caminos (script Windows, script macOS, app) ejecutan el mismo código.

### 4.2 Feed de versiones (`feed.json`)

Publicado como asset del release en GitLab. Firmado con `minisign` (clave privada en CI
como variable protegida; clave pública embebida en la app y en el motor).

```json
{
  "schema": 1,
  "generated_at": "2026-09-10T08:30:00Z",
  "channels": {
    "stable": { "version": "1.30.0", "min_app": "0.3.0" },
    "beta":   { "version": "1.31.0-beta.2", "min_app": "0.3.0" }
  },
  "versions": {
    "1.30.0": {
      "published_at": "2026-09-10T08:30:00Z",
      "notes_url": "https://<gitlab>/.../releases/v1.30.0",
      "notes": ["Perfil de stack ssis", "Tarjeta declara familias sin perfil"],
      "packages": {
        "core":         { "url": "...", "sha256": "...", "size": 1100000 },
        "dev-backend":  { "url": "...", "sha256": "...", "size": 1400000 },
        "dev-frontend": { "url": "...", "sha256": "...", "size": 1300000 },
        "datos":        { "url": "...", "sha256": "...", "size": 1500000 }
      }
    }
  }
}
```

`feed.json.minisig` acompaña al archivo. El motor rechaza cualquier paquete cuyo `sha256`
no coincida y cualquier feed sin firma válida.

### 4.3 Manifiesto instalado (`manifest.json`)

```json
{
  "schema": 1,
  "nexus_version": "1.29.0",
  "role": "dev-backend",
  "channel": "stable",
  "installed_at": "2026-09-02T08:55:10Z",
  "engine_version": "1.29.0",
  "python": "C:/Users/ana/AppData/Local/nexus-desktop/python/python.exe",
  "files": { "nexus/CORE.md": "sha256:...", "skills/nexus-inventory/SKILL.md": "sha256:..." },
  "hooks": [ { "event": "PreToolUse", "script": "hooks/scope_guard.py", "wired": true } ],
  "doctrine_block": { "file": "~/.claude/CLAUDE.md", "id": "doctrina", "version": "1.29.0", "present": true }
}
```

Excluidos del manifiesto y de la restauración: `nexus/registry_of_projects.yaml` (estado de la
persona, se conserva como hoy), `settings.json` (se verifica el cableado, no el hash), y todo
lo que el instalador actual ya conserva.

### 4.4 Solicitud (payload)

```json
{
  "schema": 1,
  "type": "perfil_stack | skill | mejora | error",
  "title": "Paquetes SSIS (.dtsx) sin perfil en data-warehouse",
  "body": "...texto de la persona...",
  "context": {
    "nexus_version": "1.29.0", "role": "dev-backend", "channel": "stable",
    "claude_code": "2.1.258", "app": "0.3.1", "os": "windows 11 x64",
    "project": "data-warehouse",
    "skill": "nexus-inventory",
    "finding": { "kind": "unprofiled_family", "family": "ssis", "matches": 14, "examples": ["etl/cargas.dtsx"] }
  },
  "attachments": ["support-bundle.zip"],
  "created_at": "2026-09-02T09:20:00Z",
  "local_id": "SOL-local-0007"
}
```

Se convierte en un issue con título `[solicitud][perfil_stack] ...`, cuerpo en Markdown con
el contexto como tabla, y etiquetas `solicitud`, `tipo::perfil_stack`, `rol::dev-backend`.
El número del issue vuelve a la app y reemplaza al `local_id`. Los estados del issue se mapean
a la pill de la app: abierto sin etiqueta de estado, Enviada; `estado::revision`, En
revisión; `estado::aceptada`, Aceptada; cerrado con `estado::rechazada`, Rechazada; cerrado
con `publicada::<version>`, Publicada en esa versión.

### 4.5 Eventos

Una línea JSON por evento en el directorio de datos de la app, rotado por tamaño:
`{ts, source, level, code, message, data}`. `source` toma `app`, `agent`, `engine`,
`hook:<nombre>` o `claude-code`. `level` toma `info`, `warn` o `error`. Los hooks de NEXUS ya
escriben en `invocations.log` y en `nexus/telemetria/`; el motor los lee y los normaliza a este
formato: no se instrumenta nada nuevo dentro de los hooks.

### 4.6 Paquetes por rol (`nexus/packs/<rol>.yaml`)

```yaml
rol: dev-backend
etiqueta: Dev backend
nucleo: true            # siempre; el núcleo no es opcional
skills:                 # además de las del núcleo
  - nexus-fix
  - nexus-debug
  - nexus-correct
  - nexus-testing
  - nexus-code-review
  - nexus-bugs
perfiles_stack:
  - python
  - python-fastapi
```

El job de CI arma un `.zip` por pack. El núcleo se define en `nexus/packs/_nucleo.yaml`:
CORE, invariantes, hooks, instaladores, motor, las skills de las capas 1 a 3 y `nexus-anclaje`.
Los packs son **extensión** (D9): un revisor de área puede cambiarlos.

---

## 5. Matriz Windows / macOS

| Frente | Windows | macOS | Quién lo resuelve |
|---|---|---|---|
| Instalador oficial de Claude Code | script de PowerShell oficial (`install.ps1`, acepta versión) | script de shell oficial (`install.sh`, acepta versión) | Cliente, fase 1 |
| Binario y PATH | `%USERPROFILE%\.local\bin\claude.exe`, PATH de usuario | `~/.local/bin/claude`, PATH de usuario | Instalador oficial; el cliente verifica |
| Prerrequisito | Git for Windows (NEXUS lo usa: instalarlo si falta) | Xcode Command Line Tools para `git` | Cliente, fase 1 |
| Python | No viene: **incluido en la app** (D3) | Solo `python3`, no siempre: **incluido en la app** | Motor escribe la ruta absoluta |
| Sesión de Claude Code | Navegador, OAuth | Navegador, OAuth | La persona |
| Agente en segundo plano | Tarea programada del usuario (`schtasks`), al iniciar sesión y cada 6 h | `launchd` agente de usuario (`~/Library/LaunchAgents`) | Cliente, fase 2 |
| Bandeja del sistema | Área de notificación | Barra de menú | Tauri |
| Políticas administradas | Carpeta administrada del sistema o registro `HKLM\SOFTWARE\Policies\ClaudeCode` | `/Library/Application Support/ClaudeCode/` o perfil de configuración | TI, fase 4 |
| Firma | Authenticode o lista blanca de TI | Developer ID + notarización | P5, fase 5 |
| Sistema de archivos | Sin distinción de mayúsculas | Puede distinguirlas: los nombres de archivo del framework se comparan con sensibilidad exacta | Motor, fase 0 |
| Finales de línea | CRLF frecuente | LF | `check-encoding.py` ya lo vigila en el framework; el motor compara hashes sobre bytes normalizados a LF |
| Rutas en `settings.json` | Barras normales, ruta absoluta con unidad | Ruta absoluta POSIX | `install.py` ya lo hace con `as_posix()` |

---

## 6. Diseño UX/UI

### 6.1 Principios (están también en la página Fundamentos del Figma)

1. Un solo botón primario por vista.
2. Los estados se comunican con la pill y su texto, nunca solo con color.
3. Lo que fija el administrador se muestra bloqueado, no se oculta.
4. Ninguna vista invita a modificar NEXUS. Toda carencia lleva a "Crear solicitud".
5. La persona nunca necesita conocer rutas ni comandos para lo cotidiano; están en Ajustes y
   Diagnóstico para quien las busque.
6. Todo lo que la app hace en segundo plano deja rastro visible en Diagnóstico.

### 6.2 Mapa de navegación

```
Primera vez ──▶ 01 Bienvenida ──▶ 02 Instalación ──▶ 03 Inicio
                                                        │
        barra lateral (siempre visible después de instalar):
        ├── Inicio            03 estado íntegro · 04 con deriva detectada
        ├── Actualizaciones   05
        ├── Solicitudes       06 lista ──▶ 07 nueva
        ├── Diagnóstico       08
        └── Ajustes           09
        bandeja del sistema: estado (íntegro / deriva / actualización lista) y accesos
```

### 6.3 Pantallas (Figma, página `02 Pantallas`, ventana 1120×720)

| Pantalla | Nodo | Propósito | Acciones | Estados que debe cubrir la implementación |
|---|---|---|---|---|
| 01 Bienvenida · detección | `5:26` | Mostrar qué hay y qué falta antes de tocar nada. Elegir paquete de rol | Preparar esta máquina (primario) · Solo verificar (fantasma) | Sin red · Claude Code ya instalado · NEXUS ya instalado de forma manual (ofrece adoptar) · rol fijado por administrador |
| 02 Instalación · en curso | `5:73` | Cinco pasos con progreso y registro. El paso 2 espera el login | Abrir el navegador de nuevo · Cancelar | Paso fallido con motivo y reintento · login no completado en 10 min · instalación completada (pasa a 03) |
| 03 Inicio · estado | `4:2` | Versión de NEXUS y Claude Code, integridad, rol, proyectos con `.nexus`, actividad | Ninguna primaria: es lectura | Actualización disponible (aviso discreto) · sin proyectos · verificación en curso |
| 03b Inicio · modo Oscuro | `12:435` | La misma vista con la colección de color en modo Oscuro | | La app sigue el tema del sistema |
| 04 Inicio · deriva | `7:38` | Banner de deriva con la lista de archivos que no coinciden | Restaurar y verificar (primario) · Crear solicitud · Ver diferencia | Restauración en curso · restauración fallida (ofrece paquete de soporte) |
| 05 Actualizaciones | `8:61` | Versión disponible con notas, política del administrador, historial con rollback | Aplicar ahora (primario) · Ver cambios completos · Volver a esta versión · Ver registro | Sin novedades · descarga en curso · verificación fallida con rollback hecho · política sin ventana automática |
| 06 Solicitudes · lista | `8:163` | Solicitudes propias y del equipo con su estado | Nueva solicitud (primario) · filtros | Vacío (texto que explica para qué sirve) · sin red (estados pueden estar desfasados, se indica) |
| 07 Solicitudes · nueva | `9:107` | Formulario de tres campos con el contexto adjunto a la derecha | Enviar solicitud (primario) · Cancelar · quitar datos del contexto | Prellenado desde un hallazgo · sin red (queda en cola) · envío fallido |
| 08 Diagnóstico | `10:119` | Eventos con filtros, telemetría, paquete de soporte | Exportar paquete de soporte (secundario) | Vacío · filtro sin resultados |
| 09 Ajustes | `10:231` | Canal, rol, ruta, telemetría, reparación | Pedir otro rol · Abrir carpeta · Reparar instalación · Reinstalar Claude Code | Cada ajuste puede venir fijado por el administrador |

Componentes (página `01 Componentes`): Botón `2:8` (Primario, Secundario, Fantasma) · Pill de
estado `2:21` (OK, Atención, Error, Neutro) · NavItem `2:28` (Activo, Inactivo). Los iconos de
la barra lateral son marcadores: en la fase 1 se sustituyen por un set con licencia libre
(Lucide) y el mismo tamaño de 14 px.

Flujos (página `03 Flujos`): F1 Primera instalación `12:2` · F2 Actualización `12:49` ·
F3 Solicitud `12:97` · F4 Deriva detectada `12:140`. Son la referencia de comportamiento; la
implementación debe cumplir cada rama, incluidas las de "no".

Fundamentos (página `00 Fundamentos`): `12:182`.

### 6.4 Tokens

Colección de variables `Color` con modos `Claro` y `Oscuro`. Los valores en modo Claro vienen
de la guía HTML del equipo (`nexus/docs/nexus-overview.html`) y se extienden con acento y
estados. La implementación los expone como variables CSS con el mismo nombre.

| Token | Claro | Oscuro | Uso |
|---|---|---|---|
| ground | #F1F3F1 | #081214 | fondo de la ventana |
| surface | #FFFFFF | #0E1E21 | tarjetas, campos |
| nav | #DFE5E1 | #0A181B | barra lateral |
| nav-on | #FFFFFF | #16292D | item activo |
| ink | #0D2B30 | #DDE7E3 | texto principal |
| ink-soft | #3E5A5E | #9FB4B2 | texto secundario |
| ink-faint | #526669 | #869B99 | etiquetas, meta |
| rule | #B3BFB7 | #2A4145 | bordes de controles |
| rule-soft | #CBD5CE | #1C3236 | bordes de tarjetas, divisores |
| accent | #1F6F73 | #5FB8BC | acción primaria, enlaces |
| accent-on | #FFFFFF | #06191B | texto sobre acento |
| accent-wash | #DCEDEE | #12363A | selección suave |
| ok / ok-wash | #2E7D4F / #DDEFE3 | #7CCB9A / #14301F | estado verificado |
| signal / signal-wash | #8A5209 / #F7E9D3 | #F5BC6C / #2A1F0F | atención |
| error / error-wash | #B23A3A / #F6DEDE | #F08A8A / #3A1515 | error, deriva |

Tipografía Inter: 20 Semi Bold título de vista · 22 Semi Bold valor destacado · 15 Medium
subtítulo · 13 Regular cuerpo · 12 Regular secundario · 11 Medium meta y cabeceras de tabla.
Radios: 10 tarjetas, 6 controles, 999 pills. Espaciado en múltiplos de 4. Barra lateral 220 px.
Ventana mínima 960×640; la barra lateral colapsa a iconos por debajo de 1024 de ancho.

### 6.5 Textos (copy)

- Español neutro, segunda persona singular sin voseo. Verbos en imperativo en botones.
- Nunca "error desconocido": todo error nombra qué se intentó y qué hacer ahora.
- Las cifras van con su unidad y su referencia: "309 / 312 verificados", no "309".
- Los mensajes de deriva no culpan: describen el hecho y ofrecen el camino (restaurar,
  solicitar).
- Lo fijado por administrador se etiqueta siempre con la pill neutra "Fijado por el
  administrador".

### 6.6 Accesibilidad

Contraste mínimo 4.5:1 en texto (los tokens lo cumplen en ambos modos; verificar al
implementar con la herramienta de contraste del navegador). Navegación completa por teclado;
foco visible con borde `accent` de 2 px. Las pills llevan texto, no solo color. Tamaño de
fuente mínimo 11 px solo para meta; 12 px para todo lo legible.

### 6.7 Cómo pasar del Figma al código

Con el plugin de Figma disponible en Claude Code, la skill `figma:figma-design-to-code` lee
cada nodo de §6.3 y produce componentes React. Regla: se generan **componentes**, no
pantallas monolíticas; los tokens se leen de las variables de Figma (`get_variable_defs`) y
se vuelcan una sola vez a `src/styles/tokens.css`. Cualquier desviación respecto al Figma se
anota en el PR con el motivo; el Figma es la referencia, no el código.

---

## 7. Fases

Cada fase cierra con su verificación ejecutada y un commit local por unidad de cambio. El
ejecutor no empieza una fase sin la aprobación explícita del architect sobre la anterior.

### Fase 0 · El motor sin humano (repo del framework)

**Objetivo.** Que la instalación de hoy corra sin interacción, verifique lo que instaló y
deje un manifiesto. Que Claude no pueda escribir en el framework desde un proyecto. Sirve
con app y sin app.

| # | Tarea | Archivos | Criterio de aceptación |
|---|---|---|---|
| 0.1 | Crear `hooks/install/engine.py` con los subcomandos `detect`, `verify`, `smoke`, `install`, `update`, `restore` reutilizando `install.py` y la lógica de copia de los instaladores (movida a Python una vez) | `hooks/install/engine.py`, `hooks/install/install.py`, `install.ps1`, `install.sh` | `install.ps1` e `install.sh` quedan como envoltorios de 30 líneas que llaman a `engine.py install`. La instalación manual sigue funcionando igual |
| 0.2 | Manifiesto de hashes (§4.3) escrito en cada `install`/`update` y leído por `verify` | `hooks/install/engine.py` | `verify` devuelve `drift` con la ruta exacta al modificar un byte de una skill |
| 0.3 | Caché de la versión aplicada y `restore` | `hooks/install/engine.py` | Tras modificar 3 archivos, `restore` los devuelve al hash del manifiesto sin red |
| 0.4 | Hook `framework_guard.py`: `PreToolUse` sobre Edit, Write, MultiEdit, NotebookEdit y Bash con escritura detectable; deniega destinos bajo `~/.claude/nexus/`, `~/.claude/skills/nexus-*/`, `~/.claude/hooks/` salvo que el `cwd` esté dentro del repo del framework. Mensaje de denegación: *"Este hueco pertenece al framework. No se corrige aquí: se reporta con su evidencia y se solicita con /nexus-solicitar."* | `hooks/framework_guard.py`, `hooks/install/install.py` (cableado), `nexus/framework_coupling.md` (fila nueva), `skills/nexus-health/SKILL.md` (lo cuenta), `nexus/CORE.md` §3 (una frase: `framework_authority` se hace cumplir por hook) | Desde un proyecto, un `Write` a `~/.claude/nexus/x.md` recibe deny con ese mensaje. Desde `~/.claude`, se permite. El hook sigue la doctrina *todo detector declara el universo que cubre y el que no* en su docstring |
| 0.5 | Intérprete por ruta absoluta en los 5 hooks de `nexus-anclaje` (hoy `python` pelado) | `hooks/install/install.py` (los cablea como a los demás), `skills/nexus-anclaje/SKILL.md` (nota) | `settings.json` no contiene `python "` sin ruta. `check_wiring` lo verifica |
| 0.6 | Skill `nexus-solicitar`: arma el payload §4.4 desde el último hallazgo (`inventory.yaml#unprofiled_families_found`, o texto del usuario), lo escribe en `<proyecto>/.nexus/solicitudes/SOL-local-NNN.yaml` y muestra cómo enviarlo (desde la app, o pegándolo en un issue) | `skills/nexus-solicitar/SKILL.md`, `nexus/skills.yaml`, `nexus/docs/nexus-overview.html` (B43) | Correr `/nexus-solicitar` tras un inventario con familia sin perfil produce el archivo con el contexto completo |
| 0.7 | Packs por rol (§4.6): `_nucleo.yaml`, `dev-backend.yaml`, `dev-frontend.yaml`, `datos.yaml`; `engine.py install --role` respeta el pack | `nexus/packs/*.yaml`, `hooks/install/engine.py` | Instalar con `--role dev-frontend` no copia `nexus-fix` si el pack no lo lista; el núcleo siempre entra |
| 0.8 | CI del framework en GitLab: portar `.github/workflows/consistencia.yml` a `.gitlab-ci.yml`; job `release` en tags `v*` que arma un `.zip` por pack, `feed.json` y su firma `minisign` | `.gitlab-ci.yml`, `hooks/install/build_feed.py` | Un tag de prueba produce los assets. La firma se verifica con la clave pública |
| 0.9 | Banco de máquina limpia: script que, en una VM sin nada, instala con `engine.py` y corre `verify` y `smoke`. Uno por SO | `solo_temporal/` durante el desarrollo; el script final en `hooks/install/bench/` | Verde en Windows 11 y en macOS. Es la evidencia que cierra la fase |

**Sincronizaciones obligatorias** (`framework_coupling.md`): filas nuevas para `engine.py`
con los instaladores, `framework_guard` con `install.py` y `check_wiring`, packs con
`skills.yaml`, `feed.json` con `build_feed.py` y la app. `MEJORAS.md`: fila nueva de frente
para la app, y F2-07 pasa a "en curso". Guía HTML: `nexus-solicitar` y el guard (B43), y
republicar.

### Fase 1 · La app mínima

**Objetivo.** Instalar, verificar y mostrar estado en ambos SO. Sin actualizaciones
automáticas todavía.

| # | Tarea | Criterio de aceptación |
|---|---|---|
| 1.1 | Repo `nexus-desktop`: Tauri 2 + React + TypeScript + Vite. `CLAUDE.md` propio con las reglas de §0 y D10. Estructura: `src/` (interfaz), `src-tauri/` (cáscara), `engine/` (motor vendido por tag del framework), `python/` (build standalone por SO, descargado en CI, no versionado) | `cargo tauri dev` abre la ventana vacía en Windows y macOS |
| 1.2 | Tokens y componentes desde Figma (§6.7): Botón, Pill, NavItem, Card, Campo, Tabla | Cotejo visual contra `01 Componentes`; modo Oscuro sigue al sistema |
| 1.3 | Puente cliente y motor: comando Tauri `engine(subcmd, args)` que devuelve JSON, con el Python incluido y tiempo máximo por operación | `detect` responde en menos de 2 s con la máquina real; un motor que falla devuelve error legible, nunca cuelga la interfaz |
| 1.4 | Pantalla 01 Bienvenida con `detect` real | Muestra los 4 renglones con el estado real de la máquina |
| 1.5 | Pantalla 02 Instalación: instala Claude Code con el instalador oficial si falta, abre el login, espera (sondeo del estado de sesión cada 5 s, tope 10 min), instala NEXUS con `engine.py install --role`, cablea, corre `smoke`, escribe manifiesto | En una VM limpia, de cero a Inicio íntegro sin tocar la terminal, salvo el login en el navegador |
| 1.6 | Pantalla 03 Inicio con `verify` al abrir y cada 15 min mientras la app esté abierta; lista de proyectos desde `nexus/registry_of_projects.yaml` | La pill de integridad cambia a Error al modificar un archivo, sin reiniciar la app |
| 1.7 | Pantalla 04 Deriva: `restore` y "Crear solicitud" (que en esta fase solo prellena y guarda en la cola local) | Restaurar deja `verify` en OK |
| 1.8 | Pantalla 09 Ajustes: solo lectura salvo "Reparar instalación" (= `restore`) y "Abrir carpeta" | |
| 1.9 | Bandeja del sistema con el estado y "Abrir" | |
| 1.10 | Banco de máquina limpia con la app, en ambos SO. Instalación con la primera compañera **desde la app** | Es la evidencia que cierra la fase |

### Fase 2 · Actualizaciones automáticas y agente

| # | Tarea | Criterio de aceptación |
|---|---|---|
| 2.1 | Cliente del feed (§4.2): descarga, verificación de firma y de `sha256`, caché local | Un feed con firma inválida se rechaza con evento Error |
| 2.2 | Pantalla 05 Actualizaciones completa, incluido historial y "Volver a esta versión" (`restore --version`) | Aplicar 1.29.0 a 1.30.0 y volver a 1.29.0 deja `verify` OK en cada paso |
| 2.3 | Agente `--agent`: registro como tarea programada / launchd al terminar la instalación; ciclo de 6 h; respeta ventana horaria y canal de la política | Con la app cerrada, la versión se aplica en la ventana y aparece en el historial al abrir |
| 2.4 | Rollback automático cuando `smoke` falla tras `update` (lo hace el motor); el agente notifica | Simular un hook roto en la versión nueva produce rollback y evento Error |
| 2.5 | Actualización de la app misma con el actualizador de Tauri, feed propio firmado | La app se actualiza sola de 0.3.0 a 0.3.1 |
| 2.6 | Claude Code: la app fija canal `stable` y `minimumVersion` en `settings.json` por medio del motor; no compite con el actualizador nativo | `claude --version` cumple el mínimo tras la instalación |

### Fase 3 · Canal de vuelta: solicitudes y telemetría

| # | Tarea | Criterio de aceptación |
|---|---|---|
| 3.1 | Pantalla 07 Nueva solicitud con contexto real de `engine.py request` | El contexto muestra la familia sin perfil del último inventario cuando existe |
| 3.2 | Envío a issues de GitLab con token de servicio (P6), cola local sin red, reintento | Sin red, la solicitud queda "En cola" y se envía al recuperar red |
| 3.3 | Pantalla 06 Solicitudes con sincronización de estados por etiquetas (§4.4) | Cambiar la etiqueta en GitLab cambia la pill en la app en menos de 6 h (o al abrir) |
| 3.4 | Eventos (§4.5): el motor normaliza `invocations.log` y `nexus/telemetria/`; pantalla 08 Diagnóstico con filtros y paquete de soporte | El `.zip` no contiene prompts ni archivos del proyecto (prueba automática que lo busca) |
| 3.5 | OpenTelemetry de Claude Code: la app escribe en `settings.json` el bloque `env` con `CLAUDE_CODE_ENABLE_TELEMETRY=1` y el endpoint del colector (P7); prompts desactivados | Las métricas llegan al colector con el atributo de rol |
| 3.6 | El hallazgo dentro de Claude: `nexus-solicitar` (fase 0) escribe en `.nexus/solicitudes/`; la app detecta archivos nuevos ahí en los proyectos registrados y ofrece enviarlos | Una solicitud creada desde Claude aparece en la app como "Pendiente de enviar" |

### Fase 4 · Políticas administradas y control fuerte

| # | Tarea | Criterio de aceptación |
|---|---|---|
| 4.1 | Plantillas de `managed-settings.json` por SO con los hooks de NEXUS, `allowManagedHooksOnly: true`, `env` de telemetría, `requiredMinimumVersion` | `claude doctor` muestra la fuente administrada activa |
| 4.2 | `CLAUDE.md` administrado con el bloque de doctrina; el motor deja de escribirlo en el archivo del usuario cuando detecta el administrado | Sin bloque duplicado |
| 4.3 | Guía de despliegue para TI (MDM y directiva de grupo) con las plantillas | TI la ejecuta en una máquina piloto |
| 4.4 | La app muestra "Fijado por el administrador" leyendo las políticas efectivas | |
| 4.5 | Zonas de cambio (D9): `CODEOWNERS`, rama protegida, revisores de área (P3) | Un MR sobre `nexus/CORE.md` exige al architect; uno sobre `nexus/packs/` exige al revisor de área |

### Fase 5 · Empaquetado, firma y distribución

| # | Tarea | Criterio de aceptación |
|---|---|---|
| 5.1 | CI de la app con runners Windows y macOS; artefactos `.msi` y `.dmg` | Cada tag produce ambos |
| 5.2 | Firma Authenticode y notarización de Apple (P5) | Sin advertencia al abrir en una máquina limpia |
| 5.3 | Página interna de descarga (puede ser el release del GitLab) y guía de dos párrafos para la persona | Alguien sin contexto instala en menos de 10 minutos |
| 5.4 | Piloto con 10 personas de dos áreas y dos SO durante dos semanas; medir solicitudes, derivas, fallos de actualización | Informe con los números y decisión sobre un servicio propio (D4) |

---

## 8. Verificación transversal

- **Banco de máquina limpia** (0.9, 1.10): la única evidencia admitida para cerrar las fases
  0 y 1. Una VM por SO, sin Claude Code, sin Python, sin Git.
- **Prueba de contenido del paquete de soporte** (3.4): busca patrones de prompts y rutas de
  proyecto dentro del `.zip` y falla si aparecen.
- **Prueba de firma** (2.1): feed alterado en un byte se rechaza.
- **Prueba de deriva** (0.2, 1.6): modificar, detectar, restaurar, verificar.
- **`check_lexico`, `check-encoding`, `check-consistency`** del framework corren sobre todo
  lo que se escriba en su repo; en el repo de la app, `check_lexico` se copia como
  verificación de textos de interfaz.
- Ninguna fase se cierra con "compila". Se cierra con la corrida que la mide, registrada en
  el plan vivo de la fase.

---

## 9. Riesgos

| Riesgo | Señal | Mitigación |
|---|---|---|
| El motor y los scripts divergen otra vez | Un cambio en `install.ps1` que no está en `engine.py` | 0.1 deja los scripts como envoltorios; `check-consistency` verifica que no crezcan |
| La app se vuelve un segundo framework que mantener | Lógica de instalación en TypeScript o Rust | D5: la app no copia archivos. Revisión de PR con esa pregunta explícita |
| Firma y notarización se atrasan | P5 sin respuesta al inicio de la fase 5 | Fase 5 arranca pidiendo P5 el primer día; mientras, distribución con lista blanca de TI |
| Login de Claude Code bloquea la instalación en máquinas sin cuenta | Personas sin asiento | P1 antes de la fase 1; la app muestra el paso como pendiente y deja lo demás instalado |
| Telemetría percibida como vigilancia | Preguntas del equipo | D11 visible en Ajustes y Diagnóstico; nunca prompts; la pantalla lo dice en texto |
| Deriva en macOS por mayúsculas o CRLF | `verify` reporta drift en archivos no tocados | Hashes sobre bytes normalizados y comparación de nombres exacta (§5) |
| El architect como único revisor | Solicitudes acumuladas en "Enviada" | D9 y P3 antes de la fase 3 |

---

## 10. Sincronizaciones del framework que este plan obliga

Al ejecutar la fase 0 (y solo entonces), además de lo listado en cada tarea:

- `nexus/MEJORAS.md` (B41): fila de frente nuevo "NEXUS Desktop" con enlace a este documento;
  F2-07 pasa a "en curso" con la fase que lo resuelve; T-02 y T-03 referencian el banco de
  máquina limpia.
- `nexus/docs/nexus-overview.html` (B43): sección "Cómo se instala y se mantiene NEXUS"
  con la app, `nexus-solicitar` y el guard; **republicar el artefacto**.
- `nexus/framework_coupling.md`: las filas listadas en la fase 0.
- `nexus/framework_invariants.yaml`: invariante nuevo, *el framework instalado coincide con
  su manifiesto; toda diferencia es deriva y se restaura, no se adopta*.

---

## 11. Glosario

- **Architect**: quien decide sobre NEXUS. Hoy, Omar Fonseca.
- **Motor**: `engine.py` y lo que envuelve. Único escritor del framework en una máquina.
- **Feed**: `feed.json` firmado con las versiones publicadas por canal y rol.
- **Manifiesto**: hashes de la instalación vigente. Base de la integridad.
- **Deriva**: diferencia entre el manifiesto y el disco.
- **Pack**: paquete por rol: núcleo más skills y perfiles del rol.
- **Solicitud**: pedido de perfil, skill, mejora o corrección, con contexto medido, que viaja
  como issue.
- **Políticas administradas**: configuración de Claude Code que el usuario no puede
  sobrescribir, desplegada por TI.
