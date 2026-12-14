# ComposeVerify

Valida reparaciones de Docker Compose combinando comprobaciones básicas (estado, healthchecks, puertos) con pruebas funcionales derivadas de OpenAPI vía Schemathesis.

El caso que persigue: **el despliegue parece sano, pero la aplicación incumple su
contrato**. En ese caso el veredicto es `RECHAZADA_FUNCIONAL` y se marca
`discrepancy_detected`.

## Requisitos

- Python ≥ 3.11
- Docker Engine con Docker Compose v2 o superior (`docker compose`)
- Schemathesis 4.x (se usa como subproceso; no se instala con `pip`)

## Instalación

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Comprueba que las herramientas externas están disponibles:

```bash
composeverify doctor
```

## Uso

```bash
# Verificación completa (básica + funcional)
composeverify verify \
  --compose docker-compose.yml \
  --openapi openapi.yaml \
  --base-url http://127.0.0.1:3000

# Solo fase básica (mecanismo A)
composeverify verify \
  --compose docker-compose.yml \
  --openapi openapi.yaml \
  --phase basic

# Con archivo de configuración
composeverify verify \
  --compose docker-compose.yml \
  --openapi openapi.yaml \
  --config composeverify.toml
```

Si no se indica `--base-url`, la URL se resuelve con `--service/--service-port` o, si
solo hay un puerto publicado, con ese puerto. La referencia completa de opciones está
en [`docs/guia/uso-cli.md`](docs/guia/uso-cli.md).

## Veredictos y códigos de salida

| Código | Veredicto | Significado |
|---|---|---|
| `0` | `APROBADA` | Pasaron las comprobaciones básicas y funcionales |
| `10` | `RECHAZADA_BASICA` | Falló el despliegue o una comprobación básica |
| `20` | `RECHAZADA_FUNCIONAL` | Pasó lo básico pero falló lo funcional (discrepancia) |
| `30` | `INCONCLUSA` | La herramienta no pudo emitir un juicio |
| `2` | — | Error de uso o de configuración |
| `130` | — | Interrumpido por el usuario |

## Reportes

Cada ejecución escribe en `--output-dir` (por defecto `./composeverify-report`):

- `report-<id>.json` — reporte estructurado (`schema_version` `1.0`).
- `report-<id>.txt` — reporte de texto.
- `<id>/schemathesis-junit.xml` — informe JUnit en bruto del motor funcional.

Detalle del formato en [`docs/guia/reportes.md`](docs/guia/reportes.md).

## Configuración

Los valores por defecto y la precedencia (CLI > `composeverify.toml` > defecto) están
documentados en [`docs/guia/configuracion.md`](docs/guia/configuracion.md).

## Limitaciones

Las pruebas derivadas de OpenAPI verifican **lo que el contrato expresa** (códigos de estado, esquemas, tipos de contenido). Una reparación que rompa una regla de negocio no declarada en el contrato **puede no ser detectada**.

Otras limitaciones conocidas: solo se admiten cabeceras HTTP estáticas (sin OAuth2
dinámico), no se soporta estado entre pruebas, y los puertos fijos del Compose no
pueden aislarse del resto del host.

## Documentación

| Documento | Contenido |
|---|---|
| [`docs/README.md`](docs/README.md) | Índice de toda la documentación |
| [`docs/guia/instalacion.md`](docs/guia/instalacion.md) | Requisitos, instalación y `doctor` |
| [`docs/guia/uso-cli.md`](docs/guia/uso-cli.md) | Referencia completa de la CLI |
| [`docs/guia/configuracion.md`](docs/guia/configuracion.md) | `composeverify.toml`, defaults y precedencia |
| [`docs/guia/reportes.md`](docs/guia/reportes.md) | Salida de consola y archivos generados |
| [`docs/guia/problemas.md`](docs/guia/problemas.md) | Diagnóstico de veredictos y errores frecuentes |
| [`docs/desarrollo/arquitectura.md`](docs/desarrollo/arquitectura.md) | Capas, interfaces y tabla de veredicto |
| [`docs/desarrollo/pruebas.md`](docs/desarrollo/pruebas.md) | Estrategia de pruebas y fixtures |
| [`docs/DECISIONS.md`](docs/DECISIONS.md) | Decisiones de diseño y supuestos |
| [`docs/SPIKE.md`](docs/SPIKE.md) | Verificación de las herramientas externas |
| [`docs/referencia/especificacion.md`](docs/referencia/especificacion.md) | Especificación de desarrollo (requisitos) |

## Pruebas

```bash
# Unitarias (sin Docker)
PYTHONPATH=src pytest tests/unit/

# Integración (requiere Docker)
PYTHONPATH=src pytest tests/integration/ -m docker

# Calidad estática
ruff check src tests
mypy src
```

## Licencia

MIT — ver [`LICENSE`](LICENSE).
