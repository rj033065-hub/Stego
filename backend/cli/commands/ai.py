import sys
from argparse import ArgumentParser, Namespace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from PIL import Image

from app.core.config import settings
from app.services.steganography import MAX_FILE_SIZE_BYTES, MAX_IMAGE_DIMENSION
from app.services.ai_analysis import AIAnalysisError, OpenRouterAIService
from cli.utils.validation import CLIError, validate_input_path


def configure_parser(parser: ArgumentParser) -> None:
    subcommands = parser.add_subparsers(dest="ai_command")
    analyze_parser = subcommands.add_parser("analyze", help="Analyze an image with OpenRouter AI")
    analyze_parser.add_argument("file", help="Image file to analyze")
    analyze_parser.add_argument("--include-forensics", action="store_true", help="Run local forensic analyzers")
    analyze_parser.add_argument("--model", help="OpenRouter model identifier")
    analyze_parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    analyze_parser.set_defaults(handler=run)


def _image_metadata(file_path: Path) -> dict[str, Any]:
    try:
        if file_path.stat().st_size > MAX_FILE_SIZE_BYTES:
            raise CLIError("Input image exceeds the maximum allowed size.")
        with Image.open(file_path) as image:
            image.verify()
        with Image.open(file_path) as image:
            width, height = image.size
            if (
                width <= 0
                or height <= 0
                or width > MAX_IMAGE_DIMENSION
                or height > MAX_IMAGE_DIMENSION
            ):
                raise CLIError("Input image dimensions are outside the supported limits.")
            exif_tags: dict[str, str] = {}
            try:
                exif = image.getexif()
                for tag_id, value in list(exif.items())[:20]:
                    exif_tags[str(tag_id)] = str(value)[:200]
            except Exception:
                exif_tags = {}
            return {
                "filename": file_path.name,
                "format": image.format,
                "mode": image.mode,
                "width": width,
                "height": height,
                "exif_tag_count": len(exif_tags),
                "exif_tags": exif_tags,
            }
    except CLIError:
        raise
    except Exception as exc:
        raise CLIError("Input image is corrupt or is not a supported image file.") from exc


def _safe_indicators(value: Any, *, include_channel: bool = False) -> list[dict[str, str]]:
    if not isinstance(value, list):
        return []

    safe_items: list[dict[str, str]] = []
    for item in value[:20]:
        if not isinstance(item, dict):
            continue
        summary = {
            key: item[key][:100]
            for key in ("type", "severity")
            if isinstance(item.get(key), str)
        }
        if include_channel and isinstance(item.get("channel"), str):
            summary["channel"] = item["channel"][:100]
        if summary:
            safe_items.append(summary)
    return safe_items


def _limited_forensics(result: dict[str, Any]) -> dict[str, Any]:
    tool_names = ("exiftool", "zsteg", "steghide")
    availability = result.get("tool_availability", {})
    if not isinstance(availability, dict):
        availability = {}

    exiftool = result.get("exiftool", {})
    zsteg = result.get("zsteg", {})
    steghide = result.get("steghide", {})
    if not isinstance(exiftool, dict):
        exiftool = {}
    if not isinstance(zsteg, dict):
        zsteg = {}
    if not isinstance(steghide, dict):
        steghide = {}

    risk_assessment = result.get("risk_assessment", {})
    if not isinstance(risk_assessment, dict):
        risk_assessment = {}

    zsteg_channels = [
        {"channel": item["channel"][:100]}
        for item in zsteg.get("findings", [])[:20]
        if isinstance(item, dict) and isinstance(item.get("channel"), str)
    ] if isinstance(zsteg.get("findings"), list) else []

    return {
        "tool_availability": {
            tool: bool(availability.get(tool, False))
            for tool in tool_names
        },
        "risk_assessment": {
            "risk_level": risk_assessment.get("risk_level", "Unknown"),
            "indicator_count": risk_assessment.get("indicator_count", 0),
        },
        "exiftool": {
            "status": exiftool.get("status", "unknown"),
            "tag_count": exiftool.get("tag_count", 0),
            "suspicious_indicators": _safe_indicators(exiftool.get("suspicious_indicators")),
        },
        "zsteg": {
            "status": zsteg.get("status", "unknown"),
            "findings": zsteg_channels,
            "suspicious_indicators": _safe_indicators(
                zsteg.get("suspicious_indicators"),
                include_channel=True,
            ),
        },
        "steghide": {
            "status": steghide.get("status", "unknown"),
            "embedded_data_detected": steghide.get("embedded_data_detected"),
            "suspicious_indicators": _safe_indicators(steghide.get("suspicious_indicators")),
        },
    }


def run(args: Namespace) -> dict:
    if getattr(args, "ai_command", None) != "analyze":
        raise CLIError("AI analysis is not available: specify 'stego ai analyze IMAGE'.", exit_code=2)

    json_output = getattr(args, "json", False)
    file_path = validate_input_path(args.file)
    metadata = _image_metadata(file_path)
    forensic_findings = None
    forensic_references: list[str] = []

    if not json_output:
        print("[+] Image loaded", file=sys.stderr)

    if args.include_forensics:
        from app.services.analysis import ForensicOrchestrator

        full_findings = ForensicOrchestrator().analyze_carrier(
            file_bytes=file_path.read_bytes(),
            filename=file_path.name,
        )
        forensic_findings = _limited_forensics(full_findings)
        if not json_output:
            print("[+] Forensic findings collected", file=sys.stderr)
        forensic_references = [
            tool
            for tool, available in full_findings.get("tool_availability", {}).items()
            if available
        ]

    model = args.model or settings.OPENROUTER_MODEL
    if not model or not model.strip():
        raise CLIError("OpenRouter model is not configured.", exit_code=2)

    if not json_output:
        print("[+] AI analysis started", file=sys.stderr)

    service = OpenRouterAIService(
        api_key=settings.OPENROUTER_API_KEY,
        model=model.strip(),
        base_url=settings.OPENROUTER_BASE_URL,
    )
    try:
        ai_result = service.analyze(metadata, forensic_findings)
    except AIAnalysisError as exc:
        raise CLIError(str(exc), exit_code=2) from None

    inconclusive_results = list(ai_result["inconclusive_results"])
    if forensic_findings is None:
        inconclusive_results.append(
            "Forensic tools were not run; analysis is limited to image metadata."
        )
    else:
        unavailable_tools = [
            tool
            for tool in ("exiftool", "zsteg", "steghide")
            if forensic_findings[tool]["status"] in {"unavailable", "error", "unsupported_format", "skipped"}
        ]
        if unavailable_tools:
            inconclusive_results.append(
                "Forensic checks were unavailable or unsupported for: "
                + ", ".join(unavailable_tools)
                + "."
            )

    if not json_output:
        print("[+] AI analysis completed", file=sys.stderr)

    return {
        "input_filename": file_path.name,
        "provider": "openrouter",
        "model": model.strip(),
        "risk_level": ai_result["risk_level"],
        "confirmed_findings": ai_result["confirmed_findings"],
        "potential_indicators": ai_result["potential_indicators"],
        "inconclusive_results": inconclusive_results,
        "recommendations": ai_result["recommendations"],
        "forensic_analysis_references": forensic_references,
        "execution_status": "success",
        "analysis_timestamp": datetime.now(timezone.utc).isoformat(),
    }
