"""Pruebas unitarias del parser JUnit y resolución de URL (Hito 5)."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from composeverify.domain.enums import ResultStatus
from composeverify.functional.junit_parser import parse_junit
from composeverify.functional.schemathesis_adapter import resolve_base_url


JUNIT_WITH_FAILURES = """<?xml version="1.0" encoding="utf-8"?>
<testsuite name="schemathesis" tests="3" failures="1" errors="0" time="1.0">
  <testcase name="GET /products" classname="test" />
  <testcase name="POST /products" classname="test">
    <failure type="not_a_server_error">500 Internal Server Error</failure>
  </testcase>
  <testcase name="GET /health" classname="test" />
</testsuite>
"""

JUNIT_ALL_PASS = """<?xml version="1.0" encoding="utf-8"?>
<testsuite name="schemathesis" tests="2" failures="0" errors="0" time="1.0">
  <testcase name="GET /products" classname="test" />
  <testcase name="GET /health" classname="test" />
</testsuite>
"""

JUNIT_EMPTY = """<?xml version="1.0" encoding="utf-8"?>
<testsuite name="schemathesis" tests="0" failures="0" errors="0" time="0.0">
</testsuite>
"""


class TestJUnitParser:
    """Parser de JUnit XML."""

    def test_parses_failures(self):
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".xml", delete=False
        ) as f:
            f.write(JUNIT_WITH_FAILURES)
            f.flush()
            tests = parse_junit(Path(f.name))
        Path(f.name).unlink()

        assert len(tests) == 3
        passed = [t for t in tests if t.status == ResultStatus.APROBADO]
        failed = [t for t in tests if t.status == ResultStatus.FALLIDO]
        assert len(passed) == 2
        assert len(failed) == 1
        assert failed[0].check_name == "not_a_server_error"

    def test_all_pass(self):
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".xml", delete=False
        ) as f:
            f.write(JUNIT_ALL_PASS)
            f.flush()
            tests = parse_junit(Path(f.name))
        Path(f.name).unlink()

        assert len(tests) == 2
        assert all(t.status == ResultStatus.APROBADO for t in tests)

    def test_empty(self):
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".xml", delete=False
        ) as f:
            f.write(JUNIT_EMPTY)
            f.flush()
            tests = parse_junit(Path(f.name))
        Path(f.name).unlink()

        assert len(tests) == 0

    def test_invalid_xml(self):
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".xml", delete=False
        ) as f:
            f.write("not xml")
            f.flush()
            tests = parse_junit(Path(f.name))
        Path(f.name).unlink()

        assert len(tests) == 0


class TestResolveBaseUrl:
    """Resolución de URL base (sección 9.5)."""

    def test_explicit_base_url(self):
        url = resolve_base_url(
            base_url="http://127.0.0.1:8080",
            service=None,
            service_port=None,
            compose_runner=None,
            published_ports=[3000, 5000],
        )
        assert url == "http://127.0.0.1:8080"

    def test_single_port(self):
        url = resolve_base_url(
            base_url=None,
            service=None,
            service_port=None,
            compose_runner=None,
            published_ports=[3000],
        )
        assert url == "http://127.0.0.1:3000"

    def test_multiple_ports_no_url(self):
        url = resolve_base_url(
            base_url=None,
            service=None,
            service_port=None,
            compose_runner=None,
            published_ports=[3000, 5000],
        )
        assert url is None

    def test_no_ports(self):
        url = resolve_base_url(
            base_url=None,
            service=None,
            service_port=None,
            compose_runner=None,
            published_ports=[],
        )
        assert url is None


class TestResolveBaseUrlWithRunner:
    """Resolución con compose_runner."""

    def test_service_port_resolution(self):
        class FakeRunner:
            def port(self, service, container_port):
                return 4000

        url = resolve_base_url(
            base_url=None,
            service="api",
            service_port=8080,
            compose_runner=FakeRunner(),
            published_ports=[],
        )
        assert url == "http://127.0.0.1:4000"
