import hashlib
import html
import json
import platform
import uuid
from argparse import ArgumentParser, Namespace
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Any

from PIL import Image

from app.core.config import settings
from app.services.ai_analysis import AIAnalysisError, OpenRouterAIService
from app.services.steganography import MAX_FILE_SIZE_BYTES, MAX_IMAGE_DIMENSION
from cli import CLI_VERSION
from cli.commands.ai import _limited_forensics
from cli.utils.validation import CLIError, validate_input_path, validate_output_path, write_output_file


TOOL_NAMES = ("exiftool", "zsteg", "steghide")
GENERAL_LIMITATION = "Failure to detect hidden content does not prove that the image is clean."


def configure_parser(parser: ArgumentParser) -> None:
    parser.add_argument("file", help="Image file to analyze and report")
    parser.add_argument("-o", "--output", help="Write the report to this path instead of stdout")
    parser.add_argument("--format", choices=("json", "html"), default="json", help="Report format (default: json)")
    parser.add_argument("--include-ai", action="store_true", help="Include an OpenRouter AI interpretation")
    parser.add_argument("--model", help="OpenRouter model identifier (requires --include-ai)")
    parser.add_argument("--force", action="store_true", help="Overwrite an existing report file")
    parser.set_defaults(handler=run)


def _read_evidence(file_path: Path) -> tuple[bytes, str]:
    try:
        with file_path.open("rb") as evidence_file:
            file_bytes = evidence_file.read(MAX_FILE_SIZE_BYTES + 1)
    except OSError as exc:
        raise CLIError("Input evidence could not be read.") from exc

    if not file_bytes:
        raise CLIError("Input evidence file is empty.")
    if len(file_bytes) > MAX_FILE_SIZE_BYTES:
        raise CLIError("Input image exceeds the maximum allowed size.")
    return file_bytes, hashlib.sha256(file_bytes).hexdigest()


def _image_metadata(file_bytes: bytes, filename: str) -> dict[str, Any]:
    try:
        with Image.open(BytesIO(file_bytes)) as image:
            image.verify()
        with Image.open(BytesIO(file_bytes)) as image:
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
                for tag_id, value in list(image.getexif().items())[:20]:
                    exif_tags[str(tag_id)] = str(value)[:200]
            except Exception:
                exif_tags = {}

            return {
                "filename": filename,
                "format": image.format or "Unknown",
                "mode": image.mode,
                "width": width,
                "height": height,
                "exif_tag_count": len(exif_tags),
                "exif_tags": exif_tags,
            }
    except CLIError:
        raise
    except Exception as exc:
        raise CLIError("Input file is corrupt or is not a supported image.") from exc


def _safe_indicators(value: Any, tool: str, *, include_channel: bool = False) -> list[dict[str, str]]:
    if not isinstance(value, list):
        return []

    indicators: list[dict[str, str]] = []
    for item in value[:50]:
        if not isinstance(item, dict):
            continue
        indicator = {"tool": tool}
        if isinstance(item.get("type"), str):
            indicator["type"] = item["type"][:120]
        if isinstance(item.get("severity"), str):
            indicator["severity"] = item["severity"][:40]
        if include_channel and isinstance(item.get("channel"), str):
            indicator["channel"] = item["channel"][:100]
        if len(indicator) > 1:
            indicators.append(indicator)
    return indicators


def _tool_report(tool: str, result: dict[str, Any], available: bool) -> dict[str, Any]:
    status = result.get("status", "unknown")
    raw_warnings = result.get("warnings", [])
    warning_count = len(raw_warnings) if isinstance(raw_warnings, list) else 0

    if tool == "exiftool":
        findings = _safe_indicators(result.get("suspicious_indicators"), tool)
        details: dict[str, Any] = {"tag_count": result.get("tag_count", 0)}
    elif tool == "zsteg":
        findings = [
            {"tool": tool, "channel": item["channel"][:100]}
            for item in result.get("findings", [])[:50]
            if isinstance(item, dict) and isinstance(item.get("channel"), str)
        ] if isinstance(result.get("findings"), list) else []
        findings.extend(
            _safe_indicators(result.get("suspicious_indicators"), tool, include_channel=True)
        )
        details = {}
    else:
        findings = _safe_indicators(result.get("suspicious_indicators"), tool)
        details = {
            "embedded_data_detected": result.get("embedded_data_detected")
            if isinstance(result.get("embedded_data_detected"), bool)
            else None
        }

    warnings = (
        [f"{warning_count} warning(s) reported; raw warning details omitted."]
        if warning_count
        else []
    )
    errors = (
        ["Tool execution failed; raw error details omitted."]
        if status == "error"
        else []
    )
    return {
        "available": bool(available),
        "execution_status": status if isinstance(status, str) else "unknown",
        **details,
        "findings": findings,
        "warnings": warnings,
        "warning_count": warning_count,
        "errors": errors,
    }


