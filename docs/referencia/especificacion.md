# ComposeVerify — Especificación para desarrollo

> **Versión del documento:** 1.0 (borrador de trabajo) · **Fecha:** 14 de noviembre de 2026
> **Destinatario:** agente de IA de programación (y la persona que lo supervisa)
> **Origen:** modelos de la Evaluación Sumativa 1 (requisitos, casos de uso, dominio, arquitectura, BPMN) y la propuesta de tesis.

> **Estado:** congelado · **Última revisión:** 2026-12-03
> Documento fuente de los requisitos. **No se edita para documentar el comportamiento actual**: cualquier cambio de requisitos, interpretación o supuesto se registra en [`../DECISIONS.md`](../DECISIONS.md) y, si aplica, en la especificación principal del proyecto. La documentación de uso vive en [`../guia/`](../guia/).

## Índice

| Sección | Contenido |
|---|---|
| [0](#0-cómo-usar-este-documento) | Cómo usar este documento (instrucciones al agente, convenciones) |
| [1](#1-contexto-y-objetivo) | Contexto, problema, solución y propósito de investigación |
| [2](#2-alcance) | Dentro y fuera del alcance |
| [3](#3-modelo-de-dominio-y-mapeo-a-código) | Modelo de dominio y mapeo a código |
| [4](#4-reglas-de-negocio) | Reglas de negocio (`RN-xx`) |
| [5](#5-requisitos-funcionales-con-criterios-de-aceptación) | Requisitos funcionales (`RF-xx`) y no funcionales (`RNF-xx`) |
| [6](#6-requisitos-no-funcionales-con-criterios-medibles) | Requisitos no funcionales con criterios medibles |
| [7](#7-casos-de-uso-y-flujo-principal) | Casos de uso (`CU-xx`) y algoritmo del orquestador |
| [8](#8-arquitectura) | Arquitectura: componentes, interfaces, estructura del repo, dependencias |
| [9](#9-especificación-por-componente) | Especificación por componente (config, validación, despliegue, checks, motor, veredicto, reportes) |
| [10](#10-interfaz-de-línea-de-comandos) | Interfaz de línea de comandos, `composeverify.toml` y códigos de salida |
| [11](#11-formatos-de-reporte) | Formatos de reporte (JSON y consola) |
| [12](#12-tabla-de-decisión-del-veredicto) | Tabla de decisión del veredicto |
| [13](#13-estrategia-de-pruebas) | Estrategia de pruebas, fixtures y pruebas de limpieza |
| [14](#14-plan-de-implementación-por-hitos) | Plan de implementación por hitos |
| [15](#15-decisiones-abiertas-y-supuestos) | Decisiones abiertas y supuestos (`D-01`..`D-09`) |
| [16](#16-definición-de-terminado-dod-global) | Definición de terminado (DoD) global |
| [Apéndice A](#apéndice-a--trazabilidad-rf--componente--prueba) | Trazabilidad `RF` → componente → prueba |
| [Apéndice B](#apéndice-b--referencias-externas-a-verificar-durante-el-hito-0) | Referencias externas a verificar en el Hito 0 |

---

## 0. Cómo usar este documento

### 0.1 Instrucciones para el agente

1. Lee el documento completo antes de escribir código. El orden de implementación está en la **sección 14**.
2. Implementa **solo** lo que esta especificación pide. Lo que está en la sección 2.2 (fuera de alcance) no se implementa, aunque parezca fácil.
3. Si algo es ambiguo o contradictorio, **no lo resuelvas en silencio**: aplica la opción por defecto indicada, regístrala en `docs/DECISIONS.md` (qué decidiste y por qué) y continúa. Las decisiones ya identificadas están en la **sección 15**.
4. Todo lo marcado **(verificar)** es un dato externo (flags de CLI, formato de salida de una herramienta, versión) que debes comprobar ejecutando la herramienta real antes de depender de él. Registra el resultado en `docs/SPIKE.md`.
5. Cada requisito tiene criterios de aceptación verificables (sección 5). Un requisito no está terminado hasta que exista una prueba automatizada que lo demuestre.
6. No inventes funciones, flags ni formatos que no estén aquí. Si crees que falta algo, anótalo en `docs/DECISIONS.md` como propuesta.

### 0.2 Convenciones

- Prioridad MoSCoW: **M** (debe), **S** (debería), **C** (podría).
- IDs de trazabilidad: `RF-xx`, `RNF-xx`, `RN-xx` (reglas de negocio), `CU-xx` (casos de uso), `D-xx` (decisiones abiertas).
- **Idioma:** identificadores de código, nombres de módulos y comentarios en **inglés**; mensajes al usuario, reportes y documentación en **español**. Los valores de veredicto se mantienen en español (`APROBADA`, etc.) porque aparecen en reportes y códigos de salida.

---

## 1. Contexto y objetivo

### 1.1 Problema

Cuando un despliegue Docker Compose falla, es común pedir a un agente de programación basado en IA que lo repare. Esa reparación suele validarse solo con comprobaciones básicas: los contenedores arrancan, los healthchecks responden y los puertos están abiertos. Una configuración puede superar todo eso y aun así romper el comportamiento de la aplicación (variable de entorno mal corregida, servicio apuntando a otro equivocado, base de datos sin inicializar).

### 1.2 Solución

**ComposeVerify** es una herramienta de línea de comandos (CLI) en Python que:

1. recibe un archivo Compose ya reparado y la especificación OpenAPI de la aplicación;
2. valida ambos archivos;
3. levanta el despliegue en un entorno aislado;
4. ejecuta **comprobaciones básicas** (estado, healthchecks, puertos);
5. si pasan, ejecuta **pruebas funcionales derivadas de OpenAPI** contra la aplicación;
6. emite un **veredicto** que distingue el caso crítico *pasa lo básico pero falla lo funcional*;
7. genera un reporte (texto y JSON) y destruye el entorno.

### 1.3 Propósito de investigación (contexto, no requisito)

La herramienta es el artefacto de una tesis que compara dos mecanismos sobre los mismos casos de reparación: **A** (solo comprobaciones básicas) y **B** (ComposeVerify completo). La variable principal es la *tasa de detección de reparaciones incorrectas*. Por eso la herramienta debe:

- poder ejecutar **solo la fase básica** (modo A) y **ambas fases** (modo B) con el mismo código;
- ser **reproducible** (misma entrada + misma semilla → resultados equivalentes);
- registrar en el reporte todo lo necesario para auditar cada veredicto.

---

## 2. Alcance

### 2.1 Dentro del alcance

| Área | Detalle |
|---|---|
| Orquestador | Docker Compose **v2** (`docker compose`), un archivo Compose por verificación |
| Aplicaciones | Exponen una API **HTTP** descrita en **OpenAPI 3.0.x o 3.1.x** |
| Fase básica | Estado de contenedores, healthchecks, puertos publicados |
| Fase funcional | Pruebas derivadas de OpenAPI, ejecutadas por un motor sustituible (por defecto Schemathesis) |
| Salidas | Veredicto, reporte en consola, reporte JSON, código de salida por veredicto |
| Plataformas | Linux, macOS y Windows con Docker instalado |
| Ejecución | Local y en CI (no interactiva) |

### 2.2 Fuera del alcance (no implementar)

- Kubernetes, Swarm, Podman u otros orquestadores.
- Reparar, sugerir correcciones o modificar el Compose o el código de la aplicación (**RN-05**).
- Invocar, integrar o conocer al agente de IA que hizo la reparación (**RNF-01**).
- Swagger 2.0, GraphQL, gRPC, WebSockets.
- Pruebas de interfaz gráfica, de carga o de seguridad.
- Pruebas con estado (secuencias encadenadas) y autenticación compleja (OAuth2 dinámico). Solo se admiten cabeceras estáticas (RF-11).
- Interfaz web, base de datos propia, servicios persistentes.
- Aislamiento de puertos del host (ver D-06).

---

## 3. Modelo de dominio y mapeo a código

El modelo conceptual (diagrama de clases) usa nombres en español. El código usa los equivalentes en inglés de la tabla.

| Clase del modelo | Clase en código | Atributos clave (código) |
|---|---|---|
| `Verificacion` | `Verification` | `id: str`, `started_at`, `finished_at` |
| `ReparacionCompose` | `ComposeInput` | `path: Path`, `sha256: str` (RN-05) |
| `EspecificacionOpenAPI` | `OpenApiInput` | `path: Path`, `openapi_version: str \| None`, `is_valid: bool`, `sha256: str` |
| `OperacionAPI` | `ApiOperation` | `method: str`, `path: str`, `operation_id: str \| None` |
| `ConfiguracionVerificacion` | `VerificationConfig` | `deploy_timeout_s`, `functional_timeout_s`, `request_timeout_s`, `seed`, `checks`, `mode`, `automated` |
| `EntornoDespliegue` | `DeploymentEnvironment` | `project_name`, `status`, `created_at`, `destroyed_at` |
| `Servicio` | `ServiceInfo` | `name`, `image`, `published_ports: list[int]`, `has_healthcheck: bool` |
| `ComprobacionBasica` | `BasicCheck` | `type: CheckType`, `service: str`, `status: ResultStatus`, `detail: str` |
| `PruebaFuncional` | `FunctionalTest` | `operation_id`, `method`, `path`, `status`, `check_name`, `input_used`, `observed_response`, `difference` |
| `ResultadoVerificacion` | `VerificationResult` | `basic_status`, `functional_status`, `verdict`, `discrepancy_detected`, `message` |
| `Reporte` | `Report` | `format`, `generated_at`, `path` |

**Enumeraciones** (valores exactos, en `domain/enums.py`):

| Enum | Valores |
|---|---|
| `Verdict` | `APROBADA`, `RECHAZADA_BASICA`, `RECHAZADA_FUNCIONAL`, `INCONCLUSA` |
| `ResultStatus` | `APROBADO`, `FALLIDO`, `OMITIDO`, `ERROR_INFRAESTRUCTURA` |
| `CheckType` | `ESTADO_CONTENEDOR`, `HEALTHCHECK`, `PUERTO` |
| `ReportFormat` | `TEXTO`, `JSON` |

**Invariantes del modelo que el código debe respetar:**

- Si el `OpenApiInput` o el `ComposeInput` son inválidos, **no** se crea `DeploymentEnvironment` (cardinalidad `0..1`).
- Si `basic_status != APROBADO`, **no** existe ningún `FunctionalTest` y `functional_status = OMITIDO` (RN-02).
- `discrepancy_detected = True` si y solo si `basic_status = APROBADO` y `functional_status = FALLIDO` (RN-04).

---

## 4. Reglas de negocio

| ID | Regla |
|---|---|
| RN-01 | Una reparación es válida solo si supera las comprobaciones básicas **y** las funcionales. |
| RN-02 | Las pruebas funcionales solo se ejecutan si las básicas pasaron. |
| RN-03 | Cada verificación corre en un entorno aislado con nombre de proyecto Compose único, destruido al terminar (incluso ante errores). |
| RN-04 | Si las básicas pasan y las funcionales fallan, el veredicto marca explícitamente la discrepancia. |
| RN-05 | La herramienta nunca modifica el Compose ni el código de la aplicación. |
| RN-06 | Si el OpenAPI falta o es inválido, el veredicto es `INCONCLUSA`, nunca `APROBADA`. |

---

## 5. Requisitos funcionales con criterios de aceptación

| ID | Prior. | Requisito | Criterios de aceptación (verificables con prueba automatizada) |
|---|---|---|---|
| **RF-01** | M | Recibir como entrada el Compose reparado y el OpenAPI. | **Dado** `verify --compose a.yml --openapi b.yaml`, **entonces** ambos paths se registran en el reporte con su SHA-256. Si falta `--compose` o `--openapi` como argumento, sale con código **2** y mensaje de uso. Si el argumento existe pero el archivo no existe o no se puede leer, el veredicto es `INCONCLUSA` (RN-06) con código **30**. |
| **RF-02** | M | Validar sintaxis de ambos archivos antes de ejecutar. | Compose: YAML válido, clave `services` no vacía y `docker compose config --quiet` exitoso. OpenAPI: se parsea y valida contra su versión (3.0.x o 3.1.x); Swagger 2.0 se rechaza con mensaje claro. Si alguno falla: `INCONCLUSA`, **no se ejecuta `up`**, el reporte indica archivo y causa (ver D-01). |
| **RF-03** | M | Levantar el despliegue en entorno aislado y esperar disponibilidad. | Se ejecuta con `-p cv-<id>` único. Espera hasta `deploy_timeout_s`. Si no se levanta o excede el tiempo por causa del Compose: `RECHAZADA_BASICA`. Si la causa es del entorno (daemon caído, puerto del host ocupado, red): `INCONCLUSA` (ver D-03). |
| **RF-04** | M | Ejecutar comprobaciones básicas. | Produce una `BasicCheck` por servicio y tipo (sección 9.4). Un solo `FALLIDO` implica `basic_status = FALLIDO`. Cada fallo incluye el servicio y la causa. |
| **RF-05** | M | Derivar y ejecutar pruebas funcionales desde OpenAPI. | Se invoca el motor funcional con la URL base resuelta, la semilla y los checks configurados. Cada operación probada genera un `FunctionalTest`. Un fallo registra operación, entrada usada y diferencia observada. |
| **RF-06** | M | Omitir pruebas funcionales si las básicas fallan. | Con una fase básica fallida, el motor funcional **no se invoca** (se comprueba con un doble de prueba) y `functional_status = OMITIDO`. |
| **RF-07** | M | Clasificar en uno de los cuatro veredictos. | Función pura que cumple la tabla de decisión de la sección 12, con una prueba por fila. |
| **RF-08** | M | Generar reporte con el detalle de cada comprobación y prueba. | Reporte de texto en consola y archivo; contiene veredicto, discrepancia, cada `BasicCheck` y cada `FunctionalTest` fallido. |
| **RF-09** | M | Destruir el entorno y liberar recursos, incluso ante errores. | Tras cualquier ruta (éxito, fallo, excepción, `Ctrl+C`), no quedan contenedores, redes ni volúmenes del proyecto `cv-<id>` (`docker compose -p cv-<id> ps -a` vacío y `docker network ls`/`docker volume ls` sin restos). |
| **RF-10** | S | Código de salida distinto por veredicto (CI). | Códigos de la sección 10.3, verificados por prueba. |
| **RF-11** | S | Configurar tiempos de espera, semilla y alcance. | Flags de la sección 10.1 y archivo `composeverify.toml` (sección 10.2). La precedencia es CLI > archivo > defecto. Los valores efectivos se registran en el reporte. |
| **RF-12** | C | Exportar reporte JSON. | Archivo que cumple el esquema de la sección 11.1, validado en una prueba. |

### Requisito adicional derivado (no estaba en el modelo)

| ID | Prior. | Requisito | Criterio |
|---|---|---|---|
| **RF-13** | M | Modo de solo fase básica (`--phase basic`) para el mecanismo A de la tesis. | Con `--phase basic` no se invoca el motor funcional, `functional_status = OMITIDO` y el veredicto es `APROBADA` si pasa lo básico. El reporte indica `"phase": "basic"` y que el veredicto **no** incluye verificación funcional. |

> Si RF-13 contradice la intención del modelo, anótalo en `docs/DECISIONS.md`. Es necesario para la comparación A/B de la tesis.

---

## 6. Requisitos no funcionales con criterios medibles

| ID | Atributo | Requisito | Cómo se comprueba |
|---|---|---|---|
| **RNF-01** | Independencia | La herramienta no depende del agente que hizo la reparación ni usa sus salidas. | Ningún módulo importa, nombra ni consulta agentes de IA. El único insumo es el archivo Compose. Revisión de código. |
| **RNF-02** | Reproducibilidad | Mismas entradas + misma semilla → resultados equivalentes. | La semilla se pasa al motor y se registra. Prueba de integración: dos ejecuciones sobre el fixture "correcto" producen el mismo veredicto y el mismo conjunto de operaciones probadas. |
| **RNF-03** | Seguridad / aislamiento | No interfiere con otros contenedores del host ni expone puertos adicionales. | Solo se usa `-p cv-<id>`; la herramienta nunca ejecuta comandos sobre recursos fuera de ese proyecto; nunca usa `docker system prune` ni equivalentes; no añade mapeos de puertos. Subprocesos sin `shell=True`. |
| **RNF-04** | Rendimiento | Tiempo acotado y configurable. | Los tiempos máximos por fase son configurables (defectos en 10.1). El tiempo de cada fase se registra. El umbral objetivo se define tras el piloto (D-08). |
| **RNF-05** | Usabilidad | Mensajes de error con causa y cómo corregirla. | Cada tipo de `INCONCLUSA` y `RECHAZADA_BASICA` tiene un mensaje en español con causa y sugerencia (catálogo en `messages.py`). |
| **RNF-06** | Portabilidad | Linux, macOS y Windows. | Sin rutas con `/` literales (usar `pathlib`); subprocesos con listas de argumentos; CI con matriz de los tres sistemas para pruebas unitarias. |
| **RNF-07** | Mantenibilidad | El motor funcional se sustituye sin cambiar el resto. | Existe el puerto `FunctionalTestEngine` (sección 8.2); el orquestador solo conoce el puerto. Existe una prueba con un motor falso. |
| **RNF-08** | Fiabilidad | Un fallo de infraestructura nunca produce `APROBADA`. | Prueba por cada fuente de error: Docker ausente, daemon caído, motor funcional que falla o no genera reporte, cero operaciones probadas → siempre `INCONCLUSA`. |

---

## 7. Casos de uso y flujo principal

Actor único (humano): **Desarrollador / DevOps**. Docker Compose, la aplicación bajo prueba y el CI son **sistemas externos**, no actores.

| CU | Nombre | Realizado por |
|---|---|---|
| CU-01 | Verificar reparación Docker Compose | `Orchestrator` |
| CU-02 | Ejecutar comprobaciones básicas | `BasicVerifier` |
| CU-03 | Ejecutar pruebas funcionales desde OpenAPI | `FunctionalTestEngine` |
| CU-04 | Generar reporte de veredicto | `ReportGenerator` |
| CU-05 | Configurar parámetros | `ConfigManager` |
| CU-06 | Ejecutar en modo automatizado (CI) | `cli.py` (flag `--ci`, códigos de salida) |

### 7.1 Algoritmo del orquestador (CU-01)

```text
function verify(config) -> VerificationResult:
    verification = new Verification(id = short_uuid(), started_at = now())
    hashes_before = sha256(compose), sha256(openapi)      # puede fallar si no existen
    environment = None
    try:
        # RF-01, RF-02, RN-06
        inputs = input_validator.validate(config.compose, config.openapi)
        if inputs.invalid:
            return finish(INCONCLUSA, reason = inputs.reason)

        # RF-03, RN-03
        deployment = deployment_manager.up(compose, project = "cv-" + verification.id,
                                           timeout = config.deploy_timeout_s)
        environment = deployment.environment
        if deployment.outcome == INFRA_ERROR:    return finish(INCONCLUSA, ...)
        if deployment.outcome == REPAIR_FAILURE: return finish(RECHAZADA_BASICA, ...)

        # RF-04  (CU-02)
        basic = basic_verifier.run(environment)

        # RF-06, RN-02, RF-13
        if basic.status == APROBADO and config.phase == "full":
            base_url = resolve_base_url(config, environment)          # sección 9.5
            functional = functional_engine.run(request(openapi, base_url, ...))   # RF-05 (CU-03)
        else:
            functional = skipped()                                    # OMITIDO

        # RF-07, RN-01, RN-04
        return finish(verdict_evaluator.evaluate(inputs, basic, functional, config.phase))
    except KeyboardInterrupt:  return finish(INCONCLUSA, reason = "interrumpido")
    except Exception as e:     return finish(INCONCLUSA, reason = classify(e))   # RNF-08
    finally:
        # RF-09, RN-03: SIEMPRE, si environment fue creado
        if environment: deployment_manager.down(environment)
        # RN-05
        verification.inputs_unmodified = (hashes_before == hashes_after())
        # RF-08, RF-12
        report_generator.write(verification, ...)
```

`finish(...)` construye el `VerificationResult`; el código de salida se deriva de él (sección 10.3). Si `inputs_unmodified` es falso, el reporte lo marca como **error grave** y el código de salida es el de `INCONCLUSA`, aunque el veredicto previo fuera otro (RN-05).

---

## 8. Arquitectura

### 8.1 Componentes (estilo CLI modular en capas)

```text
cli.py ──► orchestrator.py ──► input_validation.py
                │         ├──► deployment.py        ──► ComposeRunner ──► [docker compose]
                │         ├──► basic_checks.py      ──► ComposeRunner, TcpProbe
                │         ├──► functional/port.py   ◄── functional/schemathesis_adapter.py ──► [schemathesis CLI] ──► [App]
                │         ├──► verdict.py           (función pura)
                │         └──► reporting.py
                └─ config.py
```

| Componente | Módulo | Responsabilidad |
|---|---|---|
| Interfaz CLI | `cli.py` | Parsear argumentos, mostrar resultados, devolver código de salida |
| Gestor de configuración | `config.py` | Leer, fusionar y validar parámetros |
| Validador de entradas | `input_validation.py` | RF-02, RN-06 |
| Orquestador | `orchestrator.py` | Flujo CU-01; aplica RN-01 y RN-02 |
| Gestor de despliegue | `deployment.py` | Único adaptador hacia Docker Compose (RN-03) |
| Verificador básico | `basic_checks.py` | CU-02 |
| Puerto + Adaptador funcional | `functional/` | CU-03; sustituible (RNF-07) |
| Evaluador de veredicto | `verdict.py` | Función pura (RF-07) |
| Generador de reportes | `reporting.py` | CU-04 |

**Regla de dependencias:** `domain/` no importa nada del resto. `orchestrator.py` depende de **interfaces** (Protocols), nunca de implementaciones concretas, que se inyectan en `cli.py`. Solo `deployment.py` y su `ComposeRunner` ejecutan `docker`; solo `schemathesis_adapter.py` ejecuta `schemathesis`.

### 8.2 Interfaces (Protocols) — contrato mínimo

```python
# composeverify/domain/ports.py
from typing import Protocol
from pathlib import Path

class ComposeRunner(Protocol):
    def validate_config(self, compose: Path) -> CommandResult: ...
    def up(self, project: str, compose: Path, timeout_s: int) -> CommandResult: ...
    def ps(self, project: str, compose: Path) -> list[ContainerState]: ...
    def port(self, project: str, compose: Path, service: str, container_port: int) -> int | None: ...
    def down(self, project: str, compose: Path) -> CommandResult: ...

class TcpProbe(Protocol):
    def can_connect(self, host: str, port: int, timeout_s: float) -> bool: ...

class FunctionalTestEngine(Protocol):
    name: str
    def version(self) -> str: ...
    def run(self, request: FunctionalRunRequest) -> FunctionalRunResult: ...
```

```python
@dataclass(frozen=True)
class CommandResult:            # resultado de un subproceso
    args: list[str]; returncode: int; stdout: str; stderr: str; duration_s: float; timed_out: bool

@dataclass(frozen=True)
class FunctionalRunRequest:
    openapi_path: Path; base_url: str; seed: int; checks: list[str]
    mode: str                   # "positive" | "negative" | "all" (verificar)
    timeout_s: int; request_timeout_s: int
    headers: dict[str, str]; workdir: Path

@dataclass(frozen=True)
class FunctionalRunResult:
    status: ResultStatus        # APROBADO | FALLIDO | ERROR_INFRAESTRUCTURA
    engine_name: str; engine_version: str
    operations_total: int; operations_tested: int
    tests: list[FunctionalTest]
    error: str | None           # causa si ERROR_INFRAESTRUCTURA
    raw_report_path: Path | None
```

El adaptador **nunca lanza excepciones por fallos del motor**: los devuelve como `ERROR_INFRAESTRUCTURA` con `error` descriptivo.

### 8.3 Estructura del repositorio

```text
composeverify/
├── pyproject.toml
├── README.md                 # quickstart y puerta de entrada
├── LICENSE
├── docs/
│   ├── README.md             # índice de la documentación
│   ├── SPIKE.md              # resultados del Hito 0
│   ├── DECISIONS.md          # decisiones y supuestos
│   ├── guia/                 # instalación, CLI, configuración, reportes, problemas
│   ├── desarrollo/           # arquitectura, pruebas, plan de hitos
│   └── referencia/
│       └── especificacion.md # este documento
├── src/composeverify/
│   ├── __init__.py           # __version__
│   ├── __main__.py
│   ├── cli.py
│   ├── config.py
│   ├── messages.py           # catálogo de mensajes al usuario (es)
│   ├── input_validation.py
│   ├── orchestrator.py
│   ├── deployment.py
│   ├── basic_checks.py
│   ├── verdict.py
│   ├── reporting.py
│   ├── domain/
│   │   ├── enums.py
│   │   ├── models.py         # dataclasses del dominio
│   │   └── ports.py
│   ├── functional/
│   │   ├── schemathesis_adapter.py
│   │   └── junit_parser.py
│   └── infra/
│       ├── compose_cli.py    # implementación de ComposeRunner
│       ├── subprocess_utils.py
│       ├── tcp_probe.py
│       └── hashing.py
└── tests/
    ├── unit/
    ├── integration/          # requieren Docker; marcador pytest "docker"
    └── fixtures/
        └── apps/             # ver sección 13.2
```

### 8.4 Tecnología y dependencias

| Elemento | Decisión |
|---|---|
| Lenguaje | Python **≥ 3.11** (usa `tomllib`) |
| Empaquetado | `pyproject.toml`, layout `src/`, entrada de consola `composeverify = composeverify.cli:main` |
| CLI | `argparse` de la biblioteca estándar (sin dependencias extra) |
| Ejecución dependiente | Docker Compose **v2** (`docker compose`) y su CLI `docker` en el `PATH` |
| Dependencias de ejecución | `schemathesis` (serie **4.x**; al redactar esta especificación la última versión encontrada fue 4.24.3, de julio de 2026 — **(verificar)** la última antes de fijar), `PyYAML`, `openapi-spec-validator` |
| Dependencias de desarrollo | `pytest`, `pytest-cov`, `ruff`, `mypy` |
| Calidad | Tipos en todo el código (`mypy --strict` en `src/`), `ruff` sin avisos, cobertura ≥ 85 % en pruebas unitarias |

Fija la versión de Schemathesis con un rango (por ejemplo `>=4.24,<5`) y registra la versión exacta usada en cada reporte. **Importante:** Schemathesis v4 reorganizó su CLI y su API de Python respecto de v3 (opciones renombradas, `from_path` movido). Por eso el adaptador lo invoca como **subproceso CLI** y lee su reporte, en lugar de importarlo como biblioteca: aísla los cambios entre versiones en un solo archivo.

---

## 9. Especificación por componente

### 9.1 Gestor de configuración (`config.py`)

- Dataclass inmutable `VerificationConfig` con los parámetros de 10.1.
- Precedencia: **argumentos CLI > `composeverify.toml` > valores por defecto**.
- Valida tipos y rangos (tiempos > 0; semilla entera; `phase` ∈ {`full`, `basic`}). Un valor inválido es error de uso (código 2).
- El objeto resultante se serializa completo en el reporte (`config`), excepto valores de cabeceras (solo nombres; los valores se enmascaran como `***`).

### 9.2 Validador de entradas (`input_validation.py`)

Orden de validación y mensajes (cada fallo → `InputValidation(valid=False, reason, file)`):

1. **Existencia y lectura** de ambos archivos.
2. **Compose:** parseo YAML; debe ser un mapa con clave `services` no vacía; luego `ComposeRunner.validate_config`. Si `docker` no existe en el `PATH`: error de entorno (`INCONCLUSA`, mensaje "Docker no está instalado o no está en el PATH").
3. **OpenAPI:** parseo JSON/YAML; debe tener `openapi` con valor `3.0.x` o `3.1.x` (si es `swagger: "2.0"`: rechazo explícito); validación con `openapi-spec-validator`; debe declarar **al menos una operación** en `paths`.
4. Calcular SHA-256 de ambos archivos (para RN-05).

Extrae la lista de `ApiOperation` (se usa en el reporte para `operations_total`).

### 9.3 Gestor de despliegue (`deployment.py` + `infra/compose_cli.py`)

**Nombre de proyecto:** `cv-` + 8 caracteres hexadecimales aleatorios (`uuid4().hex[:8]`), en minúsculas (Compose exige nombres válidos).

**Comandos** (todos con lista de argumentos, `shell=False`, con *timeout*; **(verificar)** salida y flags en el Hito 0):

| Acción | Comando |
|---|---|
| Validar | `docker compose -f <compose> config --quiet` |
| Levantar | `docker compose -p <proj> -f <compose> --project-directory <dir del compose> up -d --wait --wait-timeout <s>` |
| Estado | `docker compose -p <proj> -f <compose> ps -a --format json` |
| Puerto | `docker compose -p <proj> -f <compose> port <servicio> <puerto>` |
| Destruir | `docker compose -p <proj> -f <compose> down -v --remove-orphans` |

Notas:

- `--project-directory` es el directorio del Compose, para que rutas relativas y el archivo `.env` se resuelvan como en el uso normal del desarrollador.
- La salida de `ps --format json` puede ser un **arreglo JSON** o **una línea JSON por contenedor** según la versión de Compose; el parser debe aceptar ambos.
- **`down` siempre se ejecuta si `up` fue intentado**, incluso si `up` falló a medias. Si `down` falla, se reintenta una vez; si vuelve a fallar, el reporte incluye el aviso `entorno_no_destruido: true` con el nombre del proyecto para limpieza manual.

**Clasificación de fallos de `up`** (heurística, ver D-03). Se examina `stderr` con patrones configurables:

| Clase | Ejemplos de patrón (sin distinguir mayúsculas) | Resultado |
|---|---|---|
| Entorno | `cannot connect to the docker daemon`, `port is already allocated`, `address already in use`, `i/o timeout`, `no such host`, `tls handshake timeout`, `toomanyrequests` | `INCONCLUSA` |
| Reparación | cualquier otro código de salida distinto de 0, incluido el *timeout* de `--wait` y servicios `unhealthy` o salidos con error | `RECHAZADA_BASICA` |

En ambos casos se guarda un extracto de `stderr` (máx. 4000 caracteres, sin valores de variables de entorno) en el reporte.

### 9.4 Verificador básico (`basic_checks.py`)

Se ejecuta tras un `up` exitoso. Para cada servicio devuelto por `ps -a`:

| Tipo (`CheckType`) | Se aprueba si… | Falla si… |
|---|---|---|
| `ESTADO_CONTENEDOR` | `State = running`; **o** `State = exited` con `ExitCode = 0` (tarea puntual, como una migración) | `restarting`, `dead`, `paused`, o `exited` con código ≠ 0 |
| `HEALTHCHECK` | El servicio define healthcheck y su estado es `healthy`. Si no define healthcheck, la comprobación se **omite** (no cuenta como fallo) y se registra como informativa | Estado `unhealthy` o `starting` tras el `--wait` |
| `PUERTO` | Para cada puerto **publicado** (`PublishedPort > 0`, protocolo TCP) del servicio `running`, la conexión TCP a `127.0.0.1:<puerto>` se establece dentro de 3 s | La conexión es rechazada o excede el tiempo |

Resultado global: `FALLIDO` si algún check es `FALLIDO`; `ERROR_INFRAESTRUCTURA` si `ps` no se pudo obtener o parsear; si no, `APROBADO`. Un despliegue sin **ningún** servicio en `running` es `FALLIDO`.

### 9.5 Resolución de la URL base

Orden de prioridad:

1. `--base-url <url>` explícita (recomendada cuando el Compose publica un puerto fijo).
2. `--service <nombre> --service-port <puerto>`: se resuelve con `docker compose port` → `http://127.0.0.1:<puerto publicado>`.
3. Si no hay ninguna de las dos y el Compose publica exactamente **un** puerto en un único servicio, se usa ese y se registra como supuesto. Si hay más de uno: `INCONCLUSA` con el mensaje "Indique --base-url o --service/--service-port".

**Sonda de disponibilidad HTTP** (antes de lanzar el motor): `GET <base_url>/` con reintentos hasta `readiness_timeout_s` (defecto 30 s). Cualquier respuesta HTTP (incluso 404 o 500) cuenta como "responde". Si nunca responde: `ERROR_INFRAESTRUCTURA` → `INCONCLUSA` (CU-03, flujo 3a; ver D-02).

### 9.6 Motor funcional — adaptador de Schemathesis (`functional/`)

**Invocación** como subproceso. El ejecutable se busca primero en el directorio del intérprete actual (`Path(sys.executable).parent`) y luego en el `PATH` **(verificar)** (`schemathesis` y alias `st`).

Comando base (todos los nombres de opción **(verificar)** con `schemathesis run --help` en el Hito 0; si alguno difiere, ajústalo **solo** en este archivo):

```text
schemathesis run <openapi_path>
    --url <base_url>
    --generation-seed <seed>
    --checks <lista separada por comas>
    --phases <examples,coverage,fuzzing>        # defecto: ver 10.1
    --report junit --report-dir <workdir>
    --report-junit-path <workdir>/schemathesis-junit.xml
    --header "Nombre: valor"                    # una por cada cabecera configurada
```

Parámetros por defecto y su justificación:

| Parámetro | Defecto | Motivo |
|---|---|---|
| `checks` | `not_a_server_error, status_code_conformance, content_type_conformance, response_schema_conformance` | Detectan que la aplicación **responde conforme al contrato**, que es lo que rompe una reparación incorrecta. Excluir `all` evita falsos positivos de comprobaciones de robustez (ver D-04). Nombres **(verificar)**. |
| `mode` | solo datos válidos (`positive`) **(verificar el flag)** | La tesis mide si la reparación **rompió el comportamiento**, no la robustez de validación de la API ante entradas inválidas. |
| `seed` | `42` | RNF-02. Siempre se registra. |

**Interpretación del resultado** (en este orden):

1. Si el proceso excede `functional_timeout_s` → matar el proceso, `ERROR_INFRAESTRUCTURA` ("tiempo agotado").
2. Si no existe el archivo JUnit o no se puede parsear → `ERROR_INFRAESTRUCTURA` (incluir `stderr`; cubre esquema ilegible o error interno del motor).
3. Parsear el JUnit: cada `<testcase>` es una operación. `<failure>`/`<error>` → `FunctionalTest` con `status = FALLIDO` y el texto del fallo en `difference`.
4. Si `operations_tested == 0` → `ERROR_INFRAESTRUCTURA` ("no se probó ninguna operación"). **Nunca** `APROBADO` (RNF-08).
5. Si hay al menos un caso fallido → `FALLIDO`. Si no, `APROBADO`.
6. Extracción de `input_used` y `observed_response` desde el texto del fallo es **mejor esfuerzo** (el formato exacto es del motor); si no se puede, se guarda el texto completo en `difference`.

Además, guarda el JUnit original en `<workdir>` y su ruta en el reporte (`raw_report_path`), para auditoría.

### 9.7 Evaluador de veredicto (`verdict.py`)

Función pura, sin E/S. Firma:

```python
def evaluate(inputs_valid: bool, deploy_outcome: DeployOutcome,
             basic: ResultStatus, functional: ResultStatus, phase: str) -> VerdictDecision
```

La tabla de decisión está en la **sección 12**.

### 9.8 Generador de reportes (`reporting.py`)

- **Consola** (siempre): resumen legible (formato en 11.2). Con `--quiet`, solo la línea de veredicto.
- **Archivo JSON** (RF-12): esquema en 11.1, escrito en `--output-dir` (defecto `./composeverify-report/`) como `report-<id>.json`.
- **Archivo de texto**: mismo contenido que la consola, `report-<id>.txt`.
- El reporte se escribe **aunque** la verificación sea `INCONCLUSA` o haya excepciones. Si el directorio de salida no es escribible, se avisa por consola y el código de salida no cambia.
- Nunca incluir valores de variables de entorno, tokens ni contenido de cabeceras.

---

## 10. Interfaz de línea de comandos

### 10.1 Comando y parámetros

```text
composeverify verify --compose <archivo.yml> --openapi <archivo.yaml|json> [opciones]
composeverify --version
composeverify doctor                       # (C) comprueba docker, compose y schemathesis
```

| Opción | Defecto | Descripción | RF |
|---|---|---|---|
| `--compose PATH` | (obligatoria) | Compose reparado | RF-01 |
| `--openapi PATH` | (obligatoria) | Especificación OpenAPI | RF-01 |
| `--base-url URL` | — | URL base de la aplicación (9.5) | RF-05 |
| `--service NAME` / `--service-port N` | — | Resolver URL por `docker compose port` | RF-05 |
| `--phase {full,basic}` | `full` | `basic` = mecanismo A | RF-13 |
| `--deploy-timeout SEG` | `120` | Espera máxima de `up --wait` | RF-11 |
| `--readiness-timeout SEG` | `30` | Espera máxima de la sonda HTTP | RF-11 |
| `--functional-timeout SEG` | `300` | Duración máxima de la fase funcional | RF-11 |
| `--request-timeout SEG` | `10` | Tiempo máximo por solicitud | RF-11 |
| `--seed N` | `42` | Semilla de generación | RF-11, RNF-02 |
| `--checks LISTA` | ver 9.6 | Checks del motor funcional | RF-11 |
| `--phases LISTA` | `examples,coverage,fuzzing` **(verificar defecto sensato)** | Fases de generación del motor | RF-11 |
| `--header "K: V"` (repetible) | — | Cabecera estática para las pruebas | RF-11 |
| `--output-dir DIR` | `./composeverify-report` | Destino de reportes | RF-08 |
| `--config PATH` | `./composeverify.toml` si existe | Archivo de configuración | RF-11 |
| `--ci` | `false` | Sin color, sin barras de progreso, salida estable | CU-06 |
| `--quiet` / `--verbose` | — | Nivel de detalle | RNF-05 |

### 10.2 Archivo `composeverify.toml`

Las mismas opciones, con guiones bajos. Ejemplo:

```toml
phase = "full"
base_url = "http://127.0.0.1:3000"
deploy_timeout = 120
seed = 42
checks = ["not_a_server_error", "status_code_conformance", "response_schema_conformance"]

[headers]
X-Api-Key = "${API_KEY}"     # se expande desde el entorno; nunca se registra
```

### 10.3 Códigos de salida (RF-10)

| Código | Significado |
|---|---|
| `0` | `APROBADA` |
| `10` | `RECHAZADA_BASICA` |
| `20` | `RECHAZADA_FUNCIONAL` (discrepancia detectada) |
| `30` | `INCONCLUSA` (entradas inválidas, error de entorno o de infraestructura) |
| `2` | Error de uso (argumentos faltantes o inválidos) |
| `130` | Interrumpido por el usuario (tras limpiar el entorno) |

---

## 11. Formatos de reporte

### 11.1 Esquema JSON (versión `1.0`)

```json
{
  "schema_version": "1.0",
  "tool": { "name": "composeverify", "version": "0.1.0" },
  "verification_id": "a1b2c3d4",
  "phase": "full",
  "started_at": "2026-11-14T15:04:05Z",
  "finished_at": "2026-11-14T15:05:12Z",
  "duration_seconds": 67.2,
  "inputs": {
    "compose":  { "path": "repair/docker-compose.yml", "sha256": "…" },
    "openapi":  { "path": "openapi.yaml", "sha256": "…", "version": "3.0.3" },
    "unmodified_after_run": true
  },
  "config": { "seed": 42, "deploy_timeout_s": 120, "checks": ["…"], "headers": ["X-Api-Key"] },
  "environment": {
    "project_name": "cv-a1b2c3d4",
    "services": [ { "name": "api", "image": "…", "published_ports": [3000], "has_healthcheck": true } ],
    "destroyed": true,
    "not_destroyed_warning": false
  },
  "basic": {
    "status": "APROBADO",
    "checks": [ { "type": "ESTADO_CONTENEDOR", "service": "api", "status": "APROBADO", "detail": "running" } ]
  },
  "functional": {
    "status": "FALLIDO",
    "engine": { "name": "schemathesis", "version": "4.24.3" },
    "base_url": "http://127.0.0.1:3000",
    "operations_total": 12,
    "operations_tested": 12,
    "tests": [
      { "operation_id": "listProducts", "method": "GET", "path": "/products",
        "status": "FALLIDO", "check": "not_a_server_error",
        "input_used": "GET /products", "observed_response": "500 Internal Server Error",
        "difference": "texto del fallo reportado por el motor" }
    ],
    "raw_report_path": "composeverify-report/schemathesis-junit-a1b2c3d4.xml"
  },
  "result": {
    "verdict": "RECHAZADA_FUNCIONAL",
    "discrepancy_detected": true,
    "message": "Las comprobaciones básicas pasaron, pero fallaron pruebas funcionales.",
    "exit_code": 20
  }
}
```

Reglas: si `functional` no se ejecutó, `functional.status = "OMITIDO"` y `tests = []`. Si las entradas son inválidas, `environment` es `null`. Las marcas de tiempo son UTC ISO-8601. Crea un esquema JSON (`report.schema.json`) y valida con él en una prueba.

### 11.2 Texto de consola (ejemplo)

```text
ComposeVerify 0.1.0 — verificación a1b2c3d4
Compose : repair/docker-compose.yml
OpenAPI : openapi.yaml (3.0.3)

[1/3] Validación de entradas ......... OK
[2/3] Comprobaciones básicas ......... APROBADO  (4/4)
[3/3] Pruebas funcionales (OpenAPI) .. FALLIDO   (2 de 12 operaciones)
      ✗ GET /products  → 500  (not_a_server_error)
      ✗ GET /orders    → 500  (not_a_server_error)

VEREDICTO: RECHAZADA_FUNCIONAL
⚠ Discrepancia: el despliegue pasa las comprobaciones básicas pero falla las funcionales.
Entorno destruido: sí · Entradas sin modificar: sí · Semilla: 42
Reporte: composeverify-report/report-a1b2c3d4.json
```

---

## 12. Tabla de decisión del veredicto

Evaluar **en este orden**; la primera fila que aplique decide.

| # | `inputs_valid` | Despliegue (`up`) | Básicas | Funcionales | Veredicto | Discrepancia |
|---|---|---|---|---|---|---|
| 1 | no | — | — | — | `INCONCLUSA` | no |
| 2 | sí | error de **entorno** | — | — | `INCONCLUSA` | no |
| 3 | sí | falla por la **reparación** | — | — | `RECHAZADA_BASICA` | no |
| 4 | sí | ok | `ERROR_INFRAESTRUCTURA` | — | `INCONCLUSA` | no |
| 5 | sí | ok | `FALLIDO` | `OMITIDO` | `RECHAZADA_BASICA` | no |
| 6 | sí | ok | `APROBADO` | `OMITIDO` y `phase = basic` | `APROBADA` (solo básica; el reporte lo advierte) | no |
| 7 | sí | ok | `APROBADO` | `ERROR_INFRAESTRUCTURA` | `INCONCLUSA` | no |
| 8 | sí | ok | `APROBADO` | `FALLIDO` | `RECHAZADA_FUNCIONAL` | **sí** |
| 9 | sí | ok | `APROBADO` | `APROBADO` | `APROBADA` | no |

Reglas transversales: `entradas modificadas` (RN-05) → `INCONCLUSA` con mensaje grave. Cualquier excepción no prevista → `INCONCLUSA`. **No existe ninguna ruta a `APROBADA` que no pase por la fila 6 o la fila 9.**

---

## 13. Estrategia de pruebas

### 13.1 Niveles

| Nivel | Qué prueba | Dobles |
|---|---|---|
| **Unitarias** | `verdict.evaluate` (una prueba por fila de la sección 12), `config` (precedencia), `input_validation` (archivos válidos e inválidos), `basic_checks` (con `ComposeRunner` y `TcpProbe` falsos), parser de `ps` (arreglo y líneas), parser de JUnit, clasificación de fallos de `up` | `FakeComposeRunner`, `FakeFunctionalEngine`, `FakeTcpProbe` |
| **Contrato del adaptador** | `schemathesis_adapter` contra una API simulada local (servidor HTTP mínimo) sin Docker | Servidor de prueba en proceso |
| **Integración** (marcador `docker`) | Orquestador completo contra Docker real con los fixtures de 13.2 | Ninguno |
| **Propiedades de RN** | RN-03 (limpieza total), RN-05 (hashes iguales), RNF-02 (determinismo), RNF-08 (nunca `APROBADA` ante error) | — |

### 13.2 Fixtures de aplicaciones para integración

Crear una aplicación pequeña (por ejemplo FastAPI, que genera su OpenAPI sola, o una de NestJS si prefieres alinearla con la tesis) con:

- `GET /health` → 200 **sin tocar ninguna dependencia** (para que los healthchecks pasen siempre).
- `GET /products` y `POST /products`, que dependen de un segundo servicio (por ejemplo una base de datos o un servicio "inventario") alcanzado por una **variable de entorno**.
- Un `openapi.yaml` guardado como **referencia fija**, generado desde la versión correcta.

Y estas cuatro variantes de Compose:

| Fixture | Descripción | Veredicto esperado | Código |
|---|---|---|---|
| `ok/` | Configuración correcta | `APROBADA` | 0 |
| `basic_fail/` | El contenedor de la API sale con error al arrancar | `RECHAZADA_BASICA` | 10 |
| `discrepancy/` | Variable de entorno de la dependencia apuntando a un host inexistente: contenedor `running`, `/health` 200, pero `/products` devuelve 500 | `RECHAZADA_FUNCIONAL` con `discrepancy_detected = true` | 20 |
| `bad_openapi/` | Compose correcto, OpenAPI inválido | `INCONCLUSA` (sin crear entorno) | 30 |

La variante `discrepancy/` es la **más importante**: es la prueba de que la herramienta cumple su propósito. Para esa variante, correr también con `--phase basic` debe dar `APROBADA` (demostración del límite del mecanismo A).

### 13.3 Pruebas obligatorias de limpieza

Después de **cada** prueba de integración, verificar con comandos Docker que no quedan contenedores, redes ni volúmenes del proyecto `cv-*` usado. Incluir una prueba que interrumpa la ejecución (señal) a mitad de la fase funcional y confirme la limpieza.

---

## 14. Plan de implementación por hitos

Cada hito termina con pruebas en verde, `ruff` y `mypy` sin errores, y un commit.

| Hito | Contenido | Hecho cuando |
|---|---|---|
| **0 — Spike** | Instalar Schemathesis y comprobar: nombres reales de flags y de `--checks`, formato del JUnit con un fallo real, códigos de salida, defecto de `--phases`. Comprobar Docker Compose: `up --wait`, `--wait-timeout`, salida de `ps --format json`, `port`. Documentar todo en `docs/SPIKE.md` con los comandos y salidas reales. | `SPIKE.md` resuelve cada **(verificar)** de este documento |
| **1 — Núcleo** | Estructura del repo, `pyproject.toml`, `domain/` (enums, modelos, puertos), `verdict.py` con las 9 filas | Pruebas de la tabla 12 en verde |
| **2 — Entradas y configuración** | `config.py`, `input_validation.py`, `messages.py`, esqueleto de `cli.py` con códigos 2/30 | RF-01, RF-02, RF-11 con pruebas |
| **3 — Despliegue** | `infra/compose_cli.py`, `deployment.py`, clasificación de fallos, `down` garantizado | RF-03, RF-09 con dobles; luego prueba real con `ok/` |
| **4 — Fase básica** | `basic_checks.py`, `tcp_probe.py`, parser de `ps` | RF-04 con dobles y con `basic_fail/` |
| **5 — Fase funcional** | Puerto, `schemathesis_adapter.py`, `junit_parser.py`, sonda de disponibilidad, resolución de URL base | RF-05, RF-06 con el motor falso, contrato del adaptador y fixture `discrepancy/` |
| **6 — Orquestador y reportes** | `orchestrator.py`, `reporting.py`, esquema JSON, códigos de salida, hashes (RN-05) | RF-07, RF-08, RF-10, RF-12, RF-13 |
| **7 — Integración completa** | Los 4 fixtures de punta a punta, pruebas de limpieza e interrupción, determinismo (RNF-02) | Todas las pruebas de integración en verde |
| **8 — Cierre** | `README.md` (instalación, uso, ejemplos, códigos de salida, limitaciones), CI de ejemplo (GitHub Actions), `doctor` (opcional) | Un usuario nuevo ejecuta el ejemplo siguiendo solo el README |

---

## 15. Decisiones abiertas y supuestos

Estas decisiones **no están cerradas por los modelos de la tesis**. El valor por defecto indicado es el que el agente debe implementar, anotándolo en `docs/DECISIONS.md`. **Varias afectan directamente a la medición de la tesis**, por lo que deben revisarse con la persona responsable.

| ID | Cuestión | Por defecto (según modelos) | Alternativa a considerar |
|---|---|---|---|
| **D-01** | Un **Compose sintácticamente inválido** producido por el agente: los modelos dicen `INCONCLUSA` (CU-01, flujo 2a). Pero un archivo roto es una reparación **defectuosa**, no un fallo de la herramienta. | `INCONCLUSA` | `RECHAZADA_BASICA` para el Compose (y `INCONCLUSA` solo para el OpenAPI, según RN-06). Cambia las tasas de detección de la tesis. |
| **D-02** | La aplicación está `running` pero **nunca responde HTTP** (CU-03, flujo 3a). | `INCONCLUSA` | `RECHAZADA_BASICA` o `RECHAZADA_FUNCIONAL`: es plausible que la reparación sea la causante. |
| **D-03** | Clasificar fallos de `up` como "entorno" o "reparación" mediante **patrones en `stderr`** es heurístico. | Patrones de 9.3, configurables | Revisar con casos reales del piloto. |
| **D-04** | Los **checks** de Schemathesis pueden producir falsos positivos (por ejemplo, contratos incompletos). | Lista conservadora de 9.6, solo datos válidos | Ampliar tras medir falsos positivos sobre fixtures correctos. |
| **D-05** | Orden **reporte → destrucción** del BPMN/CU-01 frente a **destrucción → reporte** (permite registrar `destroyed`). | Destruir y luego reportar | Actualizar el BPMN y CU-01 para reflejarlo. |
| **D-06** | **Puertos fijos del host** en el Compose pueden chocar con otros servicios en ejecución (el nombre de proyecto único no los aísla). | Se detecta como error de entorno (`INCONCLUSA`) | Futuro: archivo *override* temporal sin mapeos de puertos fijos. |
| **D-07** | **Autenticación y datos previos**: muchas APIs requieren token o datos iniciales. | Solo cabeceras estáticas (`--header`) | Fuera de alcance de v1; documentar como limitación. |
| **D-08** | Umbral de **rendimiento** (RNF-04) no definido. | Solo se mide y registra | Fijarlo tras el piloto. |
| **D-09** | **RF-13** (`--phase basic`) no estaba en los modelos. | Implementarlo | Si se prefiere, simular el mecanismo A con un script aparte. |

### Limitación conocida que debe aparecer en el `README.md`

Las pruebas derivadas de OpenAPI verifican **lo que el contrato expresa** (códigos de estado, esquemas, tipos de contenido y restricciones declaradas). Una reparación que rompa una regla de negocio no declarada en el contrato **puede no ser detectada**. Esta limitación es parte de lo que la tesis debe medir; no debe ocultarse ni "corregirse" con heurísticas ajenas al contrato.

---

## 16. Definición de terminado (DoD) global

- [ ] Todos los requisitos **M** y **S** de la sección 5 cumplen sus criterios de aceptación con pruebas automatizadas.
- [ ] Los 4 fixtures de 13.2 producen exactamente el veredicto y el código de salida esperados.
- [ ] `--phase basic` sobre `discrepancy/` produce `APROBADA`; `--phase full` produce `RECHAZADA_FUNCIONAL`.
- [ ] Tras cualquier prueba (incluida la interrupción) no quedan recursos Docker del proyecto `cv-*`.
- [ ] Los archivos de entrada tienen el mismo SHA-256 antes y después de cada ejecución.
- [ ] No existe ninguna ruta que produzca `APROBADA` ante un error de infraestructura.
- [ ] `ruff`, `mypy --strict` y `pytest` pasan en Linux, macOS y Windows (las pruebas de Docker, al menos en Linux).
- [ ] `docs/SPIKE.md` y `docs/DECISIONS.md` están completos; ningún **(verificar)** queda sin resolver.
- [ ] `README.md` documenta instalación, uso, códigos de salida y la limitación del contrato OpenAPI.

---

## Apéndice A — Trazabilidad RF → componente → prueba

| RF | Componente | Prueba principal |
|---|---|---|
| RF-01 | `cli.py`, `input_validation.py` | unit: argumentos faltantes → 2; archivo inexistente → 30 |
| RF-02 | `input_validation.py` | unit: Compose/OpenAPI inválidos, Swagger 2.0 |
| RF-03 | `deployment.py` | unit con `FakeComposeRunner`; integración `ok/` |
| RF-04 | `basic_checks.py` | unit con falsos; integración `basic_fail/` |
| RF-05 | `functional/` | contrato del adaptador; integración `discrepancy/` |
| RF-06 | `orchestrator.py` | unit: el motor falso no se invoca tras fallo básico |
| RF-07 | `verdict.py` | unit: 9 filas |
| RF-08 | `reporting.py` | unit: contenido del reporte de texto |
| RF-09 | `deployment.py`, `orchestrator.py` | integración: limpieza tras éxito, fallo e interrupción |
| RF-10 | `cli.py` | unit: código por veredicto |
| RF-11 | `config.py` | unit: precedencia CLI > archivo > defecto |
| RF-12 | `reporting.py` | unit: validación contra `report.schema.json` |
| RF-13 | `orchestrator.py`, `verdict.py` | integración: `discrepancy/` con `--phase basic` |

## Apéndice B — Referencias externas a verificar durante el Hito 0

- Documentación de Docker Compose v2: `up --wait`, `--wait-timeout`, `ps --format`, `port`, `down`.
- Documentación de Schemathesis v4: referencia del CLI (`schemathesis run`), opciones de reporte (`--report`, `--report-dir`, `--report-junit-path`), semilla (`--generation-seed`), fases (`--phases`), lista de checks, y guía de migración v3 → v4.
- Especificaciones OpenAPI 3.0.x y 3.1.x.
