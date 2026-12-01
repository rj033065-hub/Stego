import hashlib
import json
from datetime import datetime, timezone

from PIL import Image

from app.core.config import settings
from app.services.ai_analysis import OpenRouterAIService
from cli.main import main
from cli.commands.report import _render_html


def create_png(tmp_path, name="suspicious.png"):
    path = tmp_path / name
    Image.new("RGB", (48, 32), color=(80, 90, 100)).save(path, format="PNG")
    return path


def forensic_results(*, all_unavailable=False):
    if all_unavailable:
        return {
            "tool_availability": {"exiftool": False, "zsteg": False, "steghide": False},
            "exiftool": {"status": "unavailable", "warnings": [], "suspicious_indicators": []},
            "zsteg": {"status": "unavailable", "findings": [], "suspicious_indicators": []},
            "steghide": {
                "status": "unavailable",
                "embedded_data_detected": False,
                "suspicious_indicators": [],
            },
            "risk_assessment": {
                "risk_level": "Unknown",
                "summary": "No forensic tools were available.",
                "indicator_count": 0,
                "tools_executed": [],
                "tools_unavailable": ["ExifTool", "zsteg", "Steghide"],
                "limitations": ["The analysis was limited because tools were unavailable."],
            },
        }

    return {
        "tool_availability": {"exiftool": True, "zsteg": True, "steghide": False},
        "exiftool": {
            "status": "success",
            "tag_count": 3,
            "suspicious_indicators": [{
                "type": "Suspicious metadata",
                "severity": "medium",
                "detail": "private-exif-payload",
            }],
            "warnings": ["<script>alert('tool output')</script>"],
        },
        "zsteg": {
            "status": "success",
            "findings": [{
                "channel": "b1,rgb,lsb",
                "detail": "private-recovered-payload",
            }],
            "suspicious_indicators": [{
                "type": "Known Payload Signature Detected",
                "severity": "high",
                "channel": "b1,rgb,lsb",
                "detail": "private-recovered-payload",
            }],
        },
        "steghide": {
            "status": "unsupported_format",
            "embedded_data_detected": False,
            "suspicious_indicators": [],
        },
        "risk_assessment": {
            "risk_level": "High",
            "summary": "A high-confidence indicator was identified.",
            "indicator_count": 1,
            "tools_executed": ["ExifTool", "zsteg"],
            "tools_unavailable": [],
            "limitations": ["Steganalysis is probabilistic; lack of detection is not proof."],
        },
    }


def install_forensic_mock(monkeypatch, results):
    from app.services import analysis

    class MockOrchestrator:
        def analyze_carrier(self, *, file_bytes, filename):
            assert file_bytes
            assert filename.endswith(".png")
            return results

    monkeypatch.setattr(analysis, "ForensicOrchestrator", MockOrchestrator)


def test_json_report_integrity_metadata_and_original_preserved(tmp_path, monkeypatch, capsys):
    evidence = create_png(tmp_path)
    original = evidence.read_bytes()
    install_forensic_mock(monkeypatch, forensic_results())

    assert main(["report", str(evidence)]) == 0
    captured = capsys.readouterr()
    report = json.loads(captured.out)

    assert report["report_id"]
    assert report["tool"] == {"name": "Stego CLI", "version": "0.1.0"}
    timestamp = datetime.fromisoformat(report["timestamp_utc"].replace("Z", "+00:00"))
    assert timestamp.tzinfo == timezone.utc
    assert report["evidence"]["filename"] == evidence.name
    assert report["evidence"]["size_bytes"] == len(original)
    assert report["evidence"]["sha256"] == hashlib.sha256(original).hexdigest()
    assert report["evidence"]["format"] == "PNG"
    assert report["evidence"]["dimensions"] == {"width": 48, "height": 32}
    assert report["evidence"]["validation_status"] == "passed"
    assert report["ai_analysis"] is None
    assert report["analysis"]["zsteg"]["findings"] == [
        {"tool": "zsteg", "channel": "b1,rgb,lsb"},
        {
            "tool": "zsteg",
            "type": "Known Payload Signature Detected",
            "severity": "high",
            "channel": "b1,rgb,lsb",
        },
    ]
    assert "private-recovered-payload" not in captured.out
    assert "private-exif-payload" not in captured.out
    assert "<script>" not in captured.out
    assert report["summary"]["risk_level"] == "high"
    assert report["summary"]["status"] == "completed_with_limitations"
    assert any("does not prove" in item for item in report["summary"]["limitations"])
    assert evidence.read_bytes() == original


def test_missing_external_tools_and_missing_ai_results_are_explicit(
    tmp_path, monkeypatch, capsys
):
    evidence = create_png(tmp_path)
    install_forensic_mock(monkeypatch, forensic_results(all_unavailable=True))
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", None)

    assert main(["report", str(evidence), "--include-ai"]) == 0
    report = json.loads(capsys.readouterr().out)

    assert report["ai_analysis"]["status"] == "unavailable"
    assert "API key is missing" in report["ai_analysis"]["limitations"][0]
    assert report["summary"]["risk_level"] == "unknown"
    assert report["summary"]["status"] == "completed_with_limitations"
    assert report["analysis"]["tool_availability"] == {
        "exiftool": False,
        "zsteg": False,
        "steghide": False,
    }
    assert all(
        report["analysis"][tool]["execution_status"] == "unavailable"
        for tool in ("exiftool", "zsteg", "steghide")
    )


