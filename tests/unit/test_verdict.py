"""Pruebas unitarias del evaluador de veredicto — una por cada fila de la tabla (sección 12)."""

import pytest

from composeverify.domain.enums import ResultStatus, Verdict
from composeverify.domain.models import DeployOutcome
from composeverify.verdict import evaluate


class TestVerdictRow1:
    """Fila 1: entradas inválidas → INCONCLUSA."""

    def test_invalid_inputs(self):
        decision = evaluate(
            inputs_valid=False,
            deploy_outcome=DeployOutcome.OK,
            basic=ResultStatus.APROBADO,
            functional=ResultStatus.APROBADO,
            phase="full",
        )
        assert decision.verdict == Verdict.INCONCLUSA
        assert decision.discrepancy_detected is False
        assert decision.exit_code == 30


class TestVerdictRow2:
    """Fila 2: error de entorno durante despliegue → INCONCLUSA."""

    def test_infra_error_deploy(self):
        decision = evaluate(
            inputs_valid=True,
            deploy_outcome=DeployOutcome.INFRA_ERROR,
            basic=ResultStatus.APROBADO,
            functional=ResultStatus.APROBADO,
            phase="full",
        )
        assert decision.verdict == Verdict.INCONCLUSA
        assert decision.discrepancy_detected is False
        assert decision.exit_code == 30


class TestVerdictRow3:
    """Fila 3: fallo de reparación durante despliegue → RECHAZADA_BASICA."""

    def test_repair_failure_deploy(self):
        decision = evaluate(
            inputs_valid=True,
            deploy_outcome=DeployOutcome.REPAIR_FAILURE,
            basic=ResultStatus.APROBADO,
            functional=ResultStatus.APROBADO,
            phase="full",
        )
        assert decision.verdict == Verdict.RECHAZADA_BASICA
        assert decision.discrepancy_detected is False
        assert decision.exit_code == 10


class TestVerdictRow4:
    """Fila 4: básicas con ERROR_INFRAESTRUCTURA → INCONCLUSA."""

    def test_basic_infra_error(self):
        decision = evaluate(
            inputs_valid=True,
            deploy_outcome=DeployOutcome.OK,
            basic=ResultStatus.ERROR_INFRAESTRUCTURA,
            functional=ResultStatus.OMITIDO,
            phase="full",
        )
        assert decision.verdict == Verdict.INCONCLUSA
        assert decision.discrepancy_detected is False
        assert decision.exit_code == 30


class TestVerdictRow5:
    """Fila 5: básicas FALLIDAS → RECHAZADA_BASICA."""

    def test_basic_failed(self):
        decision = evaluate(
            inputs_valid=True,
            deploy_outcome=DeployOutcome.OK,
            basic=ResultStatus.FALLIDO,
            functional=ResultStatus.OMITIDO,
            phase="full",
        )
        assert decision.verdict == Verdict.RECHAZADA_BASICA
        assert decision.discrepancy_detected is False
        assert decision.exit_code == 10


class TestVerdictRow6:
    """Fila 6: básicas APROBADAS, funcionales OMITIDAS, phase=basic → APROBADA."""

    def test_basic_only_approved(self):
        decision = evaluate(
            inputs_valid=True,
            deploy_outcome=DeployOutcome.OK,
            basic=ResultStatus.APROBADO,
            functional=ResultStatus.OMITIDO,
            phase="basic",
        )
        assert decision.verdict == Verdict.APROBADA
        assert decision.discrepancy_detected is False
        assert decision.exit_code == 0


class TestVerdictRow7:
    """Fila 7: básicas APROBADAS, funcionales ERROR_INFRAESTRUCTURA → INCONCLUSA."""

    def test_functional_infra_error(self):
        decision = evaluate(
            inputs_valid=True,
            deploy_outcome=DeployOutcome.OK,
            basic=ResultStatus.APROBADO,
            functional=ResultStatus.ERROR_INFRAESTRUCTURA,
            phase="full",
        )
        assert decision.verdict == Verdict.INCONCLUSA
        assert decision.discrepancy_detected is False
        assert decision.exit_code == 30


class TestVerdictRow8:
    """Fila 8: básicas APROBADAS, funcionales FALLIDAS → RECHAZADA_FUNCIONAL con discrepancia."""

    def test_functional_failed_discrepancy(self):
        decision = evaluate(
            inputs_valid=True,
            deploy_outcome=DeployOutcome.OK,
            basic=ResultStatus.APROBADO,
            functional=ResultStatus.FALLIDO,
            phase="full",
        )
        assert decision.verdict == Verdict.RECHAZADA_FUNCIONAL
        assert decision.discrepancy_detected is True
        assert decision.exit_code == 20


class TestVerdictRow9:
    """Fila 9: básicas y funcionales APROBADAS → APROBADA."""

    def test_all_approved(self):
        decision = evaluate(
            inputs_valid=True,
            deploy_outcome=DeployOutcome.OK,
            basic=ResultStatus.APROBADO,
            functional=ResultStatus.APROBADO,
            phase="full",
        )
        assert decision.verdict == Verdict.APROBADA
        assert decision.discrepancy_detected is False
        assert decision.exit_code == 0
