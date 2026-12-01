import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

from app.core.config import settings
from cli.main import main


BACKEND_DIR = Path(__file__).resolve().parents[1]


def test_each_command_help_runs_in_a_subprocess():
    for command in ("embed", "extract", "analyze", "ai", "report", "doctor"):
        result = subprocess.run(
            [sys.executable, "-m", "cli", command, "--help"],
            cwd=BACKEND_DIR,
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, result.stderr
        assert "usage:" in result.stdout.lower()


def test_doctor_reports_checks_and_never_displays_api_key(
    tmp_path, monkeypatch, capsys
):
    class MissingTools:
        def get_tool_availability(self):
            return {"exiftool": False, "zsteg": False, "steghide": False}

    secret = "doctor-private-key"
    monkeypatch.setattr("app.services.analysis.ForensicOrchestrator", MissingTools)
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", secret)
    monkeypatch.chdir(tmp_path)

    assert main(["doctor", "--json"]) == 0
    captured = capsys.readouterr()
    result = json.loads(captured.out)

    assert result["status"] == "ok"
    assert result["system_status"] == "Operational with optional limitations"
    assert result["forensic_tools"] == {
        "exiftool": False,
        "zsteg": False,
        "steghide": False,
    }
    check_names = {item["name"] for item in result["checks"]}
    assert {
        "Python version",
        "CLI installation",
        "Pillow",
        "Encryption dependencies",
        "pydantic-settings",
        "HTTP client",
        "Provider configuration",
        "API key",
        "ExifTool",
        "zsteg",
        "Steghide",
        "Temporary directory writable",
        "Current output directory writable",
    } <= check_names
    assert secret not in captured.out
    assert list(tmp_path.iterdir()) == []


def test_doctor_text_output_groups_diagnostics(capsys):
    assert main(["doctor"]) == 0
    output = capsys.readouterr().out
    assert "STEGO CLI SYSTEM DIAGNOSTICS" in output
    for category in ("Core", "AI", "External Tools", "System"):
        assert category in output
    assert "System status:" in output


def test_doctor_rejects_python_outside_package_range(monkeypatch, capsys):
    monkeypatch.setattr(
        "cli.commands.doctor.sys",
        SimpleNamespace(version_info=(4, 0)),
    )

    assert main(["doctor", "--json"]) == 1
    result = json.loads(capsys.readouterr().out)
    python_check = next(item for item in result["checks"] if item["name"] == "Python version")
    assert python_check["status"] == "error"
    assert "requires Python >=3.11,<4" in python_check["detail"]
