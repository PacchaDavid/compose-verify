"""Interfaz de línea de comandos — argparse con todos los flags (sección 10.1)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from composeverify import __version__


def build_parser() -> argparse.ArgumentParser:
    """Construye el parser de argumentos CLI."""
    parser = argparse.ArgumentParser(
        prog="composeverify",
        description="Valida reparaciones de Docker Compose con pruebas funcionales desde OpenAPI",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    subparsers = parser.add_subparsers(dest="command", help="Comandos disponibles")

    # Comando verify
    verify_parser = subparsers.add_parser("verify", help="Verificar una reparación de Compose")
    verify_parser.add_argument(
        "--compose", required=True, type=Path, help="Ruta al archivo Docker Compose reparado"
    )
    verify_parser.add_argument(
        "--openapi", required=True, type=Path, help="Ruta a la especificación OpenAPI"
    )
    verify_parser.add_argument(
        "--base-url", default=None, help="URL base de la aplicación"
    )
    verify_parser.add_argument(
        "--service", default=None, help="Nombre del servicio para resolver URL"
    )
    verify_parser.add_argument(
        "--service-port", type=int, default=None, help="Puerto del servicio para resolver URL"
    )
    verify_parser.add_argument(
        "--phase",
        choices=["full", "basic"],
        default=None,
        help="Fase de verificación: 'full' (ambas) o 'basic' (solo básica)",
    )
    verify_parser.add_argument(
        "--deploy-timeout", type=int, default=None, help="Timeout de despliegue en segundos"
    )
    verify_parser.add_argument(
        "--readiness-timeout", type=int, default=None, help="Timeout de disponibilidad HTTP"
    )
    verify_parser.add_argument(
        "--functional-timeout", type=int, default=None, help="Timeout de fase funcional"
    )
    verify_parser.add_argument(
        "--request-timeout", type=int, default=None, help="Timeout por solicitud"
    )
    verify_parser.add_argument(
        "--seed", type=int, default=None, help="Semilla de generación"
    )
    verify_parser.add_argument(
        "--checks", default=None, help="Lista de checks separados por comas"
    )
    verify_parser.add_argument(
        "--phases", default=None, help="Fases de generación separadas por comas"
    )
    verify_parser.add_argument(
        "--header",
        action="append",
        default=None,
        metavar="NAME:VALUE",
        help="Cabecera HTTP estática (repetible)",
    )
    verify_parser.add_argument(
        "--output-dir", type=Path, default=None, help="Directorio de reportes"
    )
    verify_parser.add_argument(
        "--config", type=Path, default=None, help="Archivo de configuración TOML"
    )
    verify_parser.add_argument(
        "--ci", action="store_true", default=False, help="Modo CI (sin color, salida estable)"
    )
    verify_parser.add_argument(
        "--quiet", action="store_true", default=False, help="Solo veredicto"
    )
    verify_parser.add_argument(
        "--verbose", action="store_true", default=False, help="Salida detallada"
    )

    # Comando doctor (opcional)
    subparsers.add_parser("doctor", help="Comprueba herramientas externas")

    return parser


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parsea los argumentos de línea de comandos."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command is None:
        parser.print_help()
        sys.exit(2)

    return args


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada principal de la CLI."""
    args = parse_args(argv)

    if args.command == "doctor":
        return _cmd_doctor()

    if args.command == "verify":
        return _cmd_verify(args)

    # Comando desconocido
    print("Error: comando no reconocido. Use 'composeverify --help'.", file=sys.stderr)
    return 2


def _cmd_doctor() -> int:
    """Comando doctor: verifica herramientas externas."""
    import shutil

    ok = True
    for tool in ["docker", "schemathesis"]:
        if shutil.which(tool):
            print(f"  ✓ {tool} encontrado")
        else:
            print(f"  ✗ {tool} no encontrado en el PATH")
            ok = False

    # Verifica docker compose
    try:
        import subprocess

        result = subprocess.run(
            ["docker", "compose", "version"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode == 0:
            print(f"  ✓ Docker Compose: {result.stdout.strip()}")
        else:
            print("  ✗ Docker Compose no funciona correctamente")
            ok = False
    except (FileNotFoundError, subprocess.TimeoutExpired):
        print("  ✗ Docker Compose no disponible")
        ok = False

    return 0 if ok else 1


def _cmd_verify(args: argparse.Namespace) -> int:
    """Ejecuta el comando verify."""
    # Construye headers desde --header
    headers: dict[str, str] = {}
    if args.header:
        for h in args.header:
            if ":" in h:
                name, value = h.split(":", 1)
                headers[name.strip()] = value.strip()

    # Construye args para config
    cli_args: dict[str, object] = {}
    if args.base_url is not None:
        cli_args["base_url"] = args.base_url
    if args.service is not None:
        cli_args["service"] = args.service
    if args.service_port is not None:
        cli_args["service_port"] = args.service_port
    if args.phase is not None:
        cli_args["phase"] = args.phase
    if args.deploy_timeout is not None:
        cli_args["deploy_timeout_s"] = args.deploy_timeout
    if args.readiness_timeout is not None:
        cli_args["readiness_timeout_s"] = args.readiness_timeout
    if args.functional_timeout is not None:
        cli_args["functional_timeout_s"] = args.functional_timeout
    if args.request_timeout is not None:
        cli_args["request_timeout_s"] = args.request_timeout
    if args.seed is not None:
        cli_args["seed"] = args.seed
    if args.checks is not None:
        cli_args["checks"] = [c.strip() for c in args.checks.split(",")]
    if args.phases is not None:
        cli_args["phases"] = [p.strip() for p in args.phases.split(",")]
    if headers:
        cli_args["headers"] = headers
    if args.output_dir is not None:
        cli_args["output_dir"] = args.output_dir
    cli_args["ci"] = args.ci
    cli_args["quiet"] = args.quiet
    cli_args["verbose"] = args.verbose

    # Construye config
    from composeverify.config import build_config

    try:
        config = build_config(
            compose=args.compose,
            openapi=args.openapi,
            cli_args=cli_args,
            config_file=args.config,
        )
    except ValueError as e:
        print(f"Error de configuración: {e}", file=sys.stderr)
        return 2

    # Ejecuta orquestador
    from composeverify.orchestrator import run_verification
    from composeverify.reporting import print_console, write_reports

    verification = run_verification(config)

    # Reportes
    config.output_dir.mkdir(parents=True, exist_ok=True)
    write_reports(verification, config.output_dir)
    print_console(verification, quiet=config.quiet)

    return verification.result.exit_code if verification.result else 30
