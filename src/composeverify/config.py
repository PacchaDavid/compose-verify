"""Gestor de configuración — precedencia CLI > archivo > defecto (RF-11)."""

from __future__ import annotations

import tomllib
from pathlib import Path

from composeverify.domain.models import VerificationConfig


def load_config_file(path: Path) -> dict[str, object]:
    """Carga un archivo composeverify.toml y devuelve un diccionario."""
    if not path.is_file():
        return {}
    with open(path, "rb") as f:
        return tomllib.load(f)


def _toml_to_snake(key: str) -> str:
    """Convierte guiones a guiones bajos para mapear CLI → TOML."""
    return key.replace("-", "_")


def build_config(
    compose: Path,
    openapi: Path,
    cli_args: dict[str, object] | None = None,
    config_file: Path | None = None,
) -> VerificationConfig:
    """Construye VerificationConfig con precedencia: CLI > archivo > defecto.

    Args:
        compose: Ruta al archivo Compose.
        openapi: Ruta al archivo OpenAPI.
        cli_args: Diccionario de argumentos CLI (solo los proporcionados).
        config_file: Ruta al archivo composeverify.toml.
    """
    # Carga archivo de configuración
    file_config: dict[str, object] = {}
    if config_file is not None:
        file_config = load_config_file(config_file)
    elif (default_toml := Path("./composeverify.toml")).is_file():
        file_config = load_config_file(default_toml)

    # Valores por defecto
    defaults = {
        "base_url": None,
        "service": None,
        "service_port": None,
        "phase": "full",
        "deploy_timeout_s": 120,
        "readiness_timeout_s": 30,
        "functional_timeout_s": 300,
        "request_timeout_s": 10,
        "seed": 42,
        "checks": [
            "not_a_server_error",
            "status_code_conformance",
            "content_type_conformance",
            "response_schema_conformance",
        ],
        "phases": ["examples", "coverage", "fuzzing"],
        "headers": {},
        "output_dir": Path("./composeverify-report"),
        "ci": False,
        "quiet": False,
        "verbose": False,
    }

    # Mapeo de claves TOML a snake_case
    toml_headers: dict[str, str] = {}
    if "headers" in file_config and isinstance(file_config["headers"], dict):
        toml_headers = {k: str(v) for k, v in file_config["headers"].items()}

    # Fusiona: defecto < archivo < CLI
    merged = dict(defaults)

    # Aplica archivo de configuración
    for key, value in file_config.items():
        snake_key = _toml_to_snake(key)
        if snake_key in merged:
            if snake_key == "headers" and isinstance(value, dict):
                merged[snake_key] = {k: str(v) for k, v in value.items()}
            else:
                merged[snake_key] = value

    # Aplica CLI (precedencia máxima)
    if cli_args:
        for key, value in cli_args.items():
            if value is not None and key in merged:
                merged[key] = value

    # Valida
    phase = str(merged.get("phase", "full"))
    if phase not in ("full", "basic"):
        raise ValueError(f"phase debe ser 'full' o 'basic', no '{phase}'")

    deploy_timeout = int(merged.get("deploy_timeout_s", 120))
    if deploy_timeout <= 0:
        raise ValueError("deploy_timeout_s debe ser mayor que 0")

    readiness_timeout = int(merged.get("readiness_timeout_s", 30))
    if readiness_timeout <= 0:
        raise ValueError("readiness_timeout_s debe ser mayor que 0")

    functional_timeout = int(merged.get("functional_timeout_s", 300))
    if functional_timeout <= 0:
        raise ValueError("functional_timeout_s debe ser mayor que 0")

    request_timeout = int(merged.get("request_timeout_s", 10))
    if request_timeout <= 0:
        raise ValueError("request_timeout_s debe ser mayor que 0")

    seed = int(merged.get("seed", 42))

    output_dir = merged.get("output_dir", Path("./composeverify-report"))
    if isinstance(output_dir, str):
        output_dir = Path(output_dir)

    headers = merged.get("headers", {})
    if isinstance(headers, dict):
        headers = {str(k): str(v) for k, v in headers.items()}
    else:
        headers = {}

    checks = merged.get("checks", defaults["checks"])
    if isinstance(checks, str):
        checks = [c.strip() for c in checks.split(",")]

    phases = merged.get("phases", defaults["phases"])
    if isinstance(phases, str):
        phases = [p.strip() for p in phases.split(",")]

    return VerificationConfig(
        compose=compose,
        openapi=openapi,
        base_url=str(merged.get("base_url")) or None,
        service=str(merged.get("service")) or None,
        service_port=int(merged["service_port"]) if merged.get("service_port") else None,
        phase=phase,
        deploy_timeout_s=deploy_timeout,
        readiness_timeout_s=readiness_timeout,
        functional_timeout_s=functional_timeout,
        request_timeout_s=request_timeout,
        seed=seed,
        checks=checks,
        phases=phases,
        headers=headers,
        output_dir=output_dir,
        ci=bool(merged.get("ci", False)),
        quiet=bool(merged.get("quiet", False)),
        verbose=bool(merged.get("verbose", False)),
    )
