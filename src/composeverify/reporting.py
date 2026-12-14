"""Generador de reportes — consola, JSON y texto (RF-08, RF-12)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from composeverify import __version__
from composeverify.domain.enums import ResultStatus
from composeverify.domain.models import (
    BasicCheck,
    FunctionalTest,
    Report,
    ServiceInfo,
    Verification,
)


def write_reports(verification: Verification, output_dir: Path) -> list[Report]:
    """Escribe los reportes JSON y texto.

    Args:
        verification: Verificación completada.
        output_dir: Directorio de salida.

    Returns:
        Lista de reportes generados.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    reports: list[Report] = []
    now = datetime.now(timezone.utc)

    # JSON
    json_path = output_dir / f"report-{verification.id}.json"
    json_data = _build_json(verification)
    try:
        json_path.write_text(json.dumps(json_data, indent=2, default=str), encoding="utf-8")
        reports.append(Report(format_type="JSON", generated_at=now, path=json_path))
    except OSError as e:
        print(f"Advertencia: no se pudo escribir reporte JSON: {e}")

    # Texto
    txt_path = output_dir / f"report-{verification.id}.txt"
    txt_data = _build_text(verification)
    try:
        txt_path.write_text(txt_data, encoding="utf-8")
        reports.append(Report(format_type="TEXTO", generated_at=now, path=txt_path))
    except OSError as e:
        print(f"Advertencia: no se pudo escribir reporte texto: {e}")

    verification.reports = reports
    return reports


def print_console(verification: Verification, quiet: bool = False) -> None:
    """Imprime el resumen en consola (formato sección 11.2)."""
    if not verification.result:
        return

    result = verification.result
    config = verification.config

    if not quiet:
        print(f"\nComposeVerify {__version__} — verificación {verification.id}")
        if config:
            print(f"Compose : {config.compose}")
            if verification.inputs and verification.inputs.openapi:
                version = verification.inputs.openapi.openapi_version or "?"
                print(f"OpenAPI : {config.openapi} ({version})")
            else:
                print(f"OpenAPI : {config.openapi}")
        print()

        # Fases
        step = 1
        if verification.inputs:
            status = "OK" if verification.inputs.valid else f"FAIL: {verification.inputs.reason}"
            print(f"[{step}/3] Validación de entradas ......... {status}")
            step += 1

        if verification.basic:
            basic = verification.basic
            passed = sum(1 for c in basic.checks if c.status == ResultStatus.APROBADO)
            total = len(basic.checks)
            print(f"[{step}/3] Comprobaciones básicas ......... {basic.status.value}  ({passed}/{total})")
            step += 1

        if verification.functional:
            func = verification.functional
            if func.status == ResultStatus.OMITIDO:
                print(f"[{step}/3] Pruebas funcionales (OpenAPI) .. OMITIDO")
            else:
                failed = [t for t in func.tests if t.status == ResultStatus.FALLIDO]
                total = func.operations_tested
                print(
                    f"[{step}/3] Pruebas funcionales (OpenAPI) .. {func.status.value}  "
                    f"({len(failed)} de {total} operaciones)"
                )
                for t in failed[:10]:
                    detail = t.check_name or t.difference[:50]
                    print(f"      ✗ {t.method} {t.path}  →  {detail}")
            step += 1

        print()

    # Veredicto
    print(f"VEREDICTO: {result.verdict.value}")

    if result.discrepancy_detected:
        print(
            "⚠ Discrepancia: el despliegue pasa las comprobaciones básicas "
            "pero falla las funcionales."
        )

    if not quiet:
        destroyed = "sí" if verification.destroyed else "no"
        unmodified = "sí" if verification.inputs_unmodified else "no"
        seed = verification.config.seed if verification.config else "?"
        print(
            f"Entorno destruido: {destroyed} · Entradas sin modificar: {unmodified} · Semilla: {seed}"
        )
        if verification.reports:
            for r in verification.reports:
                if r.path:
                    print(f"Reporte: {r.path}")


