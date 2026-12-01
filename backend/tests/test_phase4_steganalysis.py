import io
import os
import subprocess
import pytest
from PIL import Image
from fastapi.testclient import TestClient

from app.main import app
from app.services.analysis import (
    BaseAnalyzer,
    ExifToolAnalyzer,
    ForensicOrchestrator,
    SteghideAnalyzer,
    ZstegAnalyzer,
    assess_risk,
)

client = TestClient(app)


def create_png_bytes(width: int = 50, height: int = 50) -> bytes:
    img = Image.new("RGB", (width, height), color=(120, 140, 160))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def create_jpeg_bytes(width: int = 50, height: int = 50) -> bytes:
    img = Image.new("RGB", (width, height), color=(200, 100, 100))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


# 1. ExifTool missing/unavailable
def test_exiftool_unavailable(monkeypatch):
    analyzer = ExifToolAnalyzer()
    monkeypatch.setattr(analyzer, "is_available", lambda: False)

    res = analyzer.analyze(create_png_bytes(), "test.png")
    assert res["status"] == "unavailable"
    assert "ExifTool executable not found" in res["message"]
    assert "install_hint" in res


# 2. zsteg missing/unavailable
def test_zsteg_unavailable(monkeypatch):
    analyzer = ZstegAnalyzer()
    monkeypatch.setattr(analyzer, "is_available", lambda: False)

    res = analyzer.analyze(create_png_bytes(), "test.png")
    assert res["status"] == "unavailable"
    assert "zsteg executable not found" in res["message"]


# 3. Steghide missing/unavailable
def test_steghide_unavailable(monkeypatch):
    analyzer = SteghideAnalyzer()
    monkeypatch.setattr(analyzer, "is_available", lambda: False)

    res = analyzer.analyze(create_jpeg_bytes(), "test.jpg")
    assert res["status"] == "unavailable"
    assert "Steghide executable not found" in res["message"]


# 4. PNG routed to zsteg and NOT Steghide
def test_png_routing_steghide_exclusion():
    png_data = create_png_bytes()
    steghide = SteghideAnalyzer()
    res = steghide.analyze(png_data, "test.png")

    # Steghide must explicitly reject PNG and not run
    assert res["status"] == "unsupported_format"
    assert res["supported"] is False
    assert "does not support PNG" in res["message"]


# 5. JPEG routed to appropriate analyzers (supported by ExifTool & Steghide, rejected by zsteg)
def test_jpeg_routing():
    jpeg_data = create_jpeg_bytes()
    zsteg = ZstegAnalyzer()
    res = zsteg.analyze(jpeg_data, "photo.jpg")

    assert res["status"] == "unsupported_format"
    assert "only supports PNG and BMP" in res["message"]


# 6. Unsupported file rejection
def test_unsupported_file_rejection():
    resp = client.post(
        "/api/analysis/analyze",
        files={"file": ("malicious.exe", b"MZ\x90\x00BinaryContent", "application/octet-stream")},
    )
    assert resp.status_code == 400
    assert "Unsupported file format" in resp.json()["detail"]


# 7. Invalid image rejection (empty file)
def test_invalid_empty_image_rejection():
    resp = client.post(
        "/api/analysis/analyze",
        files={"file": ("empty.png", b"", "image/png")},
    )
    assert resp.status_code == 400


# 8. Command timeout handling
def test_command_timeout_handling(monkeypatch):
    analyzer = ExifToolAnalyzer()
    monkeypatch.setattr(analyzer, "is_available", lambda: True)

    def mock_timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd=["mock"], timeout=1)

    monkeypatch.setattr(subprocess, "run", mock_timeout)

    code, stdout, stderr = analyzer.run_safe_command(["-j", "file.png"], timeout=1)
    assert code == -1
    assert "timed out" in stderr


# 9. Subprocess argument safety (argument arrays, shell=False)
def test_subprocess_argument_safety(monkeypatch):
    analyzer = BaseAnalyzer()
    analyzer.SAFE_FLAGS = {"--flag"}
    monkeypatch.setattr(analyzer, "find_executable", lambda: "mock_bin")

    captured_kwargs = {}

    def mock_run(cmd, **kwargs):
        nonlocal captured_kwargs
        captured_kwargs = kwargs
        assert isinstance(cmd, list)  # Must be an array of arguments
        return subprocess.CompletedProcess(args=cmd, returncode=0, stdout="{}", stderr="")

    monkeypatch.setattr(subprocess, "run", mock_run)

    analyzer.run_safe_command(["--flag", "argument; malicious_injection"])
    assert captured_kwargs.get("shell") is False  # Never shell=True


# 10. Temporary file cleanup
def test_temp_file_cleanup(monkeypatch):
    analyzer = ExifToolAnalyzer()
    monkeypatch.setattr(analyzer, "is_available", lambda: True)

    created_paths = []

    def mock_run(cmd, **kwargs):
        # Record file path passed to command
        for arg in cmd:
            if os.path.exists(arg):
                created_paths.append(arg)
        return subprocess.CompletedProcess(args=cmd, returncode=0, stdout="[{}]", stderr="")

    monkeypatch.setattr(subprocess, "run", mock_run)

    analyzer.analyze(create_png_bytes(), "test.png")

    # Temporary files should be cleaned up after with-block exits
    for path in created_paths:
        assert not os.path.exists(path)


# 11. Oversized upload rejection
def test_oversized_upload_rejection():
    large_file = b"0" * (30 * 1024 * 1024)  # 30 MB
    resp = client.post(
        "/api/analysis/analyze",
        files={"file": ("large.png", large_file, "image/png")},
    )
    # Exceeds max image size
    assert resp.status_code in (400, 413, 500)


# 12. Risk assessment with mixed analyzer results
def test_risk_assessment_calculation():
    exif_high = {
        "status": "success",
        "suspicious_indicators": [
            {"type": "Trailer Data Anomaly", "detail": "Trailer bytes found after PNG IEND", "severity": "high"}
        ],
    }
    zsteg_clean = {"status": "success", "suspicious_indicators": []}
    steghide_unsupported = {"status": "unsupported_format"}

    res = assess_risk(exif_high, zsteg_clean, steghide_unsupported, {"filename": "suspicious.png"})
    assert res["risk_level"] == "High"
    assert res["indicator_count"] == 1
    assert "ExifTool" in res["tools_executed"]
    assert "zsteg" in res["tools_executed"]


# 13. Analysis result when all tools are unavailable
def test_all_tools_unavailable_assessment():
    exif_unavail = {"status": "unavailable"}
    zsteg_unavail = {"status": "unavailable"}
    steghide_unavail = {"status": "unavailable"}

    res = assess_risk(exif_unavail, zsteg_unavail, steghide_unavail, {"filename": "sample.png"})
    assert res["risk_level"] == "Unknown"
    assert len(res["tools_unavailable"]) == 3
    assert len(res["tools_executed"]) == 0
    assert "limitations" in res


# 14. Full Orchestrator Integration API Call
def test_api_orchestrator_analyze():
    png_bytes = create_png_bytes()
    resp = client.post(
        "/api/analysis/analyze",
        files={"file": ("carrier.png", png_bytes, "image/png")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "format_info" in data
    assert "tool_availability" in data
    assert "risk_assessment" in data
    assert data["format_info"]["is_png"] is True

