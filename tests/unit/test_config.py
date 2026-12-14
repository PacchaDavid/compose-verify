"""Pruebas unitarias de configuración — precedencia CLI > archivo > defecto (RF-11)."""

import tempfile
from pathlib import Path

from composeverify.config import build_config


class TestConfigDefaults:
    """Configuración con valores por defecto."""

    def test_defaults(self):
        config = build_config(
            compose=Path("docker-compose.yml"),
            openapi=Path("openapi.yaml"),
        )
        assert config.phase == "full"
        assert config.seed == 42
        assert config.deploy_timeout_s == 120
        assert config.readiness_timeout_s == 30
        assert config.functional_timeout_s == 300
        assert config.request_timeout_s == 10
        assert config.checks == [
            "not_a_server_error",
            "status_code_conformance",
            "content_type_conformance",
            "response_schema_conformance",
        ]
        assert config.phases == ["examples", "coverage", "fuzzing"]
        assert config.headers == {}
        assert config.ci is False
        assert config.quiet is False
        assert config.verbose is False


class TestConfigFilePrecedence:
    """Precedencia: archivo TOML sobre defectos."""

    def test_file_overrides_defaults(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".toml", delete=False) as f:
            f.write('seed = 123\nphase = "basic"\ndeploy_timeout_s = 60\n')
            f.flush()
            config = build_config(
                compose=Path("docker-compose.yml"),
                openapi=Path("openapi.yaml"),
                config_file=Path(f.name),
            )
        assert config.seed == 123
        assert config.phase == "basic"
        assert config.deploy_timeout_s == 60
        Path(f.name).unlink()


class TestConfigCliPrecedence:
    """Precedencia: CLI sobre archivo y defectos."""

    def test_cli_overrides_file(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".toml", delete=False) as f:
            f.write('seed = 123\nphase = "basic"\n')
            f.flush()
            config = build_config(
                compose=Path("docker-compose.yml"),
                openapi=Path("openapi.yaml"),
                config_file=Path(f.name),
                cli_args={"seed": 999, "phase": "full"},
            )
        assert config.seed == 999
        assert config.phase == "full"
        Path(f.name).unlink()

    def test_cli_overrides_defaults(self):
        config = build_config(
            compose=Path("docker-compose.yml"),
            openapi=Path("openapi.yaml"),
            cli_args={"seed": 777},
        )
        assert config.seed == 777


class TestConfigValidation:
    """Validación de valores de configuración."""

    def test_invalid_phase(self):
        import pytest

        with pytest.raises(ValueError, match="phase"):
            build_config(
                compose=Path("docker-compose.yml"),
                openapi=Path("openapi.yaml"),
                cli_args={"phase": "invalid"},
            )

    def test_negative_timeout(self):
        import pytest

        with pytest.raises(ValueError, match="deploy_timeout_s"):
            build_config(
                compose=Path("docker-compose.yml"),
                openapi=Path("openapi.yaml"),
                cli_args={"deploy_timeout_s": -1},
            )


class TestConfigHeaders:
    """Cabeceras en configuración."""

    def test_cli_headers(self):
        config = build_config(
            compose=Path("docker-compose.yml"),
            openapi=Path("openapi.yaml"),
            cli_args={"headers": {"X-Api-Key": "secret"}},
        )
        assert config.headers == {"X-Api-Key": "secret"}

    def test_file_headers(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".toml", delete=False) as f:
            f.write('[headers]\nX-Custom = "value"\n')
            f.flush()
            config = build_config(
                compose=Path("docker-compose.yml"),
                openapi=Path("openapi.yaml"),
                config_file=Path(f.name),
            )
        assert config.headers == {"X-Custom": "value"}
        Path(f.name).unlink()
