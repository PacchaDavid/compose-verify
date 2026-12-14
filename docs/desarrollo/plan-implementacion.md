# Plan de implementación

> **Estado:** histórico · **Última revisión:** 2026-12-03
> **Origen:** plan generado por un agente de IA durante la construcción del proyecto
> (`.junie/plans/composeverify-from-spec.md`, no versionado). Se conserva aquí como
> registro de los hitos y de su estado real.

El proyecto se construyó en **9 hitos** a partir de
[`../referencia/especificacion.md`](../referencia/especificacion.md). La columna
*Estado real* refleja lo que hay en el repositorio a 2026-12-03, no lo que el plan
prometía.

| Hito | Alcance | Estado real |
|---|---|---|
| 0 — Spike | Verificar Schemathesis 4.x y Docker Compose v2 con comandos reales | ✅ [`../SPIKE.md`](../SPIKE.md) |
| 1 — Núcleo | Layout `src/`, dominio (`enums`, `models`, `ports`), `verdict.py` puro, 9 pruebas de la tabla de decisión | ✅ |
| 2 — Entradas y configuración | `config.py`, `input_validation.py`, `messages.py`, esqueleto de `cli.py` | ✅ |
| 3 — Despliegue | `infra/compose_cli.py`, `infra/subprocess_utils.py`, `infra/hashing.py`, `deployment.py` con clasificación de fallos | ✅ |
| 4 — Fase básica | `infra/tcp_probe.py`, `basic_checks.py`, parser de `ps --format json` | ✅ |
| 5 — Fase funcional | `functional/schemathesis_adapter.py`, `functional/junit_parser.py`, resolución de URL base, sonda de disponibilidad | ✅ |
| 6 — Orquestador y reportes | `orchestrator.py`, `reporting.py`, códigos de salida, verificación de hashes | ⚠️ parcial: falta `report.schema.json` (RF-12) |
| 7 — Integración completa | 4 fixtures (`ok`, `basic_fail`, `discrepancy`, `bad_openapi`) y pruebas de limpieza | ✅ |
| 8 — Cierre | README, comando `doctor`, CI, validación del DoD | ⚠️ parcial: README y `doctor` existen; **falta el workflow de CI** y las puertas de calidad (`ruff`, `mypy --strict`) no pasan |

## Detalle por hito

### Hito 0 — Spike

Instalar y ejecutar las herramientas externas para resolver todos los marcadores
`(verificar)` de la especificación: nombres reales de los flags, checks y fases
disponibles, semilla, formato del JUnit, y comandos de Docker Compose
(`up --wait`, `ps --format json`, `port`, `down`).

**Resultado:** [`../SPIKE.md`](../SPIKE.md) y [`../DECISIONS.md`](../DECISIONS.md).

### Hito 1 — Núcleo

- `domain/enums.py` con `Verdict`, `ResultStatus`, `CheckType`, `ReportFormat`.
- `domain/models.py` con las dataclasses del dominio.
- `domain/ports.py` con los `Protocol`: `ComposeRunner`, `TcpProbe`, `FunctionalTestEngine`.
- `verdict.py` como función pura con la tabla de 9 filas de decisión.
- Una prueba unitaria por fila de la tabla.

### Hito 2 — Entradas y configuración

- `config.py`: `VerificationConfig`, lectura de `composeverify.toml`, precedencia
  CLI > archivo > defecto, validación de tipos y rangos.
- `input_validation.py`: Compose (YAML, `services`, `docker compose config --quiet`) y
  OpenAPI (parseo, versión 3.0/3.1, `openapi-spec-validator`, al menos una operación).
  Cálculo del SHA-256 de ambas entradas.
- `messages.py`: catálogo de mensajes en español con causa y sugerencia.
- `cli.py`: `argparse` con los flags de la sección 10.1 de la especificación.

### Hito 3 — Despliegue

- `infra/subprocess_utils.py`: subprocesos sin `shell=True`, con timeout y captura de
  `stdout`/`stderr`.
- `infra/compose_cli.py`: `validate_config`, `up`, `ps`, `port`, `down`. Nombre de
  proyecto único `cv-<8 hex>`.
