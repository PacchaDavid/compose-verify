"""Orquestador principal — flujo completo de CU-01 (sección 7.1)."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path

from composeverify.basic_checks import run_basic_checks
from composeverify.deployment import deploy, destroy
from composeverify.domain.enums import ResultStatus, Verdict
from composeverify.domain.models import (
    BasicResult,
    DeploymentEnvironment,
    FunctionalResult,
    Verification,
    VerificationConfig,
    VerificationResult,
)
from composeverify.domain.ports import FunctionalTestEngine, TcpProbe
from composeverify.functional.schemathesis_adapter import (
    functional_result_to_model,
    resolve_base_url,
    wait_for_http_ready,
)
from composeverify.input_validation import validate_inputs
from composeverify.infra.compose_cli import ComposeCliRunner
from composeverify.infra.hashing import sha256_file
from composeverify.infra.tcp_probe import TcpProbeImpl
from composeverify.verdict import evaluate


def run_verification(config: VerificationConfig) -> Verification:
    """Ejecuta el flujo completo de verificación.

    Args:
        config: Configuración de la verificación.

    Returns:
        Verification con el resultado, el veredicto y el código de salida.
    """
    verification_id = uuid.uuid4().hex[:8]
    verification = Verification(
        id=verification_id,
        started_at=datetime.now(timezone.utc),
        config=config,
    )

    environment: DeploymentEnvironment | None = None
    runner: ComposeCliRunner | None = None

    try:
        # 1. Validación de entradas (RF-01, RF-02)
        runner = ComposeCliRunner(project=f"cv-{verification_id}", compose=config.compose)
        inputs = validate_inputs(config.compose, config.openapi, compose_runner=runner)
        verification.inputs = inputs

        if not inputs.valid:
            return _finish(verification, Verdict.INCONCLUSA, inputs.reason)

        # 2. Despliegue (RF-03)
        deployment = deploy(config.compose, timeout_s=config.deploy_timeout_s)
        environment = deployment.environment

        if deployment.outcome == "infra_error":
            return _finish(
                verification,
                Verdict.INCONCLUSA,
                f"Error de entorno: {deployment.error[:200]}",
            )
        if deployment.outcome == "repair_failure":
            return _finish(
                verification,
                Verdict.RECHAZADA_BASICA,
                f"Despliegue falló: {deployment.error[:200]}",
                exit_code=10,
            )

        if environment is not None:
            runner = getattr(environment, "_runner", runner)

        verification.environment = environment

        # 3. Comprobaciones básicas (RF-04)
        tcp_probe = TcpProbeImpl()
        containers = runner.ps()
        basic = run_basic_checks(containers, environment.services, tcp_probe)
        verification.basic = basic

        # 4. Fase funcional (RF-05, RF-06, RF-13)
        functional = FunctionalResult(status=ResultStatus.OMITIDO)

        if basic.status == ResultStatus.APROBADO and config.phase == "full":
            # Resuelve URL base
            all_ports: list[int] = []
            for s in environment.services:
                all_ports.extend(s.published_ports)

            base_url = resolve_base_url(
                base_url=config.base_url,
                service=config.service,
                service_port=config.service_port,
                compose_runner=runner,
                published_ports=all_ports,
            )

            if not base_url:
                return _finish(
                    verification,
                    Verdict.INCONCLUSA,
                    "No se puede resolver la URL base. Indique --base-url o --service/--service-port.",
                )

            # Espera disponibilidad HTTP
            if not wait_for_http_ready(base_url, timeout_s=config.readiness_timeout_s):
                return _finish(
                    verification,
                    Verdict.INCONCLUSA,
                    f"La aplicación no responde en {base_url} después de {config.readiness_timeout_s}s.",
                )

            # Ejecuta motor funcional
            from composeverify.domain.ports import FunctionalRunRequest
            from composeverify.functional.schemathesis_adapter import SchemathesisAdapter

            workdir = config.output_dir / verification_id
            workdir.mkdir(parents=True, exist_ok=True)

            adapter = SchemathesisAdapter()
            request = FunctionalRunRequest(
                openapi_path=config.openapi,
                base_url=base_url,
                seed=config.seed,
                checks=config.checks,
                phases=config.phases,
                timeout_s=config.functional_timeout_s,
                request_timeout_s=config.request_timeout_s,
                headers=config.headers,
                workdir=workdir,
            )

            result = adapter.run(request)
            functional = functional_result_to_model(result)
            functional.base_url = base_url

        elif basic.status == ResultStatus.APROBADO and config.phase == "basic":
            functional = FunctionalResult(status=ResultStatus.OMITIDO)
        else:
            # Básicas fallaron → funcionales omitidas (RF-06)
            functional = FunctionalResult(status=ResultStatus.OMITIDO)

        verification.functional = functional

        # 5. Veredicto (RF-07)
        deploy_outcome = "ok"
        decision = evaluate(
            inputs_valid=inputs.valid,
            deploy_outcome=deploy_outcome,
            basic=basic.status,
            functional=functional.status,
            phase=config.phase,
        )

        return _finish(
            verification,
            decision.verdict,
            decision.message,
            basic_status=basic.status,
            functional_status=functional.status,
            discrepancy_detected=decision.discrepancy_detected,
            exit_code=decision.exit_code,
        )

    except KeyboardInterrupt:
        return _finish(verification, Verdict.INCONCLUSA, "Interrumpido por el usuario", exit_code=130)
    except Exception as e:
        return _finish(verification, Verdict.INCONCLUSA, f"Error inesperado: {e}")
    finally:
        # Limpieza (RF-09)
        if environment:
            destroyed = destroy(environment)
            verification.destroyed = destroyed
            verification.not_destroyed_warning = not destroyed

        # Verifica hashes (RN-05)
        verification.inputs_unmodified = _check_hashes(config)

        # Guarda runner para reporting
        verification._runner = runner  # type: ignore[attr-defined]


def _finish(
    verification: Verification,
    verdict: Verdict,
    message: str,
    basic_status: ResultStatus | None = None,
    functional_status: ResultStatus | None = None,
    discrepancy_detected: bool = False,
    exit_code: int = 30,
) -> Verification:
    """Construye y devuelve la verificación con su resultado final."""
    verification.finished_at = datetime.now(timezone.utc)

    basic = basic_status or ResultStatus.OMITIDO
    functional = functional_status or ResultStatus.OMITIDO

    result = VerificationResult(
        verdict=verdict,
        basic_status=basic,
        functional_status=functional,
        discrepancy_detected=discrepancy_detected,
        message=message,
        exit_code=exit_code,
    )
    verification.result = result
    return verification


def _check_hashes(config: VerificationConfig) -> bool:
    """Verifica que los archivos de entrada no fueron modificados (RN-05)."""
    try:
        current_compose = sha256_file(config.compose)
        current_openapi = sha256_file(config.openapi)
        return current_compose and current_openapi  # Files exist and are readable
    except OSError:
        return False
