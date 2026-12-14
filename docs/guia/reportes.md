# Reportes

> **Estado:** vigente · **Última revisión:** 2026-12-03

Cada ejecución genera tres salidas: un resumen en la consola, un archivo JSON y un
archivo de texto.

## 1. Resumen en consola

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

Los tres pasos son: validación de entradas, comprobaciones básicas y pruebas
funcionales. Cuando la fase funcional se omite (`--phase basic` o fallo de las
comprobaciones básicas) la tercera línea muestra `OMITIDO`.

La línea `⚠ Discrepancia` aparece **solo** cuando el veredicto es
`RECHAZADA_FUNCIONAL`: el caso crítico de la tesis (pasa lo básico, falla lo funcional).

Con `--quiet` se imprime únicamente la línea `VEREDICTO: ...`; con `--ci` se desactivan
el color y los caracteres decorativos.

## 2. Archivos generados

Se escriben en `--output-dir` (por defecto `./composeverify-report`):

| Archivo | Contenido |
|---|---|
| `report-<id>.json` | Reporte estructurado, apto para análisis automatizado |
| `report-<id>.txt` | Reporte de texto, equivalente a la salida de consola |

`<id>` es un identificador hexadecimal de 8 caracteres, único por ejecución. Además,
la fase funcional deja dentro de su subcarpeta (`<output_dir>/<id>/`) el informe JUnit
original de Schemathesis (`schemathesis-junit.xml`), que es la evidencia en bruto.

```text
composeverify-report/
├── report-a1b2c3d4.json
├── report-a1b2c3d4.txt
└── a1b2c3d4/
    └── schemathesis-junit.xml
```

## 3. Estructura del JSON

El JSON usa `schema_version: "1.0"`. Sus secciones:

| Clave | Contenido |
|---|---|
| `schema_version` | Versión del formato (`"1.0"`) |
| `tool` | Nombre y versión de la herramienta |
| `verification_id` | Identificador de la ejecución |
| `phase` | Fase ejecutada (`full` o `basic`) |
| `started_at` / `finished_at` | Marcas de tiempo ISO 8601 en UTC |
| `duration_seconds` | Duración total en segundos |
| `inputs` | Rutas y SHA-256 del Compose y del OpenAPI, más `unmodified_after_run` |
| `config` | Semilla, timeout de despliegue, checks, cabeceras usadas y fase |
| `environment` | Nombre del proyecto, servicios, puertos publicados y `destroyed` |
| `basic` | Estado global y comprobaciones (`ESTADO_CONTENEDOR`, `HEALTHCHECK`, `PUERTO`) |
| `functional` | Estado, motor, `base_url`, operaciones y detalle de cada prueba |
| `result` | Veredicto, `discrepancy_detected`, mensaje y código de salida |

Ejemplo recortado:

```json
{
  "schema_version": "1.0",
  "tool": { "name": "composeverify", "version": "0.1.0" },
  "verification_id": "a1b2c3d4",
  "phase": "full",
  "duration_seconds": 42.7,
  "inputs": {
    "compose": { "path": "docker-compose.yml", "sha256": "…" },
    "openapi": { "path": "openapi.yaml", "sha256": "…", "version": "3.0.3" },
    "unmodified_after_run": true
  },
  "basic": {
    "status": "APROBADO",
    "checks": [
      { "type": "ESTADO_CONTENEDOR", "service": "api", "status": "APROBADO", "detail": "running" }
    ]
  },
  "functional": {
    "status": "FALLIDO",
    "engine": { "name": "schemathesis", "version": "schemathesis, version 4.33.4" },
    "base_url": "http://127.0.0.1:3000",
    "operations_total": 5,
    "operations_tested": 5,
    "tests": [
      {
        "operation_id": "listProducts",
        "method": "GET",
        "path": "/products",
        "status": "FALLIDO",
        "check": "status_code_conformance",
        "input_used": "…",
        "observed_response": "…",
        "difference": "Expected 200, got 500"
      }
    ]
  },
  "result": {
    "verdict": "RECHAZADA_FUNCIONAL",
    "discrepancy_detected": true,
    "message": "Las comprobaciones básicas pasaron, pero fallaron pruebas funcionales.",
    "exit_code": 20
  }
}
```

## Interpretación rápida

- `inputs.unmodified_after_run = false` → los archivos de entrada cambiaron durante la
  ejecución; es una anomalía grave (regla de negocio RN-05).
- `environment.destroyed = false` → quedó infraestructura de Docker sin limpiar; consulta
  [`problemas.md`](problemas.md).
- `functional.status = "ERROR_INFRAESTRUCTURA"` → el motor no llegó a probar nada, no es
  un fallo de la aplicación.
- `result.discrepancy_detected = true` → caso crítico de la tesis: el despliegue es
  healthy pero incumple el contrato.

## Códigos de salida

El reporte incluye `result.exit_code`, que coincide con el código que devuelve el
proceso. La tabla completa está en [`uso-cli.md`](uso-cli.md).
