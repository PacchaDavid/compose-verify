# Diagnóstico y problemas frecuentes

> **Estado:** vigente · **Última revisión:** 2026-12-03

## Qué significa cada veredicto

| Veredicto | Código | Significado | Qué hacer |
|---|---|---|---|
| `APROBADA` | `0` | Las comprobaciones básicas y funcionales pasaron | Nada |
| `RECHAZADA_BASICA` | `10` | El despliegue falló o un contenedor no está sano | Revisar el Compose reparado y los logs de Docker |
| `RECHAZADA_FUNCIONAL` | `20` | Pasa lo básico pero falla el contrato OpenAPI | Revisar la discrepancia concreta en el reporte JSON |
| `INCONCLUSA` | `30` | La herramienta no pudo juzgar la reparación | Revisar la causa (tabla siguiente) y reintentar |

`INCONCLUSA` **no** significa que la reparación sea correcta ni incorrecta: significa que
ComposeVerify no tuvo suficiente información para decidir. Es una decisión deliberada
para no emitir falsos positivos (ver [`../DECISIONS.md`](../DECISIONS.md), D-01 y D-02).

## Causas de `INCONCLUSA`

| Causa | Mensaje del reporte | Solución |
|---|---|---|
| Archivo inexistente | `El archivo Compose no existe.` / `El archivo OpenAPI no existe.` | Corregir la ruta |
| YAML inválido | `YAML inválido: …` | Corregir la sintaxis del Compose |
| Sin servicios | `No hay servicios definidos en el archivo Compose` | Añadir la clave `services` |
| Compose que no valida | `docker compose config falló: …` | Ejecutar `docker compose config` para ver el error |
| Swagger 2.0 | `Swagger 2.0 no es soportado.` | Convertir a OpenAPI 3.0.x o 3.1.x |
| OpenAPI inválido | `OpenAPI inválido: …` | Corregir el contrato; se valida con `openapi-spec-validator` |
| Sin operaciones | `No hay operaciones definidas en 'paths'.` | Declarar al menos un endpoint |
| Docker no disponible | `cannot connect to the docker daemon` | Arrancar Docker; ver más abajo |
| Puerto ocupado | `port is already allocated` / `address already in use` | Liberar el puerto o usar `--base-url` |
| Error de despliegue | `Error de entorno: …` | Revisar el mensaje; si es del host, es entorno |
| URL no resoluble | `No se puede resolver la URL base.` | Indicar `--base-url` o `--service/--service-port` |
| La app no responde | `La aplicación no responde en … después de …s.` | Aumentar `--readiness-timeout` o revisar la app |
| Motor no disponible | `No se generó JUnit. stderr: …` | Instalar Schemathesis 4.x; comprobar con `composeverify doctor` |
| Interrupción | `Interrumpido por el usuario` | Reintentar; la limpieza se ejecuta igualmente |

## Errores de Docker Compose

La herramienta clasifica el fallo de `docker compose up` en dos categorías comparando
el `stderr` con una lista de patrones (decisión D-03):

**Error de entorno** → `INCONCLUSA`:

```text
cannot connect to the docker daemon
port is already allocated
address already in use
i/o timeout
no such host
tls handshake timeout
toomanyrequests
```

**Cualquier otro fallo** → `RECHAZADA_BASICA`: se atribuye a la reparación del Compose.

La clasificación es heurística. Si un fallo del host no encaja en los patrones, se
reportará como fallo de la reparación; en ese caso revisa el `stderr` completo que se
incluye en el reporte JSON.

## Errores frecuentes de Schemathesis

| Síntoma | Causa | Solución |
|---|---|---|
| `unrecognized arguments: --generation-seed` | Flag inexistente en v4 | La herramienta usa `--seed`; en la CLI es `--seed` |
| `No se generó JUnit` | El motor terminó antes de escribir el informe | Revisar `stderr` en el reporte JSON y ejecutar `schemathesis run --help` |
| `No se probó ninguna operación` | El contrato no expone operaciones alcanzables | Revisar `paths` del OpenAPI y la URL base |
| Falsos positivos en `status_code_conformance` | El contrato declara códigos que la app no implementa | Ajustar el contrato o los `--checks`; decisión D-04 |

## Quedan contenedores o redes `cv-*`

Cada ejecución usa un nombre de proyecto único `cv-<8 hex>` y ejecuta
`docker compose down -v --remove-orphans` en un bloque `finally`, incluso si la
ejecución falla o se interrumpe. Si queda algo:

```bash
docker ps -a --filter "name=cv-"
docker volume ls --filter "name=cv-"
docker network ls --filter "name=cv-"

# limpieza manual
docker compose -p cv-<id> -f <compose> down -v --remove-orphans
```

## Los archivos de entrada no se pueden modificar

ComposeVerify nunca modifica los archivos que recibe: calcula su SHA-256 antes y
después de la ejecución y lo registra en `inputs.unmodified_after_run` (regla RN-05).
Si aparece `false`, algún proceso externo los alteró; no es un fallo de la herramienta.

## Diagnóstico general

1. `composeverify doctor` — comprueba Docker, Docker Compose y Schemathesis.
2. Ejecuta con `--verbose` para más detalle.
3. Mira el reporte JSON: `inputs`, `environment`, `basic`, `functional` y `result`.
4. Revisa el JUnit en bruto: `<output_dir>/<id>/schemathesis-junit.xml`.
5. Si el veredicto no cuadra con la realidad, consulta
   [`../DECISIONS.md`](../DECISIONS.md): la clasificación por patrones y los valores por
   defecto son decisiones documentadas y ajustables.

## Ver también

- [`uso-cli.md`](uso-cli.md) — referencia de flags y códigos de salida.
- [`reportes.md`](reportes.md) — qué contiene cada archivo generado.
