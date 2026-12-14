# Spike — Verificación de herramientas externas

> **Estado:** histórico · **Última revisión:** 2026-12-03
> **Fecha del spike:** 15 de noviembre de 2026
>
> Registro de la comprobación *en vivo* de las herramientas externas (Hito 0). No se
> actualiza con cada cambio de versión: refleja la versión verificada en su fecha.
> Para el comportamiento actual de la herramienta ver
> [`guia/uso-cli.md`](guia/uso-cli.md) y [`desarrollo/arquitectura.md`](desarrollo/arquitectura.md).

## 1. Schemathesis v4

### Versión instalada

```
schemathesis, version 4.33.4
```

### Comando base verificado

```bash
schemathesis run <openapi_path> [OPTIONS]
```

### Flags confirmados (resuelve marcadores `(verificar)`)

| Flag | Descripción | Valores posibles |
|---|---|---|
| `--url URL` | URL base de la API | cualquier URL válida |
| `--seed INTEGER` | Semilla para reproducibilidad | entero |
| `--checks LISTA` | Checks a ejecutar | `not_a_server_error`, `status_code_conformance`, `content_type_conformance`, `response_headers_conformance`, `response_schema_conformance`, `negative_data_rejection`, `positive_data_acceptance`, `missing_required_header`, `unsupported_method`, `allow_header_conformance`, `use_after_free`, `ensure_resource_availability`, `ignored_auth` |
| `--exclude-checks LISTA` | Checks a excluir | mismos que arriba |
| `--phases LISTA` | Fases de prueba | `examples`, `coverage`, `fuzzing`, `stateful` |
| `--report FORMAT` | Formato de reporte | `junit`, `vcr`, `har`, `ndjson`, `json`, `wfc`, `pytest`, `allure`, `html` |
| `--report-dir DIRECTORY` | Directorio de reportes | defecto: `schemathesis-report` |
| `--report-junit-path FILENAME` | Ruta personalizada JUnit | cualquier path |
| `--header NAME:VALUE` | Cabecera HTTP personalizada | repetible |
| `--max-time SECONDS` | Tiempo máximo total | x>=1 |
| `--request-timeout FLOAT` | Timeout por solicitud | rango de float |
| `--workers N` | Número de workers | auto, 1-64 |

### Diferencias con la especificación

| Especificación dice | Realidad Schemathesis 4.33.4 | Decisión |
|---|---|---|
| `--generation-seed` | `--seed` | Usar `--seed` |
| `--phases` defecto no especificado | `examples,coverage,fuzzing` | Mantener como defecto en la spec |
| `--report junit` | `--report junit` | Coincide |
| `--report-dir` | `--report-dir` | Coincide |
| `--report-junit-path` | `--report-junit-path` | Coincide |

### Checks seleccionados por defecto

La especificación propone: `not_a_server_error, status_code_conformance, content_type_conformance, response_schema_conformance`.

Todos estos checks existen en Schemathesis 4.33.4. Se mantienen como defecto.

### Nota sobre `--generation-seed` vs `--seed`

La especificación menciona `--generation-seed`, pero Schemathesis 4.33.4 usa `--seed`. Se documenta esta discrepancia y se usa `--seed` en el código.

---

## 2. Docker Compose v2

### Versión instalada

```
Docker Compose version 5.7.1
```

### Comandos confirmados

| Acción | Comando verificado | Notas |
|---|---|---|
| Validar | `docker compose -f <compose> config --quiet` | Sale 0 si válido, ≠0 si inválido |
| Levantar | `docker compose -p <proj> -f <compose> --project-directory <dir> up -d --wait --wait-timeout <s>` | `--wait` espera healthchecks, `--wait-timeout` limita la espera |
| Estado | `docker compose -p <proj> -f <compose> ps -a --format json` | Acepta `json` como formato |
| Puerto | `docker compose -p <proj> -f <compose> port <servicio> <puerto>` | Soporta `--protocol tcp\|udp` |
| Destruir | `docker compose -p <proj> -f <compose> down -v --remove-orphans` | `-v` elimina volúmenes, `--remove-orphans` limpia contenedores huérfanos |

### Formato de `ps --format json`

La salida de `ps --format json` puede ser:
- Un arreglo JSON (`[...]`) en versiones recientes
- Líneas JSON individuales (una por contenedor) en versiones anteriores

El parser debe aceptar ambos formatos.

### Flags confirmados

| Flag | Descripción |
|---|---|
| `--wait` | Espera a que los servicios estén disponibles (healthchecks) |
| `--wait-timeout int` | Duración máxima en segundos para `--wait` |
| `--format json` | Salida JSON para `ps` |
| `-v` / `--volumes` | Elimina volúmenes en `down` |
| `--remove-orphans` | Elimina contenedores huérfanos en `down` |

---

## 3. Conclusiones

Todos los marcadores `(verificar)` de la especificación se resuelven:

1. ✅ Flags de Schemathesis: `--seed`, `--checks`, `--phases`, `--report`, `--report-junit-path`, `--header`
2. ✅ Checks disponibles: los 4 checks por defecto existen
3. ✅ Phases disponibles: `examples`, `coverage`, `fuzzing`, `stateful`
4. ✅ Docker Compose: `up --wait --wait-timeout`, `ps --format json`, `port`, `down -v --remove-orphans`
5. ✅ Versiones: Schemathesis 4.33.4, Docker Compose 5.7.1