def _build_json(verification: Verification) -> dict:
    """Construye el diccionario JSON del reporte (esquema 11.1)."""
    result = verification.result or None
    config = verification.config or None
    inputs = verification.inputs
    env = verification.environment
    basic = verification.basic
    functional = verification.functional

    # Inputs
    inputs_dict: dict = {}
    if inputs and inputs.compose:
        inputs_dict["compose"] = {
            "path": str(inputs.compose.path),
            "sha256": inputs.compose.sha256,
        }
    if inputs and inputs.openapi:
        inputs_dict["openapi"] = {
            "path": str(inputs.openapi.path),
            "sha256": inputs.openapi.sha256,
            "version": inputs.openapi.openapi_version,
        }
    inputs_dict["unmodified_after_run"] = verification.inputs_unmodified

    # Config
    config_dict: dict = {}
    if config:
        config_dict = {
            "seed": config.seed,
            "deploy_timeout_s": config.deploy_timeout_s,
            "checks": config.checks,
            "headers": list(config.headers.keys()),
            "phase": config.phase,
        }

    # Environment
    env_dict: dict | None = None
    if env:
        services_list = []
        for s in env.services:
            services_list.append(
                {
                    "name": s.name,
                    "image": s.image,
                    "published_ports": s.published_ports,
                    "has_healthcheck": s.has_healthcheck,
                }
            )
        env_dict = {
            "project_name": env.project_name,
            "services": services_list,
            "destroyed": verification.destroyed,
            "not_destroyed_warning": verification.not_destroyed_warning,
        }

    # Basic
    basic_dict: dict = {"status": basic.status.value if basic else "OMITIDO", "checks": []}
    if basic:
        for c in basic.checks:
            basic_dict["checks"].append(
                {
                    "type": c.type.value,
                    "service": c.service,
                    "status": c.status.value,
                    "detail": c.detail,
                }
            )

    # Functional
    func_dict: dict = {
        "status": functional.status.value if functional else "OMITIDO",
        "engine": {"name": "", "version": ""},
        "base_url": "",
        "operations_total": 0,
        "operations_tested": 0,
        "tests": [],
    }
    if functional:
        func_dict["engine"] = {"name": functional.engine_name, "version": functional.engine_version}
        func_dict["base_url"] = functional.base_url
        func_dict["operations_total"] = functional.operations_total
        func_dict["operations_tested"] = functional.operations_tested
        for t in functional.tests:
            func_dict["tests"].append(
                {
                    "operation_id": t.operation_id,
                    "method": t.method,
                    "path": t.path,
                    "status": t.status.value,
                    "check": t.check_name,
                    "input_used": t.input_used,
                    "observed_response": t.observed_response,
                    "difference": t.difference,
                }
            )
        if functional.raw_report_path:
            func_dict["raw_report_path"] = str(functional.raw_report_path)

    # Result
    result_dict: dict = {}
    if result:
        result_dict = {
            "verdict": result.verdict.value,
            "discrepancy_detected": result.discrepancy_detected,
            "message": result.message,
            "exit_code": result.exit_code,
        }

    duration = 0
    if verification.started_at and verification.finished_at:
        duration = (verification.finished_at - verification.started_at).total_seconds()

    return {
        "schema_version": "1.0",
        "tool": {"name": "composeverify", "version": __version__},
        "verification_id": verification.id,
        "phase": config.phase if config else "full",
        "started_at": verification.started_at.isoformat() if verification.started_at else None,
        "finished_at": verification.finished_at.isoformat() if verification.finished_at else None,
        "duration_seconds": round(duration, 1),
        "inputs": inputs_dict,
        "config": config_dict,
        "environment": env_dict,
        "basic": basic_dict,
        "functional": func_dict,
        "result": result_dict,
    }


def _build_text(verification: Verification) -> str:
    """Construye el texto del reporte (formato sección 11.2)."""
    result = verification.result or None
    config = verification.config or None
    basic = verification.basic
    functional = verification.functional

    lines = []
    lines.append(f"ComposeVerify {__version__} — verificación {verification.id}")
    if config:
        lines.append(f"Compose : {config.compose}")
        if verification.inputs and verification.inputs.openapi:
            version = verification.inputs.openapi.openapi_version or "?"
            lines.append(f"OpenAPI : {config.openapi} ({version})")
        else:
            lines.append(f"OpenAPI : {config.openapi}")
    lines.append("")

    if verification.inputs:
        status = "OK" if verification.inputs.valid else f"FAIL: {verification.inputs.reason}"
        lines.append(f"[1/3] Validación de entradas ......... {status}")

    if basic:
        passed = sum(1 for c in basic.checks if c.status == ResultStatus.APROBADO)
        total = len(basic.checks)
        lines.append(f"[2/3] Comprobaciones básicas ......... {basic.status.value}  ({passed}/{total})")

    if functional:
        if functional.status == ResultStatus.OMITIDO:
            lines.append("[3/3] Pruebas funcionales (OpenAPI) .. OMITIDO")
        else:
            failed = [t for t in functional.tests if t.status == ResultStatus.FALLIDO]
            total = functional.operations_tested
            lines.append(
                f"[3/3] Pruebas funcionales (OpenAPI) .. {functional.status.value}  "
                f"({len(failed)} de {total} operaciones)"
            )
            for t in failed[:10]:
                detail = t.check_name or t.difference[:50]
                lines.append(f"      ✗ {t.method} {t.path}  →  {detail}")

    lines.append("")
    if result:
        lines.append(f"VEREDICTO: {result.verdict.value}")
        if result.discrepancy_detected:
            lines.append(
                "⚠ Discrepancia: el despliegue pasa las comprobaciones básicas "
                "pero falla las funcionales."
            )

    destroyed = "sí" if verification.destroyed else "no"
    unmodified = "sí" if verification.inputs_unmodified else "no"
    seed = config.seed if config else "?"
    lines.append(
        f"Entorno destruido: {destroyed} · Entradas sin modificar: {unmodified} · Semilla: {seed}"
    )

    return "\n".join(lines) + "\n"
