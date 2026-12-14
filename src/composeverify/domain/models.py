"""Modelos de datos del dominio de ComposeVerify."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from composeverify.domain.enums import CheckType, ResultStatus, Verdict


@dataclass(frozen=True)
class ComposeInput:
    """Entrada: archivo Docker Compose reparado."""

    path: Path
    sha256: str


@dataclass(frozen=True)
class OpenApiInput:
    """Entrada: especificación OpenAPI."""

    path: Path
    sha256: str
    openapi_version: str | None
    is_valid: bool


@dataclass(frozen=True)
class ApiOperation:
    """Operación API extraída del OpenAPI."""

    method: str
    path: str
    operation_id: str | None = None


@dataclass(frozen=True)
class InputValidation:
    """Resultado de validación de entradas."""

    compose: ComposeInput | None = None
    openapi: OpenApiInput | None = None
    operations: list[ApiOperation] = field(default_factory=list)
    valid: bool = True
    reason: str = ""
    file: str = ""


@dataclass
class VerificationConfig:
    """Configuración de una verificación."""

    compose: Path
    openapi: Path
    base_url: str | None = None
    service: str | None = None
    service_port: int | None = None
    phase: str = "full"
    deploy_timeout_s: int = 120
    readiness_timeout_s: int = 30
    functional_timeout_s: int = 300
    request_timeout_s: int = 10
    seed: int = 42
    checks: list[str] = field(
        default_factory=lambda: [
            "not_a_server_error",
            "status_code_conformance",
            "content_type_conformance",
            "response_schema_conformance",
        ]
    )
    phases: list[str] = field(default_factory=lambda: ["examples", "coverage", "fuzzing"])
    headers: dict[str, str] = field(default_factory=dict)
    output_dir: Path = Path("./composeverify-report")
    ci: bool = False
    quiet: bool = False
    verbose: bool = False


@dataclass
class ServiceInfo:
    """Información de un servicio desplegado."""

    name: str
    image: str = ""
    published_ports: list[int] = field(default_factory=list)
    has_healthcheck: bool = False


@dataclass(frozen=True)
class BasicCheck:
    """Resultado de una comprobación básica."""

    type: CheckType
    service: str
    status: ResultStatus
    detail: str


@dataclass(frozen=True)
class FunctionalTest:
    """Resultado de una prueba funcional."""

    operation_id: str | None
    method: str
    path: str
    status: ResultStatus
    check_name: str = ""
    input_used: str = ""
    observed_response: str = ""
    difference: str = ""


@dataclass
class BasicResult:
    """Resultado agregado de la fase básica."""

    status: ResultStatus
    checks: list[BasicCheck] = field(default_factory=list)


@dataclass
class FunctionalResult:
    """Resultado agregado de la fase funcional."""

    status: ResultStatus
    engine_name: str = ""
    engine_version: str = ""
    base_url: str = ""
    operations_total: int = 0
    operations_tested: int = 0
    tests: list[FunctionalTest] = field(default_factory=list)
    error: str | None = None
    raw_report_path: Path | None = None


class DeployOutcome:
    """Resultado del despliegue."""

    OK = "ok"
    INFRA_ERROR = "infra_error"
    REPAIR_FAILURE = "repair_failure"


@dataclass
class DeploymentResult:
    """Resultado de un intento de despliegue."""

    outcome: str  # DeployOutcome.*
    environment: DeploymentEnvironment | None = None
    error: str = ""


@dataclass
class DeploymentEnvironment:
    """Entorno de despliegue creado."""

    project_name: str
    status: str = "created"
    created_at: datetime | None = None
    destroyed_at: datetime | None = None
    services: list[ServiceInfo] = field(default_factory=list)


@dataclass
class VerificationResult:
    """Resultado final de una verificación."""

    verdict: Verdict
    basic_status: ResultStatus
    functional_status: ResultStatus
    discrepancy_detected: bool
    message: str
    exit_code: int = 0


@dataclass
class VerdictDecision:
    """Decisión del evaluador de veredicto."""

    verdict: Verdict
    discrepancy_detected: bool
    message: str
    exit_code: int


@dataclass
class Report:
    """Reporte generado."""

    format_type: str  # "TEXTO" | "JSON"
    generated_at: datetime | None = None
    path: Path | None = None


@dataclass
class Verification:
    """Una verificación completa."""

    id: str
    started_at: datetime
    finished_at: datetime | None = None
    inputs: InputValidation | None = None
    config: VerificationConfig | None = None
    environment: DeploymentEnvironment | None = None
    basic: BasicResult | None = None
    functional: FunctionalResult | None = None
    result: VerificationResult | None = None
    reports: list[Report] = field(default_factory=list)
    inputs_unmodified: bool = True
    destroyed: bool = False
    not_destroyed_warning: bool = False
