# Estrategia de pruebas

> **Estado:** vigente · **Última revisión:** 2026-12-03

## Niveles

| Nivel | Ubicación | Requisitos | Qué cubre |
|---|---|---|---|
| Unitario | `tests/unit/` | Ninguno (Python y el paquete instalado) | Lógica pura: veredicto, configuración, validación de entradas, comprobaciones básicas, clasificación de fallos, parseo JUnit, resolución de URL |
| Integración | `tests/integration/` | Docker Engine + Docker Compose v2 + Schemathesis 4.x | Flujo completo de punta a punta con contenedores reales |

Las pruebas unitarias **no** tocan Docker ni la red: las interfaces externas
(`ComposeRunner`, `TcpProbe`, `FunctionalTestEngine`) se sustituyen por dobles.

## Comandos

```bash
# Instalar el entorno
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# Unitarias (rápidas, sin Docker)
PYTHONPATH=src pytest tests/unit/

# Integración (requiere Docker real)
PYTHONPATH=src pytest tests/integration/ -m docker

# Todo
PYTHONPATH=src pytest

# Solo un marcador o un test concreto
PYTHONPATH=src pytest tests/integration/ -m docker -k discrepancy

# Calidad estática
ruff check src tests
mypy src
```

El marcador `docker` está declarado en `pyproject.toml` (`[tool.pytest.ini_options]`),
por lo que `-m docker` selecciona exactamente las pruebas que necesitan Docker real.

### Estado actual de las puertas de calidad

Medido el 2026-12-03 sobre `src/` y `tests/`:

| Puerta | Estado | Detalle |
|---|---|---|
| `pytest tests/unit/` | ✅ | 57 pruebas, todas pasan |
| `pytest tests/integration/ -m docker` | ⚠️ | requiere Docker; no verificado en esta revisión |
| `ruff check src tests` | ❌ | 55 errores (36 en `src/`, 19 en `tests/`), 37 corregibles automáticamente |
| `mypy src` (strict) | ❌ | 29 errores en 7 archivos |

Las reglas de `ruff` y `mypy --strict` están configuradas en `pyproject.toml`, pero las
puertas **no pasan todavía**. Los errores son previos a la documentación y no afectan al
comportamiento de la herramienta; deben resolverse antes de dar el DoD por cumplido.

## Cobertura por requisito

| Requisito | Prueba | Tipo |
|---|---|---|
| RF-01 — argumentos y entradas | `test_input_validation.py` | Unitario |
| RF-02 — Compose/OpenAPI inválidos | `test_input_validation.py` | Unitario |
| RF-03 — despliegue | `test_deployment.py` | Unitario + integración `ok/` |
| RF-04 — comprobaciones básicas | `test_basic_checks.py` | Unitario + integración `basic_fail/` |
| RF-05 — motor funcional | `test_functional.py` | Unitario + integración `discrepancy/` |
| RF-06 — el motor no se invoca tras fallo básico | `test_basic_checks.py`, orquestador | Unitario |
| RF-07 — veredicto (9 filas) | `test_verdict.py` (`TestVerdictRow1`..`Row9`) | Unitario |
| RF-08 — reporte de texto | `test_functional.py`, `reporting.py` | Unitario |
| RF-09 — limpieza | `test_end_to_end.py` (`_check_cleanup`) | Integración |
| RF-10 — códigos de salida | `test_end_to_end.py` | Integración |
| RF-11 — precedencia de configuración | `test_config.py` | Unitario |
| RF-12 — JSON contra esquema | pendiente: falta `report.schema.json` | — |
| RF-13 — `--phase basic` | `test_end_to_end.py::TestIntegrationDiscrepancy` | Integración |

## Fixtures de integración

| Fixture | Composición | Veredicto esperado | Código |
|---|---|---|---|
| `fixtures/ok/` | Compose correcto | `APROBADA` | `0` |
| `fixtures/basic_fail/` | El contenedor falla al arrancar | `RECHAZADA_BASICA` | `10` |
| `fixtures/discrepancy/` | Variable de entorno mal configurada: pasa lo básico, falla lo funcional | `RECHAZADA_FUNCIONAL` (`discrepancy_detected = true`) | `20` |
| `fixtures/bad_openapi/` | OpenAPI inválido | `INCONCLUSA` (sin desplegar nada) | `30` |
| `fixtures/apps/testapp/` | Aplicación de prueba (FastAPI) + contrato OpenAPI | — | — |

El caso `discrepancy/` es el que demuestra el objetivo de la tesis:

```text
--phase full  → RECHAZADA_FUNCIONAL (20)
--phase basic → APROBADA (0)
```

La misma reparación, dos veredictos según la fase: es la comparación A/B entre el
mecanismo básico y el funcional.

## Aplicación de prueba

`tests/fixtures/apps/testapp/` contiene una aplicación mínima con `GET /health`,
`GET /products` y `POST /products`, y una variable de entorno de la que depende su
comportamiento. El Dockerfile de la fixture la empaqueta para poder desplegarla con
Compose.

## Limpieza

Cada prueba de integración ejecuta `_check_cleanup()` al final: comprueba con
`docker ps -a` que no queda ningún contenedor cuyo nombre empiece por `cv-`. La
limpieza la garantiza el propio orquestador (`down -v --remove-orphans` en el
`finally`), incluso cuando `up` falla o se interrumpe la ejecución.

## Determinismo

Con la misma semilla (`--seed`, por defecto `42`) se generan las mismas operaciones y se
obtiene el mismo veredicto sobre el mismo fixture. Esto permite comparar ejecuciones
repetidas en el marco de la tesis (RNF-02).

## Pendientes

- **RF-12**: crear `report.schema.json` y la prueba que valide el JSON contra él. El
  formato actual está descrito en [`../guia/reportes.md`](../guia/reportes.md).
- Pruebas de Windows y macOS: requieren un entorno de CI con esos sistemas.
- Prueba de interrupción por señal a mitad de la fase funcional (prevista en el Hito 7).

## Ver también

- [`arquitectura.md`](arquitectura.md) — qué capa cubre cada prueba.
- [`plan-implementacion.md`](plan-implementacion.md) — en qué hito se implementó cada
  prueba.
