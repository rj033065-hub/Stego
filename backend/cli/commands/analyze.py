import sys
import argparse
from datetime import datetime, timezone
from argparse import ArgumentParser, Namespace
from PIL import Image

from cli.utils.validation import CLIError, validate_input_path
from app.services.steganography import MAX_FILE_SIZE_BYTES, MAX_IMAGE_DIMENSION


VALID_ANALYSIS_TOOLS = ("exiftool", "zsteg", "steghide")


def configure_parser(parser: ArgumentParser) -> None:
    parser.add_argument(
        "-t",
        "--tool",
        choices=("all", *VALID_ANALYSIS_TOOLS),
        default="all",
        help="Analyzer to run (exiftool, zsteg, steghide, or all)",
    )
    parser.add_argument("--tools", dest="tools_legacy", help=argparse.SUPPRESS)
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    parser.add_argument("file", help="Carrier file to analyze")


def _validate_image(file_path) -> None:
    try:
        if file_path.stat().st_size > MAX_FILE_SIZE_BYTES:
            raise CLIError("Input image exceeds the maximum allowed size.")
        with Image.open(file_path) as image:
            image.verify()
        with Image.open(file_path) as image:
            width, height = image.size
            if width <= 0 or height <= 0 or width > MAX_IMAGE_DIMENSION or height > MAX_IMAGE_DIMENSION:
                raise CLIError("Input image dimensions are outside the supported limits.")
    except CLIError:
        raise
    except Exception as exc:
        raise CLIError("Input image is corrupt or is not a supported image file.") from exc


def _safe_tool_result(tool_name: str, result: dict, availability: bool) -> dict:
    status = result.get("status", "error")
    warnings = result.get("warnings", [])
    errors = []
    if status == "error":
        errors.append(result.get("message", "Tool execution failed."))

    suspicious = bool(result.get("suspicious_indicators"))
    if tool_name == "exiftool":
        findings = [
            {"type": item.get("type"), "severity": item.get("severity", "medium")}
            for item in result.get("suspicious_indicators", [])
        ]
        if result.get("tag_count") is not None:
            findings.insert(0, {"type": "metadata_extracted", "tag_count": result["tag_count"]})
    elif tool_name == "zsteg":
        findings = [
            {"channel": item.get("channel", "pattern")}
            for item in result.get("findings", [])
        ]
        findings.extend(
            {"type": item.get("type"), "severity": item.get("severity", "medium"), "channel": item.get("channel")}
            for item in result.get("suspicious_indicators", [])
        )
    else:
        findings = [
            {"type": item.get("type"), "severity": item.get("severity", "medium")}
            for item in result.get("suspicious_indicators", [])
        ]
        if status == "success" and "embedded_data_detected" in result:
            findings.append({"type": "embedded_data_detected" if result["embedded_data_detected"] else "no_embedded_data_detected"})
        suspicious = suspicious or bool(result.get("embedded_data_detected"))

    return {
        "tool": tool_name,
        "availability": availability,
        "execution_status": status,
        "findings": findings,
        "warnings": warnings,
        "errors": errors,
        "potential_suspicious": suspicious,
    }


def run(args: Namespace) -> dict:
    from app.services.analysis import ForensicOrchestrator

    file_path = validate_input_path(args.file)
    _validate_image(file_path)

    if args.tools_legacy:
        legacy = [tool.strip().lower() for tool in args.tools_legacy.split(",") if tool.strip()]
        if "all" in legacy:
            selected_tools = None
        else:
            invalid = set(legacy) - set(VALID_ANALYSIS_TOOLS)
            if invalid:
                raise CLIError("Invalid analysis tool selection.")
            selected_tools = legacy
    else:
        selected_tools = None if args.tool == "all" else [args.tool]

    print(f"[+] Image validated: {file_path.name}", file=sys.stderr)
    result = ForensicOrchestrator().analyze_carrier(
        file_bytes=file_path.read_bytes(),
        filename=file_path.name,
        selected_tools=selected_tools,
    )

    availability = result["tool_availability"]
    active_tools = selected_tools or list(VALID_ANALYSIS_TOOLS)
    tools = []
    for tool_name in ("exiftool", "zsteg", "steghide"):
        if tool_name in active_tools:
            tools.append(_safe_tool_result(tool_name, result[tool_name], availability.get(tool_name, False)))

    return {
        "input_filename": file_path.name,
        "analysis_timestamp": datetime.now(timezone.utc).isoformat(),
        "tools": tools,
        "tool_availability": {
            tool_name: availability.get(tool_name, False)
            for tool_name in active_tools
        },
        "risk_assessment": result["risk_assessment"],
    }
