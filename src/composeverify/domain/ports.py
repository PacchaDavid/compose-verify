"""Interfaces (Protocols) — contrato mínimo para adaptadores externos."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class CommandResult:
    """Resultado de un subproceso."""

    args: list[str]
    returncode: int
    stdout: str
    stderr: str
    duration_s: float
    timed_out: bool = False


@dataclass(frozen=True)
class ContainerState:
    """Estado de un contenedor desde `docker compose ps`."""

    name: str
    service: str
    state: str  # "running", "exited", "restarting", "dead", "paused"
    exit_code: int = -1
    ports: list[str] = field(default_factory=list)
    health: str = ""  # "healthy", "unhealthy", "starting", "" (no healthcheck)
    image: str = ""


@dataclass(frozen=True)
class FunctionalRunRequest:
    """Solicitud de ejecución del motor funcional."""

    openapi_path: Path
    base_url: str
    seed: int
    checks: list[str]
    phases: list[str] = field(default_factory=lambda: ["examples", "coverage", "fuzzing"])
    timeout_s: int = 300
    request_timeout_s: int = 10
    headers: dict[str, str] = field(default_factory=dict)
    workdir: Path = Path(".")


@dataclass
class FunctionalRunResult:
    """Resultado de ejecución del motor funcional."""

    status: str  # "APROBADO" | "FALLIDO" | "ERROR_INFRAESTRUCTURA" | "OMITIDO"
    engine_name: str = ""
    engine_version: str = ""
    operations_total: int = 0
    operations_tested: int = 0
    tests: list = field(default_factory=list)
    error: str | None = None
    raw_report_path: Path | None = None


class ComposeRunner(Protocol):
    """Protocolo para ejecutar comandos de Docker Compose."""

    def validate_config(self, compose: Path) -> CommandResult: ...

    def up(self, project: str, compose: Path, timeout_s: int) -> CommandResult: ...

    def ps(self, project: str, compose: Path) -> list[ContainerState]: ...

    def port(self, project: str, compose: Path, service: str, container_port: int) -> int | None: ...

    def down(self, project: str, compose: Path) -> CommandResult: ...


class TcpProbe(Protocol):
    """Protocolo para sondas TCP."""

    def can_connect(self, host: str, port: int, timeout_s: float) -> bool: ...


class FunctionalTestEngine(Protocol):
    """Protocolo para motores de pruebas funcionales."""

    name: str

    def version(self) -> str: ...

    def run(self, request: FunctionalRunRequest) -> FunctionalRunResult: ...
