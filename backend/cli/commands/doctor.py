import importlib.metadata
import importlib.util
import platform
import sys
import tempfile
from argparse import ArgumentParser, Namespace
from pathlib import Path

from cli import CLI_VERSION


def configure_parser(parser: ArgumentParser) -> None:
    parser.add_argument("--json", action="store_true", help="Emit JSON diagnostics")
    parser.set_defaults(handler=run)


def _check(category: str, name: str, status: str, detail: str) -> dict[str, str]:
    return {
        "category": category,
        "name": name,
        "status": status,
        "detail": detail,
    }


def _check_writable_directory(directory: Path, prefix: str) -> tuple[str, str]:
    try:
        with tempfile.TemporaryDirectory(prefix=prefix, dir=directory) as temp_dir:
            probe = Path(temp_dir) / "write-check"
            probe.write_text("ok", encoding="utf-8")
        return "ok", "Writable; temporary check file was removed."
    except OSError:
        return "error", "Directory is not writable."


def run(_args: Namespace) -> dict:
    from app.services.analysis import ForensicOrchestrator

    checks = []
    python_supported = (3, 11) <= sys.version_info < (4, 0)
    python_version = platform.python_version()
    checks.append(
        _check(
            "Core",
            "Python version",
            "ok" if python_supported else "error",
            f"{python_version} (requires Python >=3.11,<4)",
        )
    )

    try:
        installed_version = importlib.metadata.version("stegoforensics-cli")
        install_status = "ok" if installed_version == CLI_VERSION else "warning"
        install_detail = f"Installed version {installed_version}; CLI version {CLI_VERSION}."
    except importlib.metadata.PackageNotFoundError:
        install_status = "warning"
        install_detail = f"Source checkout version {CLI_VERSION}; package metadata not installed."
    checks.append(_check("Core", "CLI installation", install_status, install_detail))

    dependencies = (
        ("Pillow", "PIL"),
        ("Encryption dependencies", "cryptography"),
        ("pydantic-settings", "pydantic_settings"),
        ("HTTP client", "httpx"),
    )
    for label, module_name in dependencies:
        available = importlib.util.find_spec(module_name) is not None
        checks.append(
            _check(
                "Core",
                label,
                "ok" if available else "error",
                "Available." if available else "Required Python dependency is missing.",
            )
        )

    try:
        from app.core.config import settings as app_settings

        provider_configured = bool(
            app_settings.OPENROUTER_BASE_URL.strip() and app_settings.OPENROUTER_MODEL.strip()
        )
        api_key_configured = bool(
            app_settings.OPENROUTER_API_KEY and app_settings.OPENROUTER_API_KEY.strip()
        )
    except (ImportError, AttributeError):
        provider_configured = False
        api_key_configured = False

    checks.append(
        _check(
            "AI",
            "Provider configuration",
            "ok" if provider_configured else "warning",
            "OpenRouter settings detected." if provider_configured else "OpenRouter settings are incomplete.",
        )
    )
    checks.append(
        _check(
            "AI",
            "API key",
            "ok" if api_key_configured else "warning",
            "Configured; value is never displayed."
            if api_key_configured
            else "API key not configured; AI analysis will be unavailable.",
        )
    )

    availability = ForensicOrchestrator().get_tool_availability()
    tool_labels = {
        "exiftool": "ExifTool",
        "zsteg": "zsteg",
        "steghide": "Steghide",
    }
    for tool, label in tool_labels.items():
        available = bool(availability.get(tool, False))
        checks.append(
            _check(
                "External Tools",
                label,
                "ok" if available else "warning",
                "Available." if available else "Not installed or not discoverable; this tool is optional.",
            )
        )

    temp_status, temp_detail = _check_writable_directory(
        Path(tempfile.gettempdir()),
        "stego-doctor-temp-",
    )
    checks.append(_check("System", "Temporary directory writable", temp_status, temp_detail))

    output_status, output_detail = _check_writable_directory(
        Path.cwd(),
        ".stego-doctor-output-",
    )
    checks.append(_check("System", "Current output directory writable", output_status, output_detail))

    errors = [item for item in checks if item["status"] == "error"]
    warnings = [item for item in checks if item["status"] == "warning"]
    system_status = (
        "Core requirements need attention"
        if errors
        else "Operational with optional limitations"
        if warnings
        else "Operational"
    )
    return {
        "status": "error" if errors else "ok",
        "system_status": system_status,
        "cli_version": CLI_VERSION,
        "python_version": python_version,
        "forensic_tools": availability,
        "checks": checks,
        "optional_limitations": [item["name"] for item in warnings],
    }
