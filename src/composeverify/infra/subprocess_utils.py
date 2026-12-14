"""Utilidades para ejecutar subprocesos sin shell=True."""

from __future__ import annotations

import shutil
import subprocess
import time
from pathlib import Path

from composeverify.domain.ports import CommandResult


def run_command(
    cmd: list[str],
    timeout_s: int = 300,
    cwd: Path | None = None,
) -> CommandResult:
    """Ejecuta un comando como subproceso sin shell=True.

    Args:
        cmd: Lista de argumentos del comando.
        timeout_s: Timeout en segundos.
        cwd: Directorio de trabajo.

    Returns:
        CommandResult con la salida del proceso.
    """
    start = time.monotonic()
    timed_out = False
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout_s,
            cwd=cwd,
        )
        duration = time.monotonic() - start
        return CommandResult(
            args=cmd,
            returncode=result.returncode,
            stdout=result.stdout,
            stderr=result.stderr,
            duration_s=round(duration, 2),
            timed_out=False,
        )
    except subprocess.TimeoutExpired:
        duration = time.monotonic() - start
        timed_out = True
        return CommandResult(
            args=cmd,
            returncode=-1,
            stdout="",
            stderr=f"Timeout después de {timeout_s}s",
            duration_s=round(duration, 2),
            timed_out=True,
        )


def find_executable(name: str) -> Path | None:
    """Busca un ejecutable en el PATH."""
    path = shutil.which(name)
    return Path(path) if path else None