def test_ai_results_are_labeled_interpretations_and_sanitized(
    tmp_path, monkeypatch, capsys
):
    evidence = create_png(tmp_path)
    install_forensic_mock(monkeypatch, forensic_results())
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "report-test-secret")
    seen = {}

    def fake_analyze(self, image_metadata, findings):
        assert self.model == settings.OPENROUTER_MODEL
        seen["metadata"] = image_metadata
        seen["findings"] = findings
        return {
            "risk_level": "Medium",
            "confirmed_findings": [],
            "potential_indicators": ["Metadata requires review."],
            "inconclusive_results": ["Steghide is unsupported for PNG."],
            "recommendations": ["Compare metadata with a trusted source."],
        }

    monkeypatch.setattr(OpenRouterAIService, "analyze", fake_analyze)
    assert main(["report", str(evidence), "--include-ai"]) == 0
    captured = capsys.readouterr()
    report = json.loads(captured.out)

    assert report["ai_analysis"]["status"] == "completed"
    assert "not verified forensic evidence" in report["ai_analysis"]["interpretation_note"]
    assert report["ai_analysis"]["provider"] == "openrouter"
    assert report["ai_analysis"]["model"] == settings.OPENROUTER_MODEL
    assert "private-recovered-payload" not in json.dumps(seen["findings"])
    assert "private-exif-payload" not in json.dumps(seen["findings"])
    assert "exif_tags" not in seen["metadata"]
    assert report["summary"]["recommendations"][-1].startswith("AI interpretation (unverified):")
    assert "report-test-secret" not in captured.out


def test_html_report_is_local_and_contains_report_sections(tmp_path, monkeypatch, capsys):
    evidence = create_png(tmp_path)
    output = tmp_path / "investigation.html"
    install_forensic_mock(monkeypatch, forensic_results())

    assert main([
        "report", str(evidence), "--format", "html", "--output", str(output)
    ]) == 0
    html_report = output.read_text(encoding="utf-8")
    capsys.readouterr()

    assert html_report.startswith("<!doctype html>")
    assert "Evidence Integrity" in html_report or "Investigation and Evidence" in html_report
    assert "Steganalysis Results" in html_report
    assert "Final Summary" in html_report
    assert "<script" not in html_report.lower()
    assert "http://" not in html_report.lower()
    assert "https://" not in html_report.lower()
    assert "private-recovered-payload" not in html_report
    assert "&lt;script&gt;" not in html_report


def test_html_renderer_escapes_malicious_filename_and_tool_output():
    unsafe = {
        "report_id": "id",
        "timestamp_utc": "2026-01-01T00:00:00Z",
        "tool": {"name": "Stego CLI", "version": "0.1.0"},
        "environment": {"operating_system": "test"},
        "evidence": {"filename": '<img src=x onerror="alert(1)">'},
        "analysis": {
            "exiftool": {"warnings": ["<script>alert(1)</script>"]},
            "zsteg": {"findings": ["</pre><script>alert(2)</script>"]},
        },
        "ai_analysis": None,
        "summary": {"limitations": []},
    }

    rendered = _render_html(unsafe)
    assert "<img src=x" not in rendered
    assert "<script" not in rendered.lower()
    assert "&lt;img" in rendered
    assert "&lt;script&gt;" in rendered


def test_existing_output_requires_force_and_force_overwrites(tmp_path, monkeypatch, capsys):
    evidence = create_png(tmp_path)
    original = evidence.read_bytes()
    output = tmp_path / "report.json"
    output.write_text("existing report", encoding="utf-8")
    install_forensic_mock(monkeypatch, forensic_results())

    assert main(["report", str(evidence), "--output", str(output)]) == 2
    capsys.readouterr()
    assert output.read_text(encoding="utf-8") == "existing report"

    assert main(["report", str(evidence), "--output", str(output), "--force"]) == 0
    json.loads(output.read_text(encoding="utf-8"))
    capsys.readouterr()
    assert evidence.read_bytes() == original


def test_invalid_report_paths_and_evidence_overwrite_are_rejected(
    tmp_path, monkeypatch, capsys
):
    evidence = create_png(tmp_path)
    original = evidence.read_bytes()
    install_forensic_mock(monkeypatch, forensic_results())

    assert main([
        "report", str(evidence), "--output", str(tmp_path / "missing" / "report.json")
    ]) == 2
    capsys.readouterr()
    assert main(["report", str(evidence), "--output", "..\\escape.json"]) == 2
    capsys.readouterr()
    assert main(["report", str(evidence), "--output", str(evidence), "--force"]) == 2
    capsys.readouterr()
    assert evidence.read_bytes() == original


def test_force_requires_output_and_model_requires_ai(tmp_path, capsys):
    evidence = create_png(tmp_path)
    assert main(["report", str(evidence), "--force"]) == 2
    capsys.readouterr()
    assert main(["report", str(evidence), "--model", "vendor/model"]) == 2
    capsys.readouterr()
