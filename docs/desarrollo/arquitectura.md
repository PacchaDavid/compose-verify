# Arquitectura

> **Estado:** vigente · **Última revisión:** 2026-12-03

## Idea general

ComposeVerify es una CLI en Python con layout `src/` y arquitectura **Ports & Adapters**
(hexagonal): el dominio y la lógica de decisión no dependen de Docker ni de Schemathesis;
las herramientas externas se alcanzan a través de interfaces (`Protocol`) con
implementaciones intercambiables.

```text
┌───────────────┐   ┌───────────────┐   ┌───────────────┐
│  domain/      │   │  functional/  │   │    infra/     │
│  modelos,     │   │  adaptador    │   │  Docker CLI,  │
│  enums, ports │   │  Schemathesis │   │  TCP, hashing │
└───────┬───────┘   └───────┬───────┘   └───────┬───────┘
        │                   │                   │
        └─────────┬─────────┴───────────────────┘
                  ▼
      cli.py → config.py → input_validation.py
                        → orchestrator.py
                        → deployment.py / basic_checks.py
                        → verdict.py → reporting.py
```

## Capas y responsabilidad

| Módulo | Responsabilidad |
|---|---|
| `domain/enums.py` | `Verdict`, `ResultStatus`, `CheckType`, `ReportFormat` |
| `domain/models.py` | Dataclasses del dominio (`Verification`, `VerificationConfig`, `BasicCheck`, `FunctionalTest`, …) |
| `domain/ports.py` | Interfaces (`Protocol`): `ComposeRunner`, `TcpProbe`, `FunctionalTestEngine` y sus dataclasses |
| `config.py` | Lectura de `composeverify.toml`, precedencia CLI > archivo > defecto, validación de rangos |
| `input_validation.py` | Validación de Compose (YAML, `services`, `docker compose config`) y OpenAPI (versión, operaciones, `openapi-spec-validator`), SHA-256 de las entradas |
| `messages.py` | Catálogo de mensajes al usuario en español, con causa y sugerencia |
| `cli.py` | `argparse`: subcomandos `verify` y `doctor`, códigos de salida |
| `orchestrator.py` | Flujo completo de la verificación y limpieza garantizada |
| `deployment.py` | `up`/`down`/`ps`, clasificación de fallos de entorno vs. reparación |
| `basic_checks.py` | Comprobaciones `ESTADO_CONTENEDOR`, `HEALTHCHECK`, `PUERTO` |
| `functional/schemathesis_adapter.py` | Invocación de Schemathesis como subproceso, resolución de URL base, espera de disponibilidad HTTP |
| `functional/junit_parser.py` | Lectura del JUnit de Schemathesis → `FunctionalTest` |
| `infra/compose_cli.py` | Implementación de `ComposeRunner` sobre `docker compose` |
| `infra/subprocess_utils.py` | Ejecución de subprocesos sin `shell=True`, con timeout |
| `infra/tcp_probe.py` | Implementación de `TcpProbe` (conectividad TCP con timeout de 3 s) |
| `infra/hashing.py` | SHA-256 de archivos |
| `verdict.py` | Función pura que traduce estados a veredicto y código de salida |
| `reporting.py` | Reporte de consola, JSON y texto |

## Interfaces (Ports)

Las tres interfaces externas están definidas en `domain/ports.py`:

- **`ComposeRunner`** — `validate_config`, `up`, `ps`, `port`, `down`.
- **`TcpProbe`** — `can_connect(host, port, timeout_s)`.
- **`FunctionalTestEngine`** — `name`, `version()`, `run(request)`.

Las pruebas unitarias sustituyen estas interfaces por dobles (`FakeComposeRunner`,
`FakeTcpProbe`, motor falso), de modo que **ninguna prueba unitaria necesita Docker ni
Schemathesis**.

## Flujo del orquestador (CU-01)

