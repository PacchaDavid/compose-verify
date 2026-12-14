"""Implementación de ComposeRunner usando Docker Compose CLI."""

from __future__ import annotations

import json
import re
from pathlib import Path

from composeverify.domain.ports import CommandResult, ContainerState
from composeverify.infra.subprocess_utils import run_command


class ComposeCliRunner:
    """Implementación real de ComposeRunner usando `docker compose`."""

    def __init__(self, project: str, compose: Path):
        self.project = project
        self.compose = compose
        self.project_dir = compose.parent

    def _base_args(self) -> list[str]:
        """Argumentos base para todos los comandos."""
        return ["docker", "compose", "-p", self.project, "-f", str(self.compose)]

    def validate_config(self, compose: Path | None = None) -> CommandResult:
        """Valida el archivo Compose con `docker compose config --quiet`."""
        cmd = self._base_args() + ["config", "--quiet"]
        return run_command(cmd, timeout_s=30, cwd=self.project_dir)

    def up(self, project: str | None = None, compose: Path | None = None, timeout_s: int = 120) -> CommandResult:
        """Levanta el despliegue con `docker compose up -d --wait`."""
        cmd = self._base_args() + [
            "--project-directory", str(self.project_dir),
            "up", "-d", "--wait", "--wait-timeout", str(timeout_s),
        ]
        return run_command(cmd, timeout_s=timeout_s + 30, cwd=self.project_dir)

    def ps(self, project: str | None = None, compose: Path | None = None) -> list[ContainerState]:
        """Obtiene el estado de los contenedores con `docker compose ps -a --format json`."""
        cmd = self._base_args() + ["ps", "-a", "--format", "json"]
        result = run_command(cmd, timeout_s=30, cwd=self.project_dir)

        if result.returncode != 0:
            return []

        return self._parse_ps_output(result.stdout)

    def _parse_ps_output(self, output: str) -> list[ContainerState]:
        """Parsea la salida JSON de `docker compose ps`.

        Acepta tanto un arreglo JSON como líneas JSON individuales.
        """
        containers: list[ContainerState] = []
        output = output.strip()
        if not output:
            return containers

        # Intenta como arreglo JSON
        try:
            data = json.loads(output)
            if isinstance(data, list):
                for item in data:
                    if (c := self._parse_container(item)):
                        containers.append(c)
                return containers
        except (json.JSONDecodeError, ValueError):
            pass

        # Intenta como líneas JSON individuales
        for line in output.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                item = json.loads(line)
                if (c := self._parse_container(item)):
                    containers.append(c)
            except (json.JSONDecodeError, ValueError):
                continue

        return containers

    def _parse_container(self, data: dict) -> ContainerState | None:
        """Extrae ContainerState de un objeto JSON de ps."""
        if not isinstance(data, dict):
            return None

        # Docker compose ps --format json puede tener diferentes estructuras
        name = data.get("Name", "")
        service = data.get("Service", "")
        state = data.get("State", "").lower()
        exit_code_str = data.get("ExitCode", "0")
        try:
            exit_code = int(exit_code_str)
        except (ValueError, TypeError):
            exit_code = -1

        # Puertos publicados
        ports: list[str] = []
        published_ports_raw = data.get("Publishers", [])
        if isinstance(published_ports_raw, list):
            for p in published_ports_raw:
                if isinstance(p, dict):
                    host_port = p.get("PublishedPort", p.get("HostPort", ""))
                    if host_port:
                        ports.append(str(host_port))

        # Health
        health = data.get("Health", "")

        # Image
        image = data.get("Image", "")

        return ContainerState(
            name=name,
            service=service,
            state=state,
            exit_code=exit_code,
            ports=ports,
            health=health,
            image=image,
        )

    def port(
        self,
        project: str | None = None,
        compose: Path | None = None,
        service: str | None = None,
        container_port: int | None = None,
    ) -> int | None:
        """Resuelve el puerto publicado para un servicio."""
        if service is None or container_port is None:
            return None

        cmd = self._base_args() + ["port", service, str(container_port)]
        result = run_command(cmd, timeout_s=15, cwd=self.project_dir)

        if result.returncode != 0:
            return None

        output = result.stdout.strip()
        # Formato: 0.0.0.0:3000 o 127.0.0.1:3000
        match = re.search(r":(\d+)$", output)
        if match:
            return int(match.group(1))
        return None

    def down(self, project: str | None = None, compose: Path | None = None) -> CommandResult:
        """Destruye el entorno con `docker compose down -v --remove-orphans`."""
        cmd = self._base_args() + ["down", "-v", "--remove-orphans"]
        return run_command(cmd, timeout_s=60, cwd=self.project_dir)