def _analysis_report(result: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, str]], list[str]]:
    availability = result.get("tool_availability", {})
    if not isinstance(availability, dict):
        availability = {}

    tool_results: dict[str, Any] = {}
    potential_indicators: list[dict[str, str]] = []
    limitations: list[str] = []
    confirmed_findings: list[str] = []

    for tool in TOOL_NAMES:
        raw_result = result.get(tool, {})
        if not isinstance(raw_result, dict):
            raw_result = {}
        tool_report = _tool_report(tool, raw_result, bool(availability.get(tool, False)))
        tool_results[tool] = tool_report
        potential_indicators.extend(
            _safe_indicators(
                raw_result.get("suspicious_indicators"),
                tool,
                include_channel=tool == "zsteg",
            )
        )

        status = tool_report["execution_status"]
        if status == "unavailable":
            limitations.append(f"{tool} was unavailable in the analysis environment.")
        elif status == "unsupported_format":
            limitations.append(f"{tool} does not support this evidence format.")
        elif status in {"error", "skipped", "unknown"}:
            limitations.append(f"{tool} did not complete successfully.")

    steghide = tool_results["steghide"]
    if steghide.get("execution_status") == "success" and steghide.get("embedded_data_detected") is True:
        confirmed_findings.append("Steghide reported an embedded file signature.")

    risk = result.get("risk_assessment", {})
    if not isinstance(risk, dict):
        risk = {}
    risk_report = {
        "risk_level": risk.get("risk_level", "Unknown"),
        "summary": risk.get("summary", "No risk summary was returned by the forensic analyzers."),
        "indicator_count": risk.get("indicator_count", 0),
        "tools_executed": risk.get("tools_executed", []),
        "tools_unavailable": risk.get("tools_unavailable", []),
        "limitations": [
            item[:500] for item in risk.get("limitations", [])
            if isinstance(item, str)
        ] if isinstance(risk.get("limitations"), list) else [],
    }
    limitations.extend(
        item for item in risk_report["limitations"]
        if item not in limitations
    )

    return (
        {
            "tool_availability": {
                tool: bool(availability.get(tool, False))
                for tool in TOOL_NAMES
            },
            **tool_results,
            "risk_assessment": risk_report,
            "confirmed_findings": confirmed_findings,
            "potential_indicators": potential_indicators,
        },
        potential_indicators,
        limitations,
    )


def _ai_image_metadata(image_metadata: dict[str, Any]) -> dict[str, Any]:
    return {
        "format": image_metadata["format"],
        "mode": image_metadata["mode"],
        "width": image_metadata["width"],
        "height": image_metadata["height"],
        "exif_tag_count": image_metadata["exif_tag_count"],
        "exif_tag_ids": list(image_metadata["exif_tags"])[:20],
    }


def _build_report(
    file_path: Path,
    file_bytes: bytes,
    sha256: str,
    image_metadata: dict[str, Any],
    forensic_result: dict[str, Any],
    *,
    include_ai: bool,
    model: str,
) -> dict[str, Any]:
    analysis, potential_indicators, limitations = _analysis_report(forensic_result)
    ai_report = None
    ai_error = None

    if include_ai:
        if not model:
            ai_error = "OpenRouter model is not configured."
        else:
            try:
                ai_result = OpenRouterAIService(
                    api_key=settings.OPENROUTER_API_KEY,
                    model=model,
                    base_url=settings.OPENROUTER_BASE_URL,
                ).analyze(_ai_image_metadata(image_metadata), _limited_forensics(forensic_result))
                ai_report = {
                    "status": "completed",
                    "interpretation_note": "AI-generated interpretation; not verified forensic evidence.",
                    "provider": "openrouter",
                    "model": model,
                    "risk_level": ai_result["risk_level"],
                    "confirmed_findings": ai_result["confirmed_findings"],
                    "potential_indicators": ai_result["potential_indicators"],
                    "recommendations": ai_result["recommendations"],
                    "limitations": ai_result["inconclusive_results"],
                }
            except AIAnalysisError as exc:
                ai_error = str(exc)

        if ai_report is None:
            ai_report = {
                "status": "unavailable",
                "interpretation_note": "AI-generated interpretation was not available; no AI findings are inferred.",
                "provider": "openrouter",
                "model": model or None,
                "risk_level": None,
                "confirmed_findings": [],
                "potential_indicators": [],
                "recommendations": [],
                "limitations": [ai_error],
            }
            limitations.append(f"AI analysis was unavailable: {ai_error}")

    recommendations = []
    risk_level = str(analysis["risk_assessment"].get("risk_level", "Unknown"))
    if risk_level in {"High", "Medium"}:
        recommendations.append("Manually validate the reported indicators with the relevant forensic tools.")
    elif risk_level == "Unknown":
        recommendations.append("Install or configure supported forensic tools and rerun the analysis.")
    else:
        recommendations.append("Consider an independent analysis method; no detected indicators do not prove the image is clean.")
    recommendations.append("Preserve the original evidence and compare findings with a trusted source.")
    if ai_report and ai_report["status"] == "completed":
        recommendations.extend(
            f"AI interpretation (unverified): {item}"
            for item in ai_report["recommendations"]
        )

    limitations.append(GENERAL_LIMITATION)
    tool_statuses = [
        analysis[tool]["execution_status"]
        for tool in TOOL_NAMES
    ]
    report_status = (
        "completed_with_limitations"
        if any(status != "success" for status in tool_statuses)
        or (ai_report is not None and ai_report["status"] != "completed")
        else "completed"
    )

    report = {
        "report_id": str(uuid.uuid4()),
        "timestamp_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "tool": {
            "name": "Stego CLI",
            "version": CLI_VERSION,
        },
        "environment": {
            "operating_system": f"{platform.system()} {platform.release()}",
        },
        "evidence": {
            "filename": file_path.name,
            "size_bytes": len(file_bytes),
            "sha256": sha256,
            "format": image_metadata["format"],
            "dimensions": {
                "width": image_metadata["width"],
                "height": image_metadata["height"],
            },
            "validation_status": "passed",
        },
        "analysis": analysis,
        "ai_analysis": ai_report,
        "summary": {
            "status": report_status,
            "risk_level": risk_level.lower(),
            "confirmed_findings": analysis["confirmed_findings"],
            "potential_indicators": potential_indicators,
            "recommendations": recommendations,
            "limitations": list(dict.fromkeys(limitations)),
        },
    }
    return _redact_secret(report, settings.OPENROUTER_API_KEY)


