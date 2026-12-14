"""Pruebas unitarias de validación de entradas (RF-01, RF-02)."""

import tempfile
from pathlib import Path

import pytest

from composeverify.input_validation import validate_inputs


class TestComposeNotFound:
    """RF-01: archivo Compose inexistente."""

    def test_compose_not_found(self):
        result = validate_inputs(
            compose_path=Path("/no/existe/docker-compose.yml"),
            openapi_path=Path("/tmp/openapi.yaml"),
        )
        assert result.valid is False
        assert "no existe" in result.reason


class TestOpenApiNotFound:
    """RF-01: archivo OpenAPI inexistente."""

    def test_openapi_not_found(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yml", delete=False) as f:
            f.write("services:\n  api:\n    image: nginx\n")
            f.flush()
            result = validate_inputs(
                compose_path=Path(f.name),
                openapi_path=Path("/no/existe/openapi.yaml"),
            )
        assert result.valid is False
        Path(f.name).unlink()


class TestComposeInvalidYaml:
    """RF-02: Compose con YAML inválido."""

    def test_invalid_yaml(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yml", delete=False) as f:
            f.write("{{invalid yaml content}}")
            f.flush()
            with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as o:
                o.write(
                    "openapi: '3.0.3'\n"
                    "info:\n  title: Test\n  version: '1.0'\n"
                    "paths:\n  /test:\n    get:\n      responses:\n        '200':\n"
                    "          description: OK\n"
                )
                o.flush()
                result = validate_inputs(
                    compose_path=Path(f.name),
                    openapi_path=Path(o.name),
                )
            assert result.valid is False
            Path(o.name).unlink()
        Path(f.name).unlink()


class TestComposeNoServices:
    """RF-02: Compose sin servicios."""

    def test_no_services(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yml", delete=False) as f:
            f.write("version: '3'\n")
            f.flush()
            with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as o:
                o.write(
                    "openapi: '3.0.3'\n"
                    "info:\n  title: Test\n  version: '1.0'\n"
                    "paths:\n  /test:\n    get:\n      responses:\n        '200':\n"
                    "          description: OK\n"
                )
                o.flush()
                result = validate_inputs(
                    compose_path=Path(f.name),
                    openapi_path=Path(o.name),
                )
            assert result.valid is False
            Path(o.name).unlink()
        Path(f.name).unlink()


class TestSwagger2Rejected:
    """RF-02: Swagger 2.0 rechazado."""

    def test_swagger_2(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yml", delete=False) as f:
            f.write("services:\n  api:\n    image: nginx\n")
            f.flush()
            with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as o:
                o.write(
                    'swagger: "2.0"\n'
                    "info:\n  title: Test\n  version: '1.0'\n"
                    "paths:\n  /test:\n    get:\n      responses:\n        200:\n"
                    "          description: OK\n"
                )
                o.flush()
                result = validate_inputs(
                    compose_path=Path(f.name),
                    openapi_path=Path(o.name),
                )
            assert result.valid is False
            assert "Swagger 2.0" in result.reason or "swagger" in result.reason.lower()
            Path(o.name).unlink()
        Path(f.name).unlink()


class TestOpenApiNoOperations:
    """RF-02: OpenAPI sin operaciones."""

    def test_no_operations(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yml", delete=False) as f:
            f.write("services:\n  api:\n    image: nginx\n")
            f.flush()
            with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as o:
                o.write(
                    "openapi: '3.0.3'\n"
                    "info:\n  title: Test\n  version: '1.0'\n"
                    "paths: {}\n"
                )
                o.flush()
                result = validate_inputs(
                    compose_path=Path(f.name),
                    openapi_path=Path(o.name),
                )
            assert result.valid is False
            Path(o.name).unlink()
        Path(f.name).unlink()


class TestValidInputs:
    """RF-02: entradas válidas sin compose_runner."""

    def test_valid_inputs(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yml", delete=False) as f:
            f.write("services:\n  api:\n    image: nginx\n")
            f.flush()
            with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as o:
                o.write(
                    "openapi: '3.0.3'\n"
                    "info:\n  title: Test\n  version: '1.0'\n"
                    "paths:\n  /test:\n    get:\n      operationId: testOp\n"
                    "      responses:\n        '200':\n          description: OK\n"
                )
                o.flush()
                result = validate_inputs(
                    compose_path=Path(f.name),
                    openapi_path=Path(o.name),
                )
            assert result.valid is True
            assert result.compose is not None
            assert result.openapi is not None
            assert result.openapi.openapi_version == "3.0.3"
            assert len(result.operations) == 1
            assert result.operations[0].method == "GET"
            assert result.operations[0].path == "/test"
            Path(o.name).unlink()
        Path(f.name).unlink()
