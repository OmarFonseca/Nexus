# EVAL · Cobertura universal (PLAN_cobertura-universal.md)

Registro de la ejecución. No se corrige nada aquí; cada hallazgo se documenta y se sigue.
Formato de defecto y reglas de veredicto: ver el plan, §5 y §7.

```yaml
version_bajo_prueba:
  framework_commit: 69c7b27
  app_commit: 9a0155c
  core_version: "1.29.0"
  binario_usado: "C:/Proyectos_MOFV/nexus-desktop/src-tauri/target/release/app.exe"
  nota: "no el .msi instalado en Program Files: reinstalar exige elevacion que este entorno no
         tiene (ver plan §3). El binario local ya contiene las correcciones de la sesion previa,
         verificado por bytes crudos (comandos_sin_camino presente)."
sanidad_previa: "check_indice, check_lexico, check-consistency, check_gates, check_routing,
                 test_indice_consulta, bench_indice — los seis en VERDE antes del primer proyecto"
```

## Estado de los proyectos

| # | id | P1 | P2 | P3 | P4 | P5 | P6 | P7 | P8 | Veredicto |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | microdemo | pendiente | | | | | | | | |
| 2 | agentes | pendiente | | | | | | | | |
| 3 | react_rw | pendiente | | | | | | | | |
| 4 | spring_rw | pendiente | | | | | | | | |
| 5 | jaffle | pendiente | | | | | | | | |

## Defectos

(vacío hasta el primer proyecto)
