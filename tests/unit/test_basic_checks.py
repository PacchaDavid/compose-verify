"""Pruebas unitarias de comprobaciones básicas con dobles (RF-04)."""

from __future__ import annotations

from composeverify.domain.enums import CheckType, ResultStatus
from composeverify.domain.models import BasicCheck, ServiceInfo
from composeverify.domain.ports import ContainerState, TcpProbe
from composeverify.basic_checks import run_basic_checks


class FakeTcpProbe:
    """Doble de TcpProbe para pruebas."""

    def __init__(self, responses: dict[tuple[str, int], bool] | None = None):
        self.responses = responses or {}

    def can_connect(self, host: str, port: int, timeout_s: float = 3.0) -> bool:
        return self.responses.get((host, port), False)


def _make_container(
    service: str = "api",
    state: str = "running",
    exit_code: int = 0,
    ports: list[str] | None = None,
    health: str = "",
) -> ContainerState:
    return ContainerState(
        name=f"cv-test_{service}_1",
        service=service,
        state=state,
        exit_code=exit_code,
        ports=ports or [],
        health=health,
        image="nginx:latest",
    )


def _make_service(
    name: str = "api",
    ports: list[int] | None = None,
    has_healthcheck: bool = False,
) -> ServiceInfo:
    return ServiceInfo(
        name=name,
        image="nginx:latest",
        published_ports=ports or [],
        has_healthcheck=has_healthcheck,
    )


class TestBasicChecksAllPassed:
    """Todas las comprobaciones pasan."""

    def test_all_approved(self):
        containers = [_make_container(health="healthy")]
        services = [_make_service(ports=[3000], has_healthcheck=True)]
        probe = FakeTcpProbe({("127.0.0.1", 3000): True})

        result = run_basic_checks(containers, services, probe)
        assert result.status == ResultStatus.APROBADO


class TestBasicChecksContainerFailed:
    """Contenedor no running."""

    def test_exited_nonzero(self):
        containers = [_make_container(state="exited", exit_code=1)]
        services = [_make_service()]
        probe = FakeTcpProbe()

        result = run_basic_checks(containers, services, probe)
        assert result.status == ResultStatus.FALLIDO

    def test_restarting(self):
        containers = [_make_container(state="restarting")]
        services = [_make_service()]
        probe = FakeTcpProbe()

        result = run_basic_checks(containers, services, probe)
        assert result.status == ResultStatus.FALLIDO


class TestBasicChecksHealthcheck:
    """Healthcheck."""

    def test_healthy(self):
        containers = [_make_container(health="healthy")]
        services = [_make_service(has_healthcheck=True)]
        probe = FakeTcpProbe()

        result = run_basic_checks(containers, services, probe)
        health_checks = [c for c in result.checks if c.type == CheckType.HEALTHCHECK]
        assert health_checks[0].status == ResultStatus.APROBADO

    def test_unhealthy(self):
        containers = [_make_container(health="unhealthy")]
        services = [_make_service(has_healthcheck=True)]
        probe = FakeTcpProbe()

        result = run_basic_checks(containers, services, probe)
        health_checks = [c for c in result.checks if c.type == CheckType.HEALTHCHECK]
        assert health_checks[0].status == ResultStatus.FALLIDO
        assert result.status == ResultStatus.FALLIDO

    def test_no_healthcheck_omitted(self):
        containers = [_make_container(health="")]
        services = [_make_service(has_healthcheck=False)]
        probe = FakeTcpProbe()

        result = run_basic_checks(containers, services, probe)
        health_checks = [c for c in result.checks if c.type == CheckType.HEALTHCHECK]
        assert health_checks[0].status == ResultStatus.OMITIDO


class TestBasicChecksPort:
    """Puerto."""

    def test_port_accessible(self):
        containers = [_make_container()]
        services = [_make_service(ports=[3000])]
        probe = FakeTcpProbe({("127.0.0.1", 3000): True})

        result = run_basic_checks(containers, services, probe)
        port_checks = [c for c in result.checks if c.type == CheckType.PUERTO]
        assert port_checks[0].status == ResultStatus.APROBADO

    def test_port_not_accessible(self):
        containers = [_make_container()]
        services = [_make_service(ports=[3000])]
        probe = FakeTcpProbe({("127.0.0.1", 3000): False})

        result = run_basic_checks(containers, services, probe)
        port_checks = [c for c in result.checks if c.type == CheckType.PUERTO]
        assert port_checks[0].status == ResultStatus.FALLIDO
        assert result.status == ResultStatus.FALLIDO


class TestBasicChecksNoContainers:
    """Sin contenedores → ERROR_INFRAESTRUCTURA."""

    def test_no_containers(self):
        result = run_basic_checks([], [], FakeTcpProbe())
        assert result.status == ResultStatus.ERROR_INFRAESTRUCTURA


class TestBasicChecksExitedZero:
    """Contenido exited con código 0 (tarea puntual)."""

    def test_exited_zero(self):
        containers = [_make_container(state="exited", exit_code=0)]
        services = [_make_service()]
        probe = FakeTcpProbe()

        result = run_basic_checks(containers, services, probe)
        state_checks = [c for c in result.checks if c.type == CheckType.ESTADO_CONTENEDOR]
        assert state_checks[0].status == ResultStatus.APROBADO
