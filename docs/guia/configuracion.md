# Configuración

> **Estado:** vigente · **Última revisión:** 2026-12-03

ComposeVerify se configura con tres fuentes, en este orden de prioridad:

```text
defecto  <  archivo composeverify.toml  <  opciones de la CLI
```

Si una opción aparece en varias fuentes, **gana la más específica**: primero la CLI,
después el archivo y, si no está en ninguno, el valor por defecto.

## El archivo `composeverify.toml`

Si no se indica `--config`, la herramienta busca `./composeverify.toml` en el directorio
de trabajo actual. Si no existe, se usan los valores por defecto.

```toml
# URL base de la API (tiene prioridad sobre service/service_port)
base_url = "http://127.0.0.1:3000"

# Servicio y puerto del contenedor, usados si no se indica base_url
service = "api"
service_port = 8000

# "full" (básica + funcional) o "basic" (solo básica)
phase = "full"

# Tiempos en segundos
deploy_timeout_s = 120
readiness_timeout_s = 30
functional_timeout_s = 300
request_timeout_s = 10

# Semilla de generación: la misma semilla prueba las mismas operaciones
seed = 42

# Checks de Schemathesis
checks = [
    "not_a_server_error",
    "status_code_conformance",
    "content_type_conformance",
    "response_schema_conformance",
]

# Fases de Schemathesis
phases = ["examples", "coverage", "fuzzing"]

# Cabeceras HTTP estáticas (sin OAuth2 dinámico)
[headers]
Authorization = "Bearer mi-token"

# Directorio de salida de los reportes
output_dir = "./composeverify-report"

# Modo CI, salida mínima y detalle
ci = false
quiet = false
verbose = false
```

## Valores por defecto

| Clave | Defecto | Equivalente en la CLI |
|---|---|---|
| `base_url` | `null` | `--base-url` |
| `service` | `null` | `--service` |
| `service_port` | `null` | `--service-port` |
| `phase` | `full` | `--phase` |
| `deploy_timeout_s` | `120` | `--deploy-timeout` |
| `readiness_timeout_s` | `30` | `--readiness-timeout` |
| `functional_timeout_s` | `300` | `--functional-timeout` |
| `request_timeout_s` | `10` | `--request-timeout` |
| `seed` | `42` | `--seed` |
| `checks` | 4 checks *(ver arriba)* | `--checks` |
| `phases` | `examples,coverage,fuzzing` | `--phases` |
| `headers` | `{}` | `--header` (repetible) |
| `output_dir` | `./composeverify-report` | `--output-dir` |
| `ci` | `false` | `--ci` |
| `quiet` | `false` | `--quiet` |
| `verbose` | `false` | `--verbose` |

`compose` y `openapi` **no** se configuran por archivo: siempre son argumentos
obligatorios de la CLI.

## Correspondencia de nombres

Los guiones se traducen a guiones bajos al leer el TOML: la clave `deploy_timeout_s`
corresponde a `--deploy-timeout`. Las claves desconocidas del archivo se ignoran.

## Cabeceras HTTP

Solo se admiten cabeceras estáticas, escritas como `NOMBRE: VALOR` en la CLI y como
tabla `[headers]` en el TOML. No hay soporte de OAuth2 dinámico ni de secuencias de
autenticación: es una limitación conocida y documentada (ver
[`../DECISIONS.md`](../DECISIONS.md), decisión D-07).

## Validación

Al construir la configuración se validan los rangos:

- `phase` debe ser `full` o `basic`.
- Todos los timeouts deben ser mayores que `0`.
- `seed` debe ser un entero.

Si algo no cumple, la herramienta termina con **código de salida `2`** y el mensaje
`Error de configuración: ...` en la salida de error estándar, sin desplegar nada.

## Ejemplo de uso típico

```bash
# El repositorio de trabajo define la configuración por defecto
composeverify verify --compose docker-compose.yml --openapi openapi.yaml

# Un fichero de configuración concreto para una ejecución de CI
composeverify verify \
  --compose docker-compose.yml \
  --openapi openapi.yaml \
  --config ci/composeverify.toml \
  --output-dir artifacts/composeverify
```
