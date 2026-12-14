"""Validación de entradas — Compose y OpenAPI (RF-02, RN-06)."""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from composeverify.domain.models import (
    ApiOperation,
    ComposeInput,
    InputValidation,
    OpenApiInput,
)
from composeverify.domain.ports import CommandResult, ComposeRunner
from composeverify.infra.hashing import sha256_file


def _parse_compose(path: Path) -> InputValidation | None:
    """Valida el archivo Compose: YAML válido, clave services no vacía."""
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        return InputValidation(valid=False, reason=f"No se puede leer: {e}", file=str(path))

    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as e:
        return InputValidation(valid=False, reason=f"YAML inválido: {e}", file=str(path))

    if not isinstance(data, dict):
        return InputValidation(
            valid=False, reason="El archivo Compose no es un mapa YAML", file=str(path)
        )

    services = data.get("services")
    if not services or not isinstance(services, dict):
        return InputValidation(
            valid=False, reason="No hay servicios definidos en el archivo Compose", file=str(path)
        )

    return None  # OK


def _parse_openapi(path: Path) -> tuple[InputValidation | None, str | None, list[ApiOperation]]:
    """Valida el archivo OpenAPI: parseo, versión 3.0/3.1, al menos una operación."""
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        return (
            InputValidation(valid=False, reason=f"No se puede leer: {e}", file=str(path)),
            None,
            [],
        )

    # Parsea JSON o YAML
    data = None
    try:
        data = json.loads(text)
    except (json.JSONDecodeError, ValueError):
        pass

    if data is None:
        try:
            data = yaml.safe_load(text)
        except yaml.YAMLError as e:
            return (
                InputValidation(
                    valid=False, reason=f"YAML/JSON inválido: {e}", file=str(path)
                ),
                None,
                [],
            )

    if not isinstance(data, dict):
        return (
            InputValidation(
                valid=False, reason="El archivo OpenAPI no es un objeto", file=str(path)
            ),
            None,
            [],
        )

    # Verifica Swagger 2.0
    if data.get("swagger") and not data.get("openapi"):
        return (
            InputValidation(
                valid=False,
                reason="Swagger 2.0 no es soportado. Convierta a OpenAPI 3.0.x o 3.1.x.",
                file=str(path),
            ),
            None,
            [],
        )

    # Verifica versión OpenAPI
    version = data.get("openapi")
    if not version:
        return (
            InputValidation(
                valid=False,
                reason="No se encontró la clave 'openapi' en el archivo.",
                file=str(path),
            ),
            None,
            [],
        )

    version_str = str(version)
    if not (version_str.startswith("3.0") or version_str.startswith("3.1")):
        return (
            InputValidation(
                valid=False,
                reason=f"OpenAPI {version_str} no es soportado. Use 3.0.x o 3.1.x.",
                file=str(path),
            ),
            None,
            [],
        )

    # Extrae operaciones
    operations = _extract_operations(data)
    if not operations:
        return (
            InputValidation(
                valid=False,
                reason="No hay operaciones definidas en 'paths'.",
                file=str(path),
            ),
            version_str,
            [],
        )

    return None, version_str, operations


def _extract_operations(data: dict) -> list[ApiOperation]:
    """Extrae la lista de operaciones API del OpenAPI."""
    operations: list[ApiOperation] = []
    paths = data.get("paths", {})
    if not isinstance(paths, dict):
        return operations

    http_methods = {"get", "post", "put", "delete", "patch", "options", "head", "trace"}
    for path_item_path, path_item in paths.items():
        if not isinstance(path_item, dict):
            continue
        for method in http_methods:
            if method in path_item:
                op = path_item[method]
                if isinstance(op, dict):
                    op_id = op.get("operationId")
                    operations.append(
                        ApiOperation(
                            method=method.upper(),
                            path=str(path_item_path),
                            operation_id=str(op_id) if op_id else None,
                        )
                    )
    return operations


def validate_inputs(
    compose_path: Path,
    openapi_path: Path,
    compose_runner: ComposeRunner | None = None,
) -> InputValidation:
    """Valida ambos archivos de entrada.

    Retorna InputValidation con valid=True si ambos son válidos,
    o valid=False con la razón del primer error encontrado.
    """
    # 1. Existencia
    if not compose_path.is_file():
        return InputValidation(
            valid=False, reason="El archivo Compose no existe.", file=str(compose_path)
        )

    if not openapi_path.is_file():
        return InputValidation(
            valid=False, reason="El archivo OpenAPI no existe.", file=str(openapi_path)
        )

    # 2. Compose: YAML y services
    error = _parse_compose(compose_path)
    if error:
        return error

    # 3. Compose: docker compose config --quiet
    if compose_runner:
        result = compose_runner.validate_config(compose_path)
        if result.returncode != 0:
            stderr_excerpt = (result.stderr[:4000]).strip()
            return InputValidation(
                valid=False,
                reason=f"docker compose config falló: {stderr_excerpt}",
                file=str(compose_path),
            )

    # 4. OpenAPI: parseo y versión
    openapi_error, version, operations = _parse_openapi(openapi_path)
    if openapi_error:
        return openapi_error

    # 5. OpenAPI: validación con openapi-spec-validator
    try:
        from openapi_spec_validator import validate
        from openapi_spec_validator.readers import read_from_filename

        result = read_from_filename(str(openapi_path))
        # read_from_filename returns (spec, uri) tuple in newer versions
        if isinstance(result, tuple):
            spec = result[0]
        else:
            spec = result
        validate(spec)
    except Exception as e:
        return InputValidation(
            valid=False, reason=f"OpenAPI inválido: {e}", file=str(openapi_path)
        )

    # 6. Hashes
    compose_sha = sha256_file(compose_path)
    openapi_sha = sha256_file(openapi_path)

    return InputValidation(
        valid=True,
        compose=ComposeInput(path=compose_path, sha256=compose_sha),
        openapi=OpenApiInput(
            path=openapi_path, sha256=openapi_sha, openapi_version=version, is_valid=True
        ),
        operations=operations,
    )
