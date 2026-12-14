"""Adaptador de Schemathesis — invoca el motor como subproceso CLI (RF-05)."""

from __future__ import annotations

import sys
import time
from pathlib import Path

import requests

from composeverify.domain.enums import ResultStatus
from composeverify.domain.models import FunctionalResult
from composeverify.domain.ports import (
    ComposeRunner,
    FunctionalRunRequest,
    FunctionalRunResult,
    FunctionalTestEngine,
)
from composeverify.functional.junit_parser import parse_junit
from composeverify.infra.subprocess_utils import find_executable, run_command


class SchemathesisAdapter:
    """Adaptador que invoca Schemathesis como subproceso CLI."""

    name = "schemathesis"

    def __init__(self, executable: Path | None = None):
        self._executable = executable

    def version(self) -> str:
        """Obtiene la versión de Schemathesis."""
        cmd = self._build_cmd(["--version"])
        result = run_command(cmd, timeout_s=10)
        if result.returncode == 0:
            return result.stdout.strip()
        return "unknown"

    def run(self, request: FunctionalRunRequest) -> FunctionalRunResult:
        """Ejecuta Schemathesis contra la API especificada."""
        cmd = self._build_cmd([
            "run",
            str(request.openapi_path),
            "--url", request.base_url,
            "--seed", str(request.seed),
            "--checks", ",".join(request.checks),
            "--phases", ",".join(request.phases),
            "--report", "junit",
            "--report-dir", str(request.workdir),
            "--report-junit-path", str(request.workdir / "schemathesis-junit.xml"),
            "--max-time", str(request.timeout_s),
            "--request-timeout", str(request.request_timeout_s),
        ])

        # Añade cabeceras
        for key, value in request.headers.items():
            cmd.extend(["--header", f"{key}: {value}"])

        result = run_command(cmd, timeout_s=request.timeout_s + 30)

        junit_path = request.workdir / "schemathesis-junit.xml"

        # Parsea JUnit
        if junit_path.is_file():
            tests = parse_junit(junit_path)
        else:
            # No JUnit → error de infraestructura
            return FunctionalRunResult(
                status="ERROR_INFRAESTRUCTURA",
                engine_name=self.name,
                engine_version=self.version(),
                error=f"No se generó JUnit. stderr: {result.stderr[:1000]}",
            )

        if not tests:
            return FunctionalRunResult(
                status="ERROR_INFRAESTRUCTURA",
                engine_name=self.name,
                engine_version=self.version(),
                error="No se probó ninguna operación",
                raw_report_path=junit_path if junit_path.is_file() else None,
            )

        has_failure = any(t.status == ResultStatus.FALLIDO for t in tests)
        status = "FALLIDO" if has_failure else "APROBADO"

        return FunctionalRunResult(
            status=status,
            engine_name=self.name,
            engine_version=self.version(),
            operations_total=len(tests),
            operations_tested=len(tests),
            tests=tests,
            raw_report_path=junit_path if junit_path.is_file() else None,
        )

    def _build_cmd(self, args: list[str]) -> list[str]:
        """Construye el comando completo."""
        exe = self._find_executable()
        return [str(exe)] + args

    def _find_executable(self) -> Path:
        """Busca el ejecutable de Schemathesis."""
        if self._executable and self._executable.is_file():
            return self._executable

        # Busca en PATH
        for name in ("schemathesis", "st"):
            path = find_executable(name)
            if path:
                return path

        # Busca en el directorio del intérprete actual
        exe_dir = Path(sys.executable).parent
        for name in ("schemathesis", "st"):
            candidate = exe_dir / name
            if candidate.is_file():
                return candidate

        return Path("schemathesis")


def resolve_base_url(
    base_url: str | None,
    service: str | None,
    service_port: int | None,
    compose_runner: ComposeRunner | None,
    published_ports: list[int],
) -> str | None:
    """Resuelve la URL base según la prioridad (sección 9.5).

    1. --base-url explícita
    2. --service/--service-port → docker compose port
    3. Puerto único publicado
    """
    # 1. URL explícita
    if base_url:
        return base_url

    # 2. Service/port
    if service and service_port and compose_runner:
        port = compose_runner.port(service=service, container_port=service_port)
        if port:
            return f"http://127.0.0.1:{port}"

    # 3. Puerto único
    if len(published_ports) == 1:
        return f"http://127.0.0.1:{published_ports[0]}"

    return None


def wait_for_http_ready(
    base_url: str,
    timeout_s: int = 30,
    interval_s: float = 1.0,
) -> bool:
    """Espera a que la URL responda HTTP.

    Cualquier respuesta HTTP (incluso 404/500) cuenta como "responde".

    Args:
        base_url: URL base a verificar.
        timeout_s: Tiempo máximo de espera.
        interval_s: Intervalo entre reintentos.

    Returns:
        True si la URL respondió antes del timeout.
    """
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            requests.get(base_url, timeout=3)
            return True
        except (requests.RequestException, OSError):
            time.sleep(interval_s)
    return False


def functional_result_to_model(result: FunctionalRunResult) -> FunctionalResult:
    """Convierte FunctionalRunResult del adaptador a FunctionalResult del modelo."""
    from composeverify.domain.enums import ResultStatus as RS

    status_map = {
        "APROBADO": RS.APROBADO,
        "FALLIDO": RS.FALLIDO,
        "ERROR_INFRAESTRUCTURA": RS.ERROR_INFRAESTRUCTURA,
        "OMITIDO": RS.OMITIDO,
    }

    return FunctionalResult(
        status=status_map.get(result.status, RS.ERROR_INFRAESTRUCTURA),
        engine_name=result.engine_name,
        engine_version=result.engine_version,
        operations_total=result.operations_total,
        operations_tested=result.operations_tested,
        tests=result.tests if isinstance(result.tests, list) else [],
        error=result.error,
        raw_report_path=result.raw_report_path,
    )
