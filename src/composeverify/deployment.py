"""Gestor de despliegue — orquesta Docker Compose (RF-03, RF-09, RN-03)."""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

from composeverify.domain.models import (
    DeployOutcome,
    DeploymentEnvironment,
    DeploymentResult,
    ServiceInfo,
)
from composeverify.domain.ports import ComposeRunner, ContainerState
from composeverify.infra.compose_cli import ComposeCliRunner


# Patrones de error de entorno (D-03)
INFRA_ERROR_PATTERNS = [
    r"cannot connect to the docker daemon",
    r"port is already allocated",
    r"address already in use",
    r"i/o timeout",
    r"no such host",
    r"tls handshake timeout",
    r"toomanyrequests",
]


def _is_infra_error(stderr: str) -> bool:
    """Clasifica si un stderr indica error de entorno vs. reparación."""
    stderr_lower = stderr.lower()
    for pattern in INFRA_ERROR_PATTERNS:
        if re.search(pattern, stderr_lower):
            return True
    return False


def generate_project_name() -> str:
    """Genera un nombre de proyecto único: cv-<8 hex>."""
    return "cv-" + uuid.uuid4().hex[:8]


def create_runner(project: str, compose: Path) -> ComposeCliRunner:
    """Crea un ComposeCliRunner para el proyecto."""
    return ComposeCliRunner(project=project, compose=compose)


def deploy(
    compose: Path,
    timeout_s: int = 120,
) -> DeploymentResult:
    """Levanta el despliegue en un entorno aislado.

    Args:
        compose: Ruta al archivo Compose.
        timeout_s: Timeout para `up --wait`.

    Returns:
        DeploymentResult con el outcome y el entorno si fue exitoso.
    """
    project = generate_project_name()
    runner = create_runner(project, compose)

    # Levanta el despliegue
    result = runner.up(timeout_s=timeout_s)

    if result.returncode != 0:
        # Clasifica el fallo
        if result.timed_out or _is_infra_error(result.stderr):
            outcome = DeployOutcome.INFRA_ERROR
        else:
            outcome = DeployOutcome.REPAIR_FAILURE

        # Intenta limpiar incluso si up falló
        runner.down()

        return DeploymentResult(
            outcome=outcome,
            error=result.stderr[:4000],
        )

    # Obtiene los servicios
    containers = runner.ps()
    services = _containers_to_services(containers)

    env = DeploymentEnvironment(
        project_name=project,
        status="running",
        created_at=datetime.now(timezone.utc),
        services=services,
    )

    # Guarda el runner en el entorno para poder hacer down después
    env._runner = runner  # type: ignore[attr-defined]

    return DeploymentResult(
        outcome=DeployOutcome.OK,
        environment=env,
    )


def destroy(environment: DeploymentEnvironment) -> bool:
    """Destruye el entorno de despliegue.

    Returns:
        True si se destruyó correctamente, False si falló.
    """
    runner = getattr(environment, "_runner", None)
    if runner is None:
        return False

    result = runner.down()
    if result.returncode == 0:
        environment.status = "destroyed"
        environment.destroyed_at = datetime.now(timezone.utc)
        return True

    # Reintenta una vez
    result = runner.down()
    if result.returncode == 0:
        environment.status = "destroyed"
        environment.destroyed_at = datetime.now(timezone.utc)
        return True

    return False


def _containers_to_services(containers: list[ContainerState]) -> list[ServiceInfo]:
    """Convierte ContainerState a ServiceInfo."""
    services: list[ServiceInfo] = []
    seen = set()
    for c in containers:
        if c.service not in seen:
            seen.add(c.service)
            ports = []
            for p in c.ports:
                try:
                    ports.append(int(p))
                except (ValueError, TypeError):
                    pass
            services.append(
                ServiceInfo(
                    name=c.service,
                    image=c.image,
                    published_ports=ports,
                    has_healthcheck=bool(c.health),
                )
            )
    return services
