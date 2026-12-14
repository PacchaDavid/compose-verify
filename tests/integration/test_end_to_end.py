"""Pruebas de integración con Docker real (marcador `docker`)."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent.parent / "fixtures"


def _run_composeverify(compose: Path, openapi: Path, extra_args: list[str] | None = None) -> tuple[int, dict]:
    """Ejecuta composeverify y devuelve (exit_code, report_json)."""
    with tempfile.TemporaryDirectory() as tmpdir:
        cmd = [
            "python", "-m", "composeverify",
            "verify",
            "--compose", str(compose),
            "--openapi", str(openapi),
            "--base-url", "http://127.0.0.1:3000",
            "--output-dir", tmpdir,
            "--deploy-timeout", "60",
            "--readiness-timeout", "15",
            "--functional-timeout", "60",
        ]
        if extra_args:
            cmd.extend(extra_args)

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=180, cwd=str(Path(__file__).parent.parent.parent))

        # Lee reporte JSON
        report_path = Path(tmpdir) / "report-*.json"
        reports = list(Path(tmpdir).glob("report-*.json"))
        report_data = {}
        if reports:
            report_data = json.loads(reports[0].read_text())

        return result.returncode, report_data


def _check_cleanup(project_prefix: str = "cv-") -> None:
    """Verifica que no quedan contenedores del proyecto."""
    result = subprocess.run(
        ["docker", "ps", "-a", "--format", "{{.Names}}"],
        capture_output=True, text=True, timeout=10,
    )
    for line in result.stdout.splitlines():
        assert not line.startswith(project_prefix), f"Contenedor residual: {line}"


@pytest.mark.docker
class TestIntegrationOk:
    """Fixture ok/ → APROBADA, código 0."""

    def test_ok_fixture(self):
        compose = FIXTURES / "ok" / "docker-compose.yml"
        openapi = FIXTURES / "apps" / "testapp" / "openapi.yaml"
        code, report = _run_composeverify(compose, openapi)
        assert code == 0, f"Esperado 0, obtenido {code}. Reporte: {report}"
        assert report.get("result", {}).get("verdict") == "APROBADA"
        _check_cleanup()


@pytest.mark.docker
class TestIntegrationBasicFail:
    """Fixture basic_fail/ → RECHAZADA_BASICA, código 10."""

    def test_basic_fail_fixture(self):
        compose = FIXTURES / "basic_fail" / "docker-compose.yml"
        openapi = FIXTURES / "apps" / "testapp" / "openapi.yaml"
        code, report = _run_composeverify(compose, openapi)
        assert code == 10, f"Esperado 10, obtenido {code}. Reporte: {report}"
        assert report.get("result", {}).get("verdict") == "RECHAZADA_BASICA"
        _check_cleanup()


@pytest.mark.docker
class TestIntegrationDiscrepancy:
    """Fixture discrepancy/ → RECHAZADA_FUNCIONAL, código 20."""

    def test_discrepancy_full(self):
        compose = FIXTURES / "discrepancy" / "docker-compose.yml"
        openapi = FIXTURES / "apps" / "testapp" / "openapi.yaml"
        code, report = _run_composeverify(compose, openapi)
        assert code == 20, f"Esperado 20, obtenido {code}. Reporte: {report}"
        assert report.get("result", {}).get("verdict") == "RECHAZADA_FUNCIONAL"
        assert report.get("result", {}).get("discrepancy_detected") is True
        _check_cleanup()

    def test_discrepancy_basic_phase(self):
        """Con --phase basic → APROBADA."""
        compose = FIXTURES / "discrepancy" / "docker-compose.yml"
        openapi = FIXTURES / "apps" / "testapp" / "openapi.yaml"
        code, report = _run_composeverify(compose, openapi, extra_args=["--phase", "basic"])
        assert code == 0, f"Esperado 0, obtenido {code}. Reporte: {report}"
        assert report.get("result", {}).get("verdict") == "APROBADA"
        _check_cleanup()


@pytest.mark.docker
class TestIntegrationBadOpenAPI:
    """Fixture bad_openapi/ → INCONCLUSA, código 30."""

    def test_bad_openapi(self):
        compose = FIXTURES / "bad_openapi" / "docker-compose.yml"
        openapi = FIXTURES / "bad_openapi" / "openapi.yaml"
        code, report = _run_composeverify(compose, openapi)
        assert code == 30, f"Esperado 30, obtenido {code}. Reporte: {report}"
        assert report.get("result", {}).get("verdict") == "INCONCLUSA"
        _check_cleanup()