def _redact_secret(value: Any, secret: str | None) -> Any:
    if not secret:
        return value
    if isinstance(value, str):
        return value.replace(secret, "[REDACTED]")
    if isinstance(value, list):
        return [_redact_secret(item, secret) for item in value]
    if isinstance(value, dict):
        return {
            _redact_secret(key, secret): _redact_secret(item, secret)
            for key, item in value.items()
        }
    return value


def _html_section(title: str, value: Any) -> str:
    serialized = html.escape(json.dumps(value, ensure_ascii=False, indent=2), quote=True)
    return f"<section><h2>{html.escape(title, quote=True)}</h2><pre>{serialized}</pre></section>"


def _render_html(report: dict[str, Any]) -> str:
    return (
        "<!doctype html>\n"
        '<html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        "<title>Stego Forensic Report</title>"
        "<style>"
        "body{margin:0;background:#111318;color:#e8e8ec;font:15px/1.6 system-ui,sans-serif}"
        "main{max-width:1000px;margin:40px auto;padding:0 24px}"
        "h1{color:#d8bf8c;font-size:2rem}h2{color:#d8bf8c;font-size:1.15rem}"
        "section{margin:24px 0;padding:20px;background:#1a1d24;border:1px solid #343741;border-radius:8px}"
        "pre{white-space:pre-wrap;overflow-wrap:anywhere;color:#d4d5da}"
        ".meta{color:#a7a9b2;font-size:.9rem}"
        "</style></head><body><main>"
        "<h1>Forensic Investigation Report</h1>"
        f'<p class="meta">Report ID: {html.escape(str(report.get("report_id", "")), quote=True)}'
        f' · UTC: {html.escape(str(report.get("timestamp_utc", "")), quote=True)}</p>'
        f'{_html_section("Investigation and Evidence", {"tool": report.get("tool"), "environment": report.get("environment"), "evidence": report.get("evidence")})}'
        f'{_html_section("Steganalysis Results", report.get("analysis"))}'
        f'{_html_section("AI Interpretation (not verified forensic evidence)", report.get("ai_analysis"))}'
        f'{_html_section("Final Summary", report.get("summary"))}'
        "</main></body></html>\n"
    )


def run(args: Namespace) -> dict[str, Any]:
    if args.force and not args.output:
        raise CLIError("--force requires --output.")
    if args.model and not args.include_ai:
        raise CLIError("--model requires --include-ai.")

    file_path = validate_input_path(args.file)
    output_path = None
    if args.output:
        if ".." in Path(args.output).parts:
            raise CLIError("Report output path cannot contain parent-directory traversal.")
        output_path = validate_output_path(args.output, force=args.force)
        if output_path == file_path or (
            output_path.exists() and output_path.samefile(file_path)
        ):
            raise CLIError("Report output must not overwrite the original evidence.")

    file_bytes, sha256 = _read_evidence(file_path)
    image_metadata = _image_metadata(file_bytes, file_path.name)

    from app.services.analysis import ForensicOrchestrator

    forensic_result = ForensicOrchestrator().analyze_carrier(
        file_bytes=file_bytes,
        filename=file_path.name,
    )
    model = (args.model or settings.OPENROUTER_MODEL).strip()

    report = _build_report(
        file_path,
        file_bytes,
        sha256,
        image_metadata,
        forensic_result,
        include_ai=args.include_ai,
        model=model,
    )
    content = (
        json.dumps(report, ensure_ascii=False, indent=2)
        if args.format == "json"
        else _render_html(report)
    )

    if not args.output:
        return {"format": args.format, "report": report, "output_path": None}

    assert output_path is not None
    write_output_file(output_path, content.encode("utf-8"), force=args.force)
    return {
        "format": args.format,
        "report_id": report["report_id"],
        "output_path": str(output_path),
    }
