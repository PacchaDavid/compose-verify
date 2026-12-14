"""Enumeraciones del dominio de ComposeVerify."""

from enum import Enum


class Verdict(Enum):
    """Veredicto final de una verificación."""

    APROBADA = "APROBADA"
    RECHAZADA_BASICA = "RECHAZADA_BASICA"
    RECHAZADA_FUNCIONAL = "RECHAZADA_FUNCIONAL"
    INCONCLUSA = "INCONCLUSA"


class ResultStatus(Enum):
    """Estado de un resultado de comprobación o prueba."""

    APROBADO = "APROBADO"
    FALLIDO = "FALLIDO"
    OMITIDO = "OMITIDO"
    ERROR_INFRAESTRUCTURA = "ERROR_INFRAESTRUCTURA"


class CheckType(Enum):
    """Tipo de comprobación básica."""

    ESTADO_CONTENEDOR = "ESTADO_CONTENEDOR"
    HEALTHCHECK = "HEALTHCHECK"
    PUERTO = "PUERTO"


class ReportFormat(Enum):
    """Formato de reporte."""

    TEXTO = "TEXTO"
    JSON = "JSON"
