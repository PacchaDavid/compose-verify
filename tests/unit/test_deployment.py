"""Pruebas unitarias del gestor de despliegue con dobles (RF-03, RF-09)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Protocol

import pytest

from composeverify.domain.models import DeployOutcome
from composeverify.domain.ports import CommandResult, ContainerState
from composeverify.deployment import (
    _is_infra_error,
    generate_project_name,
    INFRA_ERROR_PATTERNS,
)


class FakeComposeRunner(Protocol):
    """Doble para pruebas de deployment."""
    pass


class TestProjectName:
    """Nombre de proyecto cv-<8 hex>."""

    def test_format(self):
        name = generate_project_name()
        assert name.startswith("cv-")
        assert len(name) == 11  # cv- + 8 hex
        assert re.match(r"^cv-[0-9a-f]{8}$", name)

    def test_uniqueness(self):
        names = {generate_project_name() for _ in range(100)}
        assert len(names) == 100


class TestInfraErrorClassification:
    """Clasificación de fallos de up (D-03)."""

    def test_docker_daemon_error(self):
        assert _is_infra_error("Cannot connect to the Docker daemon")

    def test_port_already_allocated(self):
        assert _is_infra_error("port is already allocated")

    def test_address_already_in_use(self):
        assert _is_infra_error("address already in use")

    def test_io_timeout(self):
        assert _is_infra_error("i/o timeout")

    def test_no_such_host(self):
        assert _is_infra_error("no such host")

    def test_tls_handshake_timeout(self):
        assert _is_infra_error("TLS handshake timeout")

    def test_toomanyrequests(self):
        assert _is_infra_error("toomanyrequests: API limit exceeded")

    def test_repair_failure_not_infra(self):
        assert not _is_infra_error("service 'api' exited with code 1")

    def test_empty_stderr(self):
        assert not _is_infra_error("")

    def test_case_insensitive(self):
        assert _is_infra_error("CANNOT CONNECT TO THE DOCKER DAEMON")


class TestContainerStateParsing:
    """Parser de ps --format json."""

    def test_container_state_fields(self):
        c = ContainerState(
            name="cv-abc123_api_1",
            service="api",
            state="running",
            exit_code=0,
            ports=["3000"],
            health="healthy",
            image="nginx:latest",
        )
        assert c.state == "running"
        assert c.ports == ["3000"]
        assert c.health == "healthy"


class TestCommandResult:
    """CommandResult dataclass."""

    def test_command_result_fields(self):
        r = CommandResult(
            args=["docker", "compose", "up"],
            returncode=0,
            stdout="ok",
            stderr="",
            duration_s=5.2,
            timed_out=False,
        )
        assert r.returncode == 0
        assert r.timed_out is False
        assert r.duration_s == 5.2
