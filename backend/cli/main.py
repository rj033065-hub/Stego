import argparse
import sys
from typing import Sequence

from app.services.steganography import SteganographyError
from cli import CLI_VERSION
from cli.commands import ai, analyze, doctor, embed, extract, report
from cli.utils.output import (
    emit_ai_result,
    emit_analysis_result,
    emit_doctor_result,
    emit_embed_result,
    emit_error,
    emit_extract_result,
    emit_report_result,
    emit_result,
)
from cli.utils.validation import CLIError


def _configure_utf8_output() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure) and getattr(stream, "encoding", "").lower() != "utf-8":
            reconfigure(encoding="utf-8", errors="replace")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="stego",
        description="Standalone CLI for the existing steganography and forensic services.",
    )
    parser.add_argument("--version", action="version", version=f"stego {CLI_VERSION}")
    commands = parser.add_subparsers(dest="command", required=True)

    for name, description, command in (
        ("embed", "Embed text or a supported file into a PNG carrier.", embed),
        ("extract", "Extract and verify a payload from a PNG carrier.", extract),
        ("analyze", "Analyze a carrier using the existing forensic analyzers.", analyze),
        ("ai", "Analyze an image with OpenRouter AI.", ai),
        ("report", "Generate a local JSON or HTML forensic evidence report.", report),
        ("doctor", "Check optional forensic tool availability.", doctor),
    ):
        command_parser = commands.add_parser(name, help=description, description=description)
        command_parser.set_defaults(handler=command.run)
        command.configure_parser(command_parser)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    _configure_utf8_output()
    json_output = getattr(args, "json", False)
    try:
        result = args.handler(args)
        if args.command == "embed":
            emit_embed_result(result, json_output=json_output)
        elif args.command == "extract":
            emit_extract_result(result, json_output=json_output)
        elif args.command == "analyze":
            emit_analysis_result(result, json_output=json_output)
        elif args.command == "ai":
            emit_ai_result(result, json_output=json_output)
        elif args.command == "report":
            emit_report_result(result)
        elif args.command == "doctor":
            emit_doctor_result(result, json_output=json_output)
        else:
            emit_result(result, json_output=json_output)
        if args.command == "doctor" and result["status"] == "error":
            return 1
        return 0
    except CLIError as exc:
        emit_error(str(exc), json_output=json_output)
        return exc.exit_code
    except SteganographyError as exc:
        emit_error(str(exc), json_output=json_output)
        return 1
    except OSError as exc:
        emit_error(str(exc), json_output=json_output)
        return 1
    except ValueError as exc:
        emit_error(str(exc), json_output=json_output)
        return 2
    except KeyboardInterrupt:
        emit_error("Operation interrupted.", json_output=args.json)
        return 130