```text
1. Validación de entradas
   ├─ Compose: existe, YAML válido, tiene services, docker compose config --quiet
   ├─ OpenAPI: existe, 3.0.x/3.1.x, ≥1 operación, openapi-spec-validator
   └─ SHA-256 de ambos archivos
        └─ inválido → INCONCLUSA (30), sin desplegar nada

2. Despliegue
   ├─ docker compose -p cv-<id> up -d --wait --wait-timeout <t>
   ├─ fallo con patrón de entorno o timeout → INCONCLUSA (30) + down
   └─ otro fallo → RECHAZADA_BASICA (10) + down

3. Comprobaciones básicas
   ├─ docker compose ps -a --format json
   ├─ por servicio: ESTADO_CONTENEDOR, HEALTHCHECK, PUERTO (sonda TCP)
   └─ global: APROBADO | FALLIDO | ERROR_INFRAESTRUCTURA

4. Fase funcional (solo si las básicas pasaron y phase = "full")
   ├─ resolver URL base: --base-url > --service/--service-port > puerto único
   ├─ esperar respuesta HTTP (readiness_timeout_s)
   ├─ schemathesis run <openapi> --url ... --seed ... --checks ... --phases ...
   │      --report junit --report-dir <workdir> --report-junit-path <workdir>/…xml
   └─ parsear JUnit → estado APROBADO | FALLIDO | ERROR_INFRAESTRUCTURA

5. Veredicto (verdict.evaluate) y reporte
   └─ finally: down garantizado + verificación de hashes
```

## Tabla de decisión del veredicto

La función `verdict.evaluate` es pura: recibe los estados y devuelve veredicto, mensaje
y código de salida. **La primera fila que aplica decide**.

| # | Entradas | Despliegue | Básicas | Funcionales | Fase | Veredicto | Código |
|---|---|---|---|---|---|---|---|
| 1 | inválidas | — | — | — | — | `INCONCLUSA` | 30 |
| 2 | válidas | error de entorno | — | — | — | `INCONCLUSA` | 30 |
| 3 | válidas | fallo de reparación | — | — | — | `RECHAZADA_BASICA` | 10 |
| 4 | válidas | ok | error de infraestructura | — | — | `INCONCLUSA` | 30 |
| 5 | válidas | ok | fallidas | — | — | `RECHAZADA_BASICA` | 10 |
| 6 | válidas | ok | aprobadas | omitidas | `basic` | `APROBADA` | 0 |
| 7 | válidas | ok | aprobadas | error de infraestructura | `full` | `INCONCLUSA` | 30 |
| 8 | válidas | ok | aprobadas | fallidas | `full` | `RECHAZADA_FUNCIONAL` | 20 |
| 9 | válidas | ok | aprobadas | aprobadas | `full` | `APROBADA` | 0 |

La fila 8 es el caso **crítico** de la tesis: el despliegue pasa las comprobaciones
básicas pero incumple el contrato OpenAPI. Es la única que activa
`discrepancy_detected = true`.

## Invariantes

- **Ningún error de entorno produce `APROBADA`.** Los fallos de infraestructura se
  clasifican como `INCONCLUSA` antes de evaluar el resto.
- **Los archivos de entrada no se modifican.** Se comprueba su SHA-256 al terminar
  (RN-05) y el resultado se registra como `inputs_unmodified`.
- **La limpieza es garantizada.** `docker compose down -v --remove-orphans` se ejecuta
  en el `finally`, incluso si `up` falló o el usuario interrumpió con `Ctrl+C`.
- **El despliegue es aislado.** Cada ejecución usa un nombre de proyecto único
  `cv-<8 hex>`; los puertos fijos del Compose no se pueden aislar (decisión D-06).
- **El motor funcional no se invoca si las comprobaciones básicas fallan** (RF-06).

## Dependencias externas

| Herramienta | Versión verificada | Invocación |
|---|---|---|
| Docker Compose | 5.7.1 (compatible con v2) | `docker compose -p <proj> -f <compose> …` |
| Schemathesis | 4.33.4 | `schemathesis run <openapi> …` como subproceso |

Los comandos exactos, flags y formatos de salida están verificados en
[`../SPIKE.md`](../SPIKE.md).

## Ver también

- [`pruebas.md`](pruebas.md) — cómo se verifica cada capa.
- [`plan-implementacion.md`](plan-implementacion.md) — historial de hitos.
- [`../referencia/especificacion.md`](../referencia/especificacion.md) — requisitos y
  trazabilidad.