- `deployment.py`: orquesta los comandos, clasifica los fallos de `up` como de entorno
  o de reparación (patrones en `stderr`) y garantiza `down` incluso si `up` falló.

### Hito 4 — Fase básica

- `infra/tcp_probe.py`: sonda TCP con timeout de 3 s.
- `basic_checks.py`: por cada servicio de `ps -a`, `ESTADO_CONTENEDOR`
  (`running` o `exited 0`), `HEALTHCHECK` (`healthy` u omitido) y `PUERTO` (sonda TCP).
- Parser de `ps --format json` que acepta tanto un arreglo JSON como líneas JSON
  individuales.

### Hito 5 — Fase funcional

- `functional/schemathesis_adapter.py`: invocación de Schemathesis como subproceso CLI,
  construcción del comando, timeout, parseo del resultado y resolución de la URL base.
- `functional/junit_parser.py`: parseo del JUnit → `FunctionalTest` con estado, check,
  entrada usada y diferencia observada.
- Sonda de disponibilidad HTTP: `GET <base_url>/` con reintentos hasta
  `readiness_timeout_s`.

### Hito 6 — Orquestador y reportes

- `orchestrator.py`: flujo completo de CU-01, inyección de dependencias por `Protocol`,
  manejo de `KeyboardInterrupt` y de excepciones, limpieza en el `finally`.
- `reporting.py`: reporte de consola, archivo JSON y archivo de texto.
- Códigos de salida: `0` aprobada, `10` rechazada básica, `20` rechazada funcional,
  `30` inconclusa, `2` uso, `130` interrumpido.
- Verificación post-ejecución de los hashes de las entradas (RN-05).

**Pendiente:** el esquema JSON del reporte (`report.schema.json`) y la prueba RF-12 que
lo valide.

### Hito 7 — Integración completa

- Fixture `ok/` → `APROBADA`, código `0`.
- Fixture `basic_fail/` → `RECHAZADA_BASICA`, código `10`.
- Fixture `discrepancy/` → `RECHAZADA_FUNCIONAL` con `discrepancy_detected = true`,
  código `20`; con `--phase basic` → `APROBADA`, código `0`.
- Fixture `bad_openapi/` → `INCONCLUSA`, código `30`, sin crear entorno.
- Pruebas de limpieza: no quedan contenedores, redes ni volúmenes `cv-*`.

### Hito 8 — Cierre

- `README.md` con instalación, uso, códigos de salida y limitaciones.
- Comando `doctor` para comprobar Docker, Docker Compose v2 y Schemathesis en el `PATH`.
- Workflow de CI con `ruff`, `mypy --strict` y `pytest` (unitarias en Linux/macOS/
  Windows, integración con Docker en Linux).
- Validación del DoD global de la especificación.

**Pendiente:** el workflow de CI, el esquema JSON del reporte, y las puertas de calidad
(`ruff` con 55 errores y `mypy --strict` con 29 errores, medido el 2026-12-03).

## Estado del Definition of Done

Según la sección 16 de la especificación. Medición del 2026-12-03:

| Criterio | Estado |
|---|---|
| Requisitos M y S con pruebas automatizadas | ⚠️ RF-12 sin esquema JSON |
| Los 4 fixtures producen el veredicto y código esperados | ✅ cubierto por `tests/integration/` |
| `--phase basic` sobre `discrepancy/` → `APROBADA`; `--phase full` → `RECHAZADA_FUNCIONAL` | ✅ |
| Limpieza total de recursos `cv-*` | ✅ |
| SHA-256 de las entradas intactos | ✅ |
| Ninguna ruta produce `APROBADA` ante error de infraestructura | ✅ (tabla de veredicto) |
| `ruff`, `mypy --strict` y `pytest` en Linux, macOS y Windows | ❌ `ruff` (55 errores) y `mypy --strict` (29 errores) no pasan; las unitarias sí (57). Sin CI multi-plataforma |
| `SPIKE.md` y `DECISIONS.md` completos, sin `(verificar)` pendientes | ✅ |
| `README.md` documenta instalación, uso, códigos de salida y limitación del contrato | ✅ |

## Ver también

- [`arquitectura.md`](arquitectura.md) — estructura final del código.
- [`pruebas.md`](pruebas.md) — qué prueba cubre cada requisito.
