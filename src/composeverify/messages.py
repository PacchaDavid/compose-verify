"""Catálogo de mensajes en español con causa y sugerencia (RNF-05)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Message:
    """Mensaje al usuario con causa y sugerencia."""

    cause: str
    suggestion: str


# Mensajes de validación de entradas
MSG_COMPOSE_NOT_FOUND = Message(
    cause="El archivo Compose no existe o no se puede leer.",
    suggestion="Verifique que la ruta sea correcta y que el archivo sea accesible.",
)

MSG_COMPOSE_INVALID_YAML = Message(
    cause="El archivo Compose no es un YAML válido.",
    suggestion="Verifique la sintaxis del archivo YAML.",
)

MSG_COMPOSE_NO_SERVICES = Message(
    cause="El archivo Compose no contiene la clave 'services' o está vacía.",
    suggestion="Asegúrese de que el archivo defina al menos un servicio.",
)

MSG_COMPOSE_INVALID_CONFIG = Message(
    cause="El archivo Compose no pasa la validación de Docker Compose.",
    suggestion="Ejecute 'docker compose config' para ver el error detallado.",
)

MSG_OPENAPI_NOT_FOUND = Message(
    cause="El archivo OpenAPI no existe o no se puede leer.",
    suggestion="Verifique que la ruta sea correcta y que el archivo sea accesible.",
)

MSG_OPENAPI_INVALID = Message(
    cause="El archivo OpenAPI no es válido.",
    suggestion="Verifique que el archivo cumpla con OpenAPI 3.0.x o 3.1.x.",
)

MSG_SWAGGER_2_REJECTED = Message(
    cause="El archivo es Swagger 2.0, que no es soportado.",
    suggestion="Convierta la especificación a OpenAPI 3.0.x o 3.1.x.",
)

MSG_OPENAPI_NO_OPERATIONS = Message(
    cause="El archivo OpenAPI no declara ninguna operación en 'paths'.",
    suggestion="Asegúrese de que la especificación defina al menos un endpoint.",
)

# Mensajes de despliegue
MSG_DOCKER_NOT_FOUND = Message(
    cause="Docker no está instalado o no está en el PATH.",
    suggestion="Instale Docker y verifique que 'docker' esté disponible en el PATH.",
)

MSG_DEPLOY_INFRA_ERROR = Message(
    cause="Error de entorno durante el despliegue.",
    suggestion="Verifique que Docker esté funcionando y que los recursos del host estén disponibles.",
)

MSG_DEPLOY_REPAIR_FAILURE = Message(
    cause="El despliegue falló por un problema en la reparación del Compose.",
    suggestion="Revise el archivo Compose reparado y los logs de Docker.",
)

# Mensajes de comprobaciones básicas
MSG_BASIC_FAILED = Message(
    cause="Las comprobaciones básicas fallaron.",
    suggestion="Verifique el estado de los contenedores, healthchecks y puertos.",
)

MSG_BASIC_INFRA_ERROR = Message(
    cause="Error de infraestructura durante las comprobaciones básicas.",
    suggestion="Verifique que Docker esté funcionando correctamente.",
)

# Mensajes de fase funcional
MSG_FUNCTIONAL_URL_NOT_RESOLVED = Message(
    cause="No se puede resolver la URL base de la aplicación.",
    suggestion="Indique --base-url o --service/--service-port para especificar la URL.",
)

MSG_FUNCTIONAL_NOT_READY = Message(
    cause="La aplicación no responde HTTP después del tiempo de espera.",
    suggestion="Verifique que la aplicación esté funcionando y aumente --readiness-timeout si es necesario.",
)

MSG_FUNCTIONAL_INFRA_ERROR = Message(
    cause="Error de infraestructura durante las pruebas funcionales.",
    suggestion="Verifique que el motor de pruebas esté disponible y que la aplicación sea accesible.",
)

MSG_FUNCTIONAL_NO_OPERATIONS = Message(
    cause="No se probó ninguna operación funcional.",
    suggestion="Verifique que el OpenAPI declare operaciones y que la aplicación sea accesible.",
)

# Mensajes de veredicto
MSG_VERDICT_APPROVED = Message(
    cause="",
    suggestion="Las comprobaciones básicas y funcionales pasaron correctamente.",
)

MSG_VERDICT_BASIC_REJECTED = Message(
    cause="Las comprobaciones básicas fallaron.",
    suggestion="Revise el archivo Compose reparado.",
)

MSG_VERDICT_FUNCTIONAL_REJECTED = Message(
    cause="Las comprobaciones básicas pasaron, pero fallaron pruebas funcionales.",
    suggestion="La reparación puede tener errores no detectados por las comprobaciones básicas.",
)

MSG_VERDICT_INCONCLUSIVE = Message(
    cause="La verificación no se pudo completar.",
    suggestion="Revise los detalles del error y reintente.",
)

MSG_INPUTS_MODIFIED = Message(
    cause="Los archivos de entrada fueron modificados durante la ejecución.",
    suggestion="Esto es un error grave. Verifique que ningún proceso modifique los archivos.",
)

# Mensajes de uso
MSG_MISSING_ARGS = Message(
    cause="Faltan argumentos obligatorios.",
    suggestion="Use 'composeverify --help' para ver el uso correcto.",
)

MSG_INVALID_CONFIG = Message(
    cause="Valor de configuración inválido.",
    suggestion="Verifique los valores de los argumentos o del archivo composeverify.toml.",
)
