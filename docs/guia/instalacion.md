# Instalación

> **Estado:** vigente · **Última revisión:** 2026-12-03

## Requisitos

| Componente | Versión | Para qué | Cómo comprobarlo |
|---|---|---|---|
| Python | ≥ 3.11 | Ejecución de la herramienta | `python --version` |
| Docker | Engine activo | Despliegue del Compose | `docker version` |
| Docker Compose | v2 o superior (comando `docker compose`) | Gestión de contenedores | `docker compose version` |
| Schemathesis | 4.x | Pruebas funcionales derivadas de OpenAPI | `schemathesis --version` |

Docker Compose y Schemathesis son **externos**: se ejecutan como subprocesos, no se
instalan con `pip`. Consulta [`../SPIKE.md`](../SPIKE.md) para los comandos y formatos
exactos verificados en cada versión.

## Instalación desde el código

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

El paquete se instala en modo editable, por lo que los cambios en `src/` se aplican
sin reinstalar. El extra `[dev]` añade `pytest`, `pytest-cov`, `ruff` y `mypy`.

## Comprobación del entorno

La herramienta incluye un subcomando `doctor` que verifica que las dependencias externas
están disponibles:

```bash
composeverify doctor
```

Salida esperada cuando todo está bien:

```text
  ✓ docker encontrado
  ✓ schemathesis encontrado
  ✓ Docker Compose: Docker Compose version v5.7.1
```

`doctor` devuelve `0` si todas las comprobaciones pasan y `1` si falta alguna. Es el
primer paso recomendado si una ejecución termina en `INCONCLUSA`.

## Verificación del código fuente

```bash
ruff check src tests
mypy src
pytest tests/unit/
```

> Estado medido el 2026-12-03: las pruebas unitarias pasan (57), pero `ruff` y
> `mypy --strict` todavía reportan errores. Los detalles están en
> [`../desarrollo/pruebas.md`](../desarrollo/pruebas.md).

Las pruebas de integración requieren Docker real y se ejecutan aparte:

```bash
PYTHONPATH=src pytest tests/integration/ -m docker
```

## Desinstalación

```bash
pip uninstall composeverify
```

La herramienta no deja estado en el sistema: todos los recursos Docker que crea se
destruyen al terminar la ejecución (ver [`problemas.md`](problemas.md) si queda algún
recurso `cv-*` huérfano).
