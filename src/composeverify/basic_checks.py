"""Comprobaciones básicas post-despliegue (RF-04)."""

from __future__ import annotations

from composeverify.domain.enums import CheckType, ResultStatus
from composeverify.domain.models import BasicCheck, BasicResult, ServiceInfo
from composeverify.domain.ports import ContainerState, TcpProbe


def run_basic_checks(
    containers: list[ContainerState],
    services: list[ServiceInfo],
    tcp_probe: TcpProbe,
) -> BasicResult:
    """Ejecuta las comprobaciones básicas para cada servicio.

    Args:
        containers: Lista de contenedores desde `docker compose ps`.
        services: Lista de servicios del entorno.
        tcp_probe: Sonda TCP para verificar puertos.

    Returns:
        BasicResult con el estado global y las comprobaciones individuales.
    """
    if not containers:
        return BasicResult(
            status=ResultStatus.ERROR_INFRAESTRUCTURA,
            checks=[],
        )

    checks: list[BasicCheck] = []

    # Agrupa contenedores por servicio
    service_containers: dict[str, list[ContainerState]] = {}
    for c in containers:
        service_containers.setdefault(c.service, []).append(c)

    has_running = False
    for service in services:
        service_containers_list = service_containers.get(service.name, [])

        # ESTADO_CONTENEDOR
        state_check = _check_container_state(service_containers_list)
        checks.append(state_check)
        if state_check.status == ResultStatus.APROBADO:
            has_running = True

        # HEALTHCHECK
        health_check = _check_health(service_containers_list)
        checks.append(health_check)

        # PUERTO
        for port in service.published_ports:
            port_check = _check_port(service.name, port, tcp_probe)
            checks.append(port_check)

    # Si ningún servicio está running, es FALLIDO
    if not has_running:
        return BasicResult(
            status=ResultStatus.FALLIDO,
            checks=checks,
        )

    # Si algún check falló, es FALLIDO
    if any(c.status == ResultStatus.FALLIDO for c in checks):
        return BasicResult(
            status=ResultStatus.FALLIDO,
            checks=checks,
        )

    return BasicResult(
        status=ResultStatus.APROBADO,
        checks=checks,
    )


def _check_container_state(containers: list[ContainerState]) -> BasicCheck:
    """Verifica el estado de los contenedores de un servicio."""
    if not containers:
        return BasicCheck(
            type=CheckType.ESTADO_CONTENEDOR,
            service="",
            status=ResultStatus.FALLIDO,
            detail="No hay contenedores",
        )

    for c in containers:
        if c.state == "running":
            return BasicCheck(
                type=CheckType.ESTADO_CONTENEDOR,
                service=c.service,
                status=ResultStatus.APROBADO,
                detail="running",
            )
        elif c.state == "exited" and c.exit_code == 0:
            return BasicCheck(
                type=CheckType.ESTADO_CONTENEDOR,
                service=c.service,
                status=ResultStatus.APROBADO,
                detail="exited (0) - tarea completada",
            )
        elif c.state == "exited":
            return BasicCheck(
                type=CheckType.ESTADO_CONTENEDOR,
                service=c.service,
                status=ResultStatus.FALLIDO,
                detail=f"exited ({c.exit_code})",
            )
        else:
            return BasicCheck(
                type=CheckType.ESTADO_CONTENEDOR,
                service=c.service,
                status=ResultStatus.FALLIDO,
                detail=c.state,
            )

    return BasicCheck(
        type=CheckType.ESTADO_CONTENEDOR,
        service=containers[0].service if containers else "",
        status=ResultStatus.FALLIDO,
        detail="sin estado",
    )


def _check_health(containers: list[ContainerState]) -> BasicCheck:
    """Verifica el healthcheck de un servicio."""
    if not containers:
        return BasicCheck(
            type=CheckType.HEALTHCHECK,
            service="",
            status=ResultStatus.OMITIDO,
            detail="No hay contenedores",
        )

    service = containers[0].service
    for c in containers:
        if c.health:
            # El servicio tiene healthcheck
            if c.health == "healthy":
                return BasicCheck(
                    type=CheckType.HEALTHCHECK,
                    service=service,
                    status=ResultStatus.APROBADO,
                    detail="healthy",
                )
            elif c.health == "unhealthy":
                return BasicCheck(
                    type=CheckType.HEALTHCHECK,
                    service=service,
                    status=ResultStatus.FALLIDO,
                    detail="unhealthy",
                )
            else:
                # "starting" después de --wait es fallo
                return BasicCheck(
                    type=CheckType.HEALTHCHECK,
                    service=service,
                    status=ResultStatus.FALLIDO,
                    detail=c.health,
                )

    # No tiene healthcheck definido
    return BasicCheck(
        type=CheckType.HEALTHCHECK,
        service=service,
        status=ResultStatus.OMITIDO,
        detail="Sin healthcheck definido",
    )


def _check_port(service: str, port: int, tcp_probe: TcpProbe) -> BasicCheck:
    """Verifica la conectividad TCP a un puerto publicado."""
    connected = tcp_probe.can_connect("127.0.0.1", port, timeout_s=3.0)
    if connected:
        return BasicCheck(
            type=CheckType.PUERTO,
            service=service,
            status=ResultStatus.APROBADO,
            detail=f"Puerto {port} accesible",
        )
    else:
        return BasicCheck(
            type=CheckType.PUERTO,
            service=service,
            status=ResultStatus.FALLIDO,
            detail=f"Puerto {port} no accesible",
        )
