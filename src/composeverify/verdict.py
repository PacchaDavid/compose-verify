"""Evaluador de veredicto — función pura basada en la tabla de decisión (sección 12)."""

from __future__ import annotations

from composeverify.domain.enums import ResultStatus, Verdict
from composeverify.domain.models import DeployOutcome, VerdictDecision


def evaluate(
    inputs_valid: bool,
    deploy_outcome: str,
    basic: ResultStatus,
    functional: ResultStatus,
    phase: str,
) -> VerdictDecision:
    """Evalúa el veredicto según la tabla de 9 filas de la sección 12.

    La primera fila que aplica decide.
    """
    # Fila 1: entradas inválidas
    if not inputs_valid:
        return VerdictDecision(
            verdict=Verdict.INCONCLUSA,
            discrepancy_detected=False,
            message="Las entradas no son válidas. Verifique los archivos Compose y OpenAPI.",
            exit_code=30,
        )

    # Fila 2: error de entorno durante despliegue
    if deploy_outcome == DeployOutcome.INFRA_ERROR:
        return VerdictDecision(
            verdict=Verdict.INCONCLUSA,
            discrepancy_detected=False,
            message="Error de entorno durante el despliegue. Verifique Docker y los recursos del host.",
            exit_code=30,
        )

    # Fila 3: fallo de reparación durante despliegue
    if deploy_outcome == DeployOutcome.REPAIR_FAILURE:
        return VerdictDecision(
            verdict=Verdict.RECHAZADA_BASICA,
            discrepancy_detected=False,
            message="El despliegue falló por un problema en la reparación del Compose.",
            exit_code=10,
        )

    # Fila 4: básicas con error de infraestructura
    if basic == ResultStatus.ERROR_INFRAESTRUCTURA:
        return VerdictDecision(
            verdict=Verdict.INCONCLUSA,
            discrepancy_detected=False,
            message="Error de infraestructura durante las comprobaciones básicas.",
            exit_code=30,
        )

    # Fila 5: básicas fallidas
    if basic == ResultStatus.FALLIDO:
        return VerdictDecision(
            verdict=Verdict.RECHAZADA_BASICA,
            discrepancy_detected=False,
            message="Las comprobaciones básicas fallaron. El despliegue no es funcional.",
            exit_code=10,
        )

    # A partir de aquí, básicas = APROBADO
    # Fila 6: básicas aprobadas, funcionales omitidas (phase = basic)
    if functional == ResultStatus.OMITIDO and phase == "basic":
        return VerdictDecision(
            verdict=Verdict.APROBADA,
            discrepancy_detected=False,
            message="Las comprobaciones básicas pasaron. (Solo fase básica; sin verificación funcional.)",
            exit_code=0,
        )

    # Fila 7: básicas aprobadas, funcionales con error de infraestructura
    if functional == ResultStatus.ERROR_INFRAESTRUCTURA:
        return VerdictDecision(
            verdict=Verdict.INCONCLUSA,
            discrepancy_detected=False,
            message="Error de infraestructura durante las pruebas funcionales.",
            exit_code=30,
        )

    # Fila 8: básicas aprobadas, funcionales fallidas → discrepancia
    if functional == ResultStatus.FALLIDO:
        return VerdictDecision(
            verdict=Verdict.RECHAZADA_FUNCIONAL,
            discrepancy_detected=True,
            message="Las comprobaciones básicas pasaron, pero fallaron pruebas funcionales.",
            exit_code=20,
        )

    # Fila 9: básicas y funcionales aprobadas
    if functional == ResultStatus.APROBADO:
        return VerdictDecision(
            verdict=Verdict.APROBADA,
            discrepancy_detected=False,
            message="Las comprobaciones básicas y funcionales pasaron correctamente.",
            exit_code=0,
        )

    # Caso por defecto: funcionales = OMITIDO con phase = full
    # (no debería ocurrir si básicas = APROBADO y phase = full, pero se maneja)
    return VerdictDecision(
        verdict=Verdict.INCONCLUSA,
        discrepancy_detected=False,
        message="Las pruebas funcionales se omitieron sin razón conocida.",
        exit_code=30,
    )
