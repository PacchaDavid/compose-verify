# Uso de la línea de comandos

> **Estado:** vigente · **Última revisión:** 2026-12-03

La herramienta se invoca como `composeverify` (script instalado) o como
`python -m composeverify`.

```text
composeverify [--version] <comando> [opciones]

Comandos:
  verify    Verificar una reparación de Compose
  doctor    Comprueba herramientas externas
```

`--version` imprime la versión instalada y termina.

## `composeverify verify`

Valida un archivo Docker Compose reparado combinando comprobaciones básicas
(estado de contenedores, healthchecks, puertos) con pruebas funcionales derivadas del
contrato OpenAPI.

### Opciones obligatorias

| Opción | Descripción |
|---|---|
| `--compose RUTA` | Archivo Docker Compose a verificar (obligatorio) |
| `--openapi RUTA` | Especificación OpenAPI 3.0.x / 3.1.x de la aplicación (obligatorio) |

### Opciones de la fase funcional

| Opción | Defecto | Descripción |
|---|---|---|
| `--base-url URL` | — | URL base de la API. Tiene prioridad sobre `--service/--service-port` |
| `--service NOMBRE` | — | Servicio del Compose usado para resolver el puerto publicado |
| `--service-port PUERTO` | — | Puerto del contenedor para `--service` |
| `--phase {full,basic}` | `full` | `full` ejecuta ambas fases; `basic` solo las comprobaciones básicas (mecanismo A de la tesis) |
| `--seed ENTERO` | `42` | Semilla de generación; hace la ejecución reproducible |
| `--checks LISTA` | 4 checks *(ver abajo)* | Checks de Schemathesis separados por comas |
| `--phases LISTA` | `examples,coverage,fuzzing` | Fases de Schemathesis separadas por comas |
| `--header NOMBRE:VALOR` | — | Cabecera HTTP estática; se puede repetir |

Checks por defecto: `not_a_server_error`, `status_code_conformance`,
`content_type_conformance`, `response_schema_conformance`.

Fases disponibles en Schemathesis 4.x: `examples`, `coverage`, `fuzzing`, `stateful`.
`stateful` está fuera del alcance de la v1.

### Opciones de control

| Opción | Defecto | Descripción |
|---|---|---|
| `--deploy-timeout SEGUNDOS` | `120` | Tiempo máximo de `docker compose up --wait` |
| `--readiness-timeout SEGUNDOS` | `30` | Espera máxima a que la aplicación responda HTTP |
| `--functional-timeout SEGUNDOS` | `300` | Duración máxima de la fase funcional |
| `--request-timeout SEGUNDOS` | `10` | Timeout por solicitud HTTP de las pruebas |
| `--output-dir RUTA` | `./composeverify-report` | Directorio donde se escriben los reportes |
| `--config RUTA` | `./composeverify.toml` (si existe) | Archivo de configuración TOML |
| `--ci` | `false` | Modo CI: sin color y salida estable |
| `--quiet` | `false` | Imprime solo el veredicto |
| `--verbose` | `false` | Salida detallada |

### Ejemplos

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

# Con configuración por archivo y autenticación estática
composeverify verify \
  --compose docker-compose.yml \
  --openapi openapi.yaml \
  --config composeverify.toml \
  --header "Authorization: Bearer $TOKEN"

# Reproducible: misma semilla, mismo conjunto de operaciones probadas
composeverify verify \
  --compose docker-compose.yml \
  --openapi openapi.yaml \
  --seed 42
```

## Resolución de la URL base

En la fase `full` la herramienta necesita saber dónde está la API. El orden de
precedencia es:

1. `--base-url` explícito.
2. `--service` + `--service-port` → se consulta `docker compose port`.
3. Puerto único publicado por el despliegue → `http://127.0.0.1:<puerto>`.

Si ninguna opción resuelve una URL, el veredicto es `INCONCLUSA` con el mensaje
*"No se puede resolver la URL base"*.

## Códigos de salida

| Código | Significado |
|---|---|
| `0` | `APROBADA` — las comprobaciones básicas y funcionales pasaron |
| `10` | `RECHAZADA_BASICA` — falló el despliegue o las comprobaciones básicas |
| `20` | `RECHAZADA_FUNCIONAL` — pasó lo básico pero falló lo funcional (discrepancia) |
| `30` | `INCONCLUSA` — la herramienta no pudo emitir un juicio (entradas inválidas, error de entorno o interrupción) |
| `2` | Error de uso: argumentos incorrectos o configuración inválida |
| `130` | Interrumpido por el usuario (`Ctrl+C`) |

Los códigos son estables y pensados para que un pipeline de CI reaccione según el
resultado.

## Salida por consola

```text
ComposeVerify 0.1.0 — verificación a1b2c3d4
Compose : docker-compose.yml
OpenAPI : openapi.yaml (3.0.3)

[1/3] Validación de entradas ......... OK
[2/3] Comprobaciones básicas ......... APROBADO  (3/3)
[3/3] Pruebas funcionales (OpenAPI) .. FALLIDO  (2 de 5 operaciones)
      ✗ GET /products  → status_code_conformance

VEREDICTO: RECHAZADA_FUNCIONAL
⚠ Discrepancia: el despliegue pasa las comprobaciones básicas pero falla las funcionales.
Entorno destruido: sí · Entradas sin modificar: sí · Semilla: 42
Reporte: composeverify-report/report-a1b2c3d4.json
```

Con `--quiet` solo se imprime la línea `VEREDICTO: ...`. El detalle de los archivos
generados está en [`reportes.md`](reportes.md).

## Ver también

- [`configuracion.md`](configuracion.md) — el archivo `composeverify.toml`.
- [`reportes.md`](reportes.md) — formatos de salida y archivos generados.
- [`problemas.md`](problemas.md) — qué hacer con cada veredicto.
