"""Parser de JUnit XML de Schemathesis."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from composeverify.domain.enums import ResultStatus
from composeverify.domain.models import FunctionalTest


def parse_junit(path: Path) -> list[FunctionalTest]:
    """Parsea un archivo JUnit XML y extrae las pruebas funcionales.

    Args:
        path: Ruta al archivo JUnit XML.

    Returns:
        Lista de FunctionalTest con los resultados de cada testcase.
    """
    tests: list[FunctionalTest] = []

    try:
        tree = ET.parse(str(path))
    except ET.ParseError:
        return tests

    root = tree.getroot()

    # JUnit puede tener testsuite directamente o dentro de testsuites
    for suite in root.iter("testsuite"):
        for testcase in suite.iter("testcase"):
            name = testcase.get("name", "")
            classname = testcase.get("classname", "")

            # Extrae method y path del nombre
            method, op_path, op_id = _parse_testcase_name(name, classname)

            # Verifica si falló
            failure = testcase.find("failure")
            error = testcase.find("error")

            if failure is not None:
                text = (failure.text or "").strip()
                tests.append(
                    FunctionalTest(
                        operation_id=op_id,
                        method=method,
                        path=op_path,
                        status=ResultStatus.FALLIDO,
                        check_name=failure.get("type", ""),
                        difference=text,
                    )
                )
            elif error is not None:
                text = (error.text or "").strip()
                tests.append(
                    FunctionalTest(
                        operation_id=op_id,
                        method=method,
                        path=op_path,
                        status=ResultStatus.FALLIDO,
                        difference=text,
                    )
                )
            else:
                tests.append(
                    FunctionalTest(
                        operation_id=op_id,
                        method=method,
                        path=op_path,
                        status=ResultStatus.APROBADO,
                    )
                )

    return tests


def _parse_testcase_name(name: str, classname: str) -> tuple[str, str, str | None]:
    """Intenta extraer method, path y operation_id del nombre del testcase.

    Schemathesis usa nombres como:
    - "GET /products"
    - "test[GET /products]"
    - "listProducts"
    """
    method = "UNKNOWN"
    path = ""
    op_id = None

    # Intenta extraer HTTP method
    http_methods = {"GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS", "HEAD"}
    parts = name.split()
    for part in parts:
        clean = part.strip("[]()").upper()
        if clean in http_methods:
            method = clean
            break

    # Intenta extraer path
    for part in parts:
        clean = part.strip("[]()")
        if clean.startswith("/"):
            path = clean
            break

    # Si no hay path, usa classname
    if not path and classname:
        path = classname

    # operation_id puede ser el nombre si no hay method/path
    if not method and not path:
        op_id = name

    return method, path, op_id
