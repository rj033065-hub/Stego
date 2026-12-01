import json
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

from cli.main import build_parser, main
from cli.utils.validation import CLIError, validate_input_path, validate_output_path


BACKEND_DIR = Path(__file__).resolve().parents[1]


def test_cli_module_starts_and_displays_commands():
    result = subprocess.run(
        [sys.executable, "-m", "cli", "--help"],
        cwd=BACKEND_DIR,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    for command in ("embed", "extract", "analyze", "ai", "report", "doctor"):
        assert command in result.stdout


def test_command_registration_and_help():
    help_text = build_parser().format_help()
    assert "embed" in help_text
    assert "extract" in help_text
    assert "analyze" in help_text
    assert "ai" in help_text
    assert "report" in help_text
    assert "doctor" in help_text


def test_invalid_arguments_use_argparse_exit_code(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["embed"])
    assert exc.value.code == 2
    assert "required" in capsys.readouterr().err


def test_missing_input_path_is_rejected(tmp_path):
    with pytest.raises(CLIError, match="Input path is not accessible"):
        validate_input_path(str(tmp_path / "missing file.png"))


def test_invalid_image_uses_failure_exit_code(tmp_path, capsys):
    carrier = tmp_path / "not-an-image.png"
    carrier.write_bytes(b"not a PNG")
    assert main(["embed", "--text", "payload", str(carrier)]) == 1
    assert "not a valid PNG" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("filename", "payload"),
    [
        ("secret.txt", b"private note"),
        ("secret.pdf", b"%PDF-1.7\n%%EOF"),
        ("script.py", b"print('never executed')\n"),
        ("script.sh", b"#!/bin/sh\necho never-executed\n"),
    ],
)
def test_cli_file_embedding_round_trips_supported_payloads(tmp_path, capsys, filename, payload):
    from app.services.steganography import extract_payload

    working_dir = tmp_path / "folder with spaces"
    working_dir.mkdir()
    carrier = working_dir / "photo.png"
    payload_file = working_dir / filename
    output = working_dir / "hidden image.png"
    Image.new("RGB", (180, 180), color=(100, 120, 140)).save(carrier, format="PNG")
    original_carrier = carrier.read_bytes()
    payload_file.write_bytes(payload)

    assert main(
        ["embed", str(carrier), "--payload-file", str(payload_file), "-o", str(output), "--json"]
    ) == 0
    embedded = json.loads(capsys.readouterr().out)
    assert embedded["metadata"]["payload_type"] == "file"
    assert embedded["metadata"]["is_encrypted"] is False
    extracted = extract_payload(output.read_bytes())
    assert extracted["file_bytes"] == payload
    assert extracted["filename"] == filename
    assert carrier.read_bytes() == original_carrier


def test_cli_rejects_unsupported_payload_extension(tmp_path, capsys):
    carrier = tmp_path / "carrier.png"
    payload = tmp_path / "payload.exe"
    Image.new("RGB", (100, 100), color=(100, 120, 140)).save(carrier, format="PNG")
    payload.write_bytes(b"not executable")

    assert main(["embed", str(carrier), "--payload-file", str(payload)]) == 1
    assert "Unsupported file type" in capsys.readouterr().err
    assert not (tmp_path / "stego_carrier.png").exists()


def test_cli_capacity_exceeded_fails_without_creating_output(tmp_path, capsys):
    carrier = tmp_path / "tiny.png"
    Image.new("RGB", (10, 10), color=(100, 120, 140)).save(carrier, format="PNG")

    assert main(["embed", str(carrier), "--text", "payload too large"]) == 1
    assert "exceeds carrier capacity" in capsys.readouterr().err
    assert not (tmp_path / "stego_tiny.png").exists()


def test_cli_refuses_existing_output_without_force(tmp_path, capsys):
    carrier = tmp_path / "carrier.png"
    output = tmp_path / "hidden.png"
    Image.new("RGB", (100, 100), color=(100, 120, 140)).save(carrier, format="PNG")
    output.write_bytes(b"keep existing contents")

    assert main(["embed", str(carrier), "--text", "payload", "-o", str(output)]) == 2
    assert "already exists" in capsys.readouterr().err
    assert output.read_bytes() == b"keep existing contents"


def test_cli_force_overwrites_output_but_preserves_carrier(tmp_path, capsys):
    carrier = tmp_path / "carrier.png"
    output = tmp_path / "hidden.png"
    Image.new("RGB", (120, 120), color=(100, 120, 140)).save(carrier, format="PNG")
    original_carrier = carrier.read_bytes()
    output.write_bytes(b"old output")

    assert main(["embed", str(carrier), "--text", "replacement", "-o", str(output), "--force"]) == 0
    captured = capsys.readouterr()
    for line in (
        "[+] Carrier validated",
        "[+] Payload validated",
        "[+] Encryption: Disabled",
        "[+] Embedding successful",
        f"[+] Output: {output}",
    ):
        assert line in captured.out
    assert Image.open(output).format == "PNG"
    assert carrier.read_bytes() == original_carrier


def test_cli_never_overwrites_carrier_even_with_force(tmp_path, capsys):
    carrier = tmp_path / "carrier.png"
    Image.new("RGB", (120, 120), color=(100, 120, 140)).save(carrier, format="PNG")
    original_carrier = carrier.read_bytes()

    assert main(["embed", str(carrier), "--text", "replacement", "-o", str(carrier), "--force"]) == 2
    assert "must not overwrite the carrier" in capsys.readouterr().err
    assert carrier.read_bytes() == original_carrier


def test_input_path_supports_spaces_and_unicode(tmp_path):
    path = tmp_path / "folder with spaces" / "carrier_é.png"
    path.parent.mkdir()
    path.write_bytes(b"image bytes")
    assert validate_input_path(str(path)) == path.resolve()


def test_service_filename_sanitization_handles_both_separator_styles():
    from app.services.steganography import sanitize_filename

    assert sanitize_filename(r"..\..\secret.txt") == "secret.txt"
    assert sanitize_filename("../../secret.txt") == "secret.txt"


def test_output_path_rejects_existing_file_without_force(tmp_path):
    path = tmp_path / "already exists.txt"
    path.write_text("keep", encoding="utf-8")
    with pytest.raises(CLIError, match="already exists"):
        validate_output_path(str(path))
    assert validate_output_path(str(path), force=True) == path.resolve()


def test_output_path_requires_existing_parent(tmp_path):
    path = tmp_path / "missing" / "output.png"
    with pytest.raises(CLIError, match="Output directory does not exist"):
        validate_output_path(str(path))


def test_service_imports_do_not_require_fastapi_server():
    from app.services.analysis import ForensicOrchestrator
    from app.services.steganography import embed_text, extract_payload

    assert callable(embed_text)
    assert callable(extract_payload)
    assert callable(ForensicOrchestrator)


def test_doctor_command_returns_success_even_when_optional_tools_are_missing(monkeypatch, capsys):
    class UnavailableTools:
        def get_tool_availability(self):
            return {"exiftool": False, "zsteg": False, "steghide": False}

    monkeypatch.setattr("app.services.analysis.ForensicOrchestrator", UnavailableTools)
    assert main(["doctor", "--json"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "ok"
    assert result["forensic_tools"]["zsteg"] is False


def test_unimplemented_ai_command_has_explicit_nonzero_exit(capsys):
    assert main(["ai"]) == 2
    assert "not available" in capsys.readouterr().err


def test_cli_embed_and_extract_reuse_services_without_server(tmp_path, capsys):
    from fastapi.testclient import TestClient
    from app.main import app

    carrier = tmp_path / "carrier.png"
    stego_file = tmp_path / "stego.png"
    output = tmp_path / "message.txt"
    Image.new("RGB", (120, 120), color=(100, 120, 140)).save(carrier, format="PNG")

    assert main(["embed", "--text", "offline CLI test", "--json", "-o", str(stego_file), str(carrier)]) == 0
    embedded = json.loads(capsys.readouterr().out)
    assert embedded["status"] == "success"
    assert stego_file.is_file()

    assert main(["extract", "--json", "-o", str(output), str(stego_file)]) == 0
    extracted = json.loads(capsys.readouterr().out)
    assert extracted["secret_text"] == "offline CLI test"
    assert output.read_text(encoding="utf-8") == "offline CLI test"

    api_response = TestClient(app).post(
        "/api/steganography/extract",
        files={"file": ("stego.png", stego_file.read_bytes(), "image/png")},
    )
    assert api_response.status_code == 200
    assert api_response.json()["secret_text"] == "offline CLI test"


def test_password_prompts_are_not_echoed_or_in_json_output(tmp_path, monkeypatch, capsys):
    from cli.commands import embed, extract
    from app.services.steganography import extract_payload

    carrier = tmp_path / "carrier.png"
    stego_file = tmp_path / "stego.png"
    Image.new("RGB", (150, 150), color=(100, 120, 140)).save(carrier, format="PNG")
    monkeypatch.setattr(embed, "getpass", lambda _prompt: "local-only-secret")
    monkeypatch.setattr(extract, "getpass", lambda _prompt: "local-only-secret")

    assert main(["embed", "--text", "encrypted", "--encrypt", "--json", "-o", str(stego_file), str(carrier)]) == 0
    embedded = json.loads(capsys.readouterr().out)
    assert embedded["metadata"]["is_encrypted"] is True
    assert extract_payload(stego_file.read_bytes(), password="local-only-secret")["secret_text"] == "encrypted"
    assert main(["extract", "--password", "--json", str(stego_file)]) == 0
    captured = capsys.readouterr()
    assert "local-only-secret" not in captured.out
    assert "local-only-secret" not in captured.err
    assert json.loads(captured.out)["secret_text"] == "encrypted"

    payload_file = tmp_path / "secret.txt"
    encrypted_file = tmp_path / "encrypted-file.png"
    payload_file.write_bytes(b"encrypted file payload")
    assert main(
        [
            "embed",
            str(carrier),
            "--payload-file",
            str(payload_file),
            "--encrypt",
            "--json",
            "-o",
            str(encrypted_file),
        ]
    ) == 0
    file_result = json.loads(capsys.readouterr().out)
    assert file_result["metadata"]["is_encrypted"] is True
    extracted_file = extract_payload(encrypted_file.read_bytes(), password="local-only-secret")
    assert extracted_file["file_bytes"] == b"encrypted file payload"


def test_missing_encryption_password_fails_without_plaintext_output(tmp_path, monkeypatch, capsys):
    from cli.commands import embed

    carrier = tmp_path / "carrier.png"
    output = tmp_path / "hidden.png"
    Image.new("RGB", (150, 150), color=(100, 120, 140)).save(carrier, format="PNG")
    monkeypatch.setattr(embed, "getpass", lambda _prompt: "")

    assert main(["embed", str(carrier), "--text", "must stay encrypted", "--encrypt", "-o", str(output)]) == 2
    assert "Password cannot be empty" in capsys.readouterr().err
    assert not output.exists()


def test_cli_extract_rejects_incorrect_password(tmp_path, monkeypatch, capsys):
    from cli.commands import embed, extract

    carrier = tmp_path / "carrier.png"
    stego_file = tmp_path / "encrypted.png"
    Image.new("RGB", (150, 150), color=(100, 120, 140)).save(carrier, format="PNG")
    monkeypatch.setattr(embed, "getpass", lambda _prompt: "correct password")
    assert main(["embed", str(carrier), "--text", "secret", "--encrypt", "-o", str(stego_file)]) == 0
    capsys.readouterr()
    monkeypatch.setattr(extract, "getpass", lambda _prompt: "wrong password")

    assert main(["extract", str(stego_file), "--password"]) == 1
    captured = capsys.readouterr()
    assert "incorrect password" in captured.err.lower()
    assert "secret" not in captured.out


@pytest.mark.parametrize(
    ("filename", "payload"),
    [
        ("recovered.txt", b"plain text payload"),
        ("recovered.pdf", b"%PDF-1.7\n1 0 obj\n<<>>\nendobj\n%%EOF"),
        ("recovered.py", b"print('not executed')\n"),
        ("recovered.sh", b"#!/bin/sh\necho not-executed\n"),
    ],
)
def test_cli_extract_recovers_supported_file_types(tmp_path, capsys, filename, payload):
    from app.services.steganography import embed_file

    carrier = tmp_path / "carrier.png"
    stego = tmp_path / "hidden.png"
    Image.new("RGB", (180, 180), color=(80, 90, 100)).save(carrier, format="PNG")
    stego.write_bytes(embed_file(carrier.read_bytes(), payload, filename)[0])

    recovered = tmp_path / "output.bin"
    assert main(["extract", "-o", str(recovered), "--force", str(stego)]) == 0
    capsys.readouterr()
    # Explicit output is honored; default extraction is covered separately below.
    assert recovered.read_bytes() == payload


def test_cli_extract_defaults_to_sanitized_original_filename(tmp_path, capsys):
    from app.services.steganography import embed_file

    carrier = tmp_path / "carrier.png"
    stego = tmp_path / "hidden.png"
    Image.new("RGB", (180, 180), color=(50, 60, 70)).save(carrier, format="PNG")
    stego.write_bytes(embed_file(carrier.read_bytes(), b"%PDF-1.7\n%%EOF", r"..\safe report.pdf")[0])

    assert main(["extract", str(stego)]) == 0
    captured = capsys.readouterr()
    recovered = tmp_path / "safe report.pdf"
    assert recovered.read_bytes() == b"%PDF-1.7\n%%EOF"
    assert "Recovered:" in captured.err


def test_cli_text_extract_prints_text_and_json_keeps_secret(tmp_path, capsys):
    from app.services.steganography import embed_text

    carrier = tmp_path / "carrier.png"
    stego = tmp_path / "hidden.png"
    Image.new("RGB", (150, 150), color=(30, 40, 50)).save(carrier, format="PNG")
    stego.write_bytes(embed_text(carrier.read_bytes(), "Recovered text")[0])

    assert main(["extract", str(stego)]) == 0
    captured = capsys.readouterr()
    assert captured.out.strip() == "Recovered text"

    assert main(["extract", "--json", str(stego)]) == 0
    captured = capsys.readouterr()
    assert json.loads(captured.out)["secret_text"] == "Recovered text"


def test_cli_extract_refuses_existing_file_and_force_overwrites(tmp_path, capsys):
    from app.services.steganography import embed_text

    carrier = tmp_path / "carrier.png"
    stego = tmp_path / "hidden.png"
    existing = tmp_path / "recovered.txt"
    Image.new("RGB", (150, 150), color=(10, 20, 30)).save(carrier, format="PNG")
    stego.write_bytes(embed_text(carrier.read_bytes(), "new contents")[0])
    existing.write_text("old contents", encoding="utf-8")

    assert main(["extract", "-o", str(existing), str(stego)]) == 2
    assert "already exists" in capsys.readouterr().err
    assert existing.read_text(encoding="utf-8") == "old contents"

    assert main(["extract", "-o", str(existing), "--force", str(stego)]) == 0
    capsys.readouterr()
    assert existing.read_text(encoding="utf-8") == "new contents"


def test_cli_extract_missing_payload_corrupted_image_and_unsupported_version(tmp_path, capsys):
    carrier = tmp_path / "carrier.png"
    corrupt = tmp_path / "corrupt.png"
    plain = tmp_path / "plain.png"
    unsupported = tmp_path / "unsupported.png"
    Image.new("RGB", (100, 100), color=(100, 100, 100)).save(carrier, format="PNG")
    plain.write_bytes(carrier.read_bytes())
    corrupt.write_bytes(b"not an image")

    assert main(["extract", str(plain)]) == 1
    assert "signature" in capsys.readouterr().err.lower()
    assert main(["extract", str(corrupt)]) == 1
    assert "valid png" in capsys.readouterr().err.lower()

    from app.services.steganography import embed_text
    stego_bytes = embed_text(carrier.read_bytes(), "version test")[0]
    img = Image.open(__import__("io").BytesIO(stego_bytes))
    pixels = img.load()
    version_byte = 99
    for bit_index in range(8):
        absolute_bit = 32 + bit_index
        x = absolute_bit // 3
        y = x // img.width
        x = x % img.width
        channel = absolute_bit % 3
        pixel = pixels[x, y]
        channels = list(pixel)
        channels[channel] = (channels[channel] & ~1) | ((version_byte >> (7 - bit_index)) & 1)
        pixels[x, y] = tuple(channels) if len(pixel) == 3 else (*channels[:3], pixel[3])
    buf = __import__("io").BytesIO()
    img.save(buf, format="PNG")
    unsupported.write_bytes(buf.getvalue())
    assert main(["extract", str(unsupported)]) == 1
    assert "unsupported steganography version" in capsys.readouterr().err.lower()


def test_cli_extract_rejects_path_traversal_filename(tmp_path, capsys):
    from app.services.steganography import embed_file

    carrier = tmp_path / "carrier.png"
    stego = tmp_path / "hidden.png"
    Image.new("RGB", (180, 180), color=(20, 30, 40)).save(carrier, format="PNG")
    stego.write_bytes(embed_file(carrier.read_bytes(), b"%PDF-1.7\n%%EOF", "../../outside.pdf")[0])

    assert main(["extract", str(stego)]) == 0
    captured = capsys.readouterr()
    assert (tmp_path / "outside.pdf").read_bytes() == b"%PDF-1.7\n%%EOF"
    assert not (tmp_path.parent / "outside.pdf").exists()
    assert "Recovered:" in captured.err


def test_api_to_cli_compatibility(tmp_path, capsys):
    from fastapi.testclient import TestClient
    from app.main import app

    carrier = tmp_path / "carrier.png"
    stego = tmp_path / "api-hidden.png"
    Image.new("RGB", (160, 160), color=(70, 80, 90)).save(carrier, format="PNG")

    response = TestClient(app).post(
        "/api/steganography/embed",
        files={"file": ("carrier.png", carrier.read_bytes(), "image/png")},
        data={"message": "created by website api"},
    )
    assert response.status_code == 200
    stego.write_bytes(response.content)

    assert main(["extract", "--json", str(stego)]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["secret_text"] == "created by website api"


def test_cli_analyze_all_tools_json_mocked(tmp_path, monkeypatch, capsys):
    from app.services import analysis

    carrier = tmp_path / "folder with spaces" / "suspicious.png"
    carrier.parent.mkdir()
    Image.new("RGB", (100, 100), color=(10, 20, 30)).save(carrier, format="PNG")
    original = carrier.read_bytes()

    class MockOrchestrator:
        def __init__(self):
            pass

        def analyze_carrier(self, file_bytes, filename, selected_tools=None):
            return {
                "tool_availability": {"exiftool": False, "zsteg": False, "steghide": False},
                "exiftool": {"status": "unavailable", "tool": "ExifTool", "message": "missing", "suspicious_indicators": [], "warnings": []},
                "zsteg": {"status": "unavailable", "tool": "zsteg", "message": "missing", "findings": [], "suspicious_indicators": []},
                "steghide": {"status": "unsupported_format", "tool": "Steghide", "message": "PNG unsupported", "embedded_data_detected": False, "suspicious_indicators": []},
                "risk_assessment": {"risk_level": "Unknown", "summary": "No tools available", "indicator_count": 0, "indicators": [], "tools_executed": [], "tools_unavailable": ["ExifTool", "zsteg"], "limitations": []},
            }

    monkeypatch.setattr(analysis, "ForensicOrchestrator", MockOrchestrator)

    assert main(["analyze", "--tool", "all", "--json", str(carrier)]) == 0
    captured = capsys.readouterr()
    result = json.loads(captured.out)
    assert result["input_filename"] == "suspicious.png"
    assert len(result["tools"]) == 3
    assert {tool["tool"] for tool in result["tools"]} == {"exiftool", "zsteg", "steghide"}
    assert captured.err.startswith("[+] Image validated:")
    assert carrier.read_bytes() == original


@pytest.mark.parametrize("tool", ["exiftool", "zsteg", "steghide"])
def test_cli_analyze_individual_tool_selection_mocked(tmp_path, monkeypatch, capsys, tool):
    from app.services import analysis

    carrier = tmp_path / f"{tool}.png"
    Image.new("RGB", (80, 80), color=(50, 60, 70)).save(carrier, format="PNG")

    class MockOrchestrator:
        def analyze_carrier(self, file_bytes, filename, selected_tools=None):
            assert selected_tools == [tool]
            return {
                "tool_availability": {tool: True},
                "exiftool": {"status": "success", "tag_count": 2, "suspicious_indicators": [], "warnings": []},
                "zsteg": {"status": "success", "findings": [], "suspicious_indicators": []},
                "steghide": {"status": "unsupported_format", "embedded_data_detected": False, "suspicious_indicators": []},
                "risk_assessment": {"risk_level": "Low", "summary": "No findings", "indicator_count": 0, "indicators": [], "tools_executed": [], "tools_unavailable": [], "limitations": []},
            }

    monkeypatch.setattr(analysis, "ForensicOrchestrator", MockOrchestrator)
    assert main(["analyze", str(carrier), "--tool", tool, "--json"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert [item["tool"] for item in result["tools"]] == [tool]


def test_cli_analyze_corrupt_and_unsupported_format(tmp_path, capsys):
    corrupt = tmp_path / "corrupt.png"
    unsupported = tmp_path / "document.txt"
    corrupt.write_bytes(b"not an image")
    unsupported.write_text("plain text", encoding="utf-8")

    assert main(["analyze", str(corrupt)]) == 2
    assert "corrupt" in capsys.readouterr().err.lower()
    assert main(["analyze", str(unsupported)]) == 2
    assert "supported" in capsys.readouterr().err.lower() or "image" in capsys.readouterr().err.lower()


def test_cli_analyze_normal_output_and_suspicious_finding(tmp_path, monkeypatch, capsys):
    from app.services import analysis

    carrier = tmp_path / "suspicious.png"
    Image.new("RGB", (80, 80), color=(40, 50, 60)).save(carrier, format="PNG")

    class MockOrchestrator:
        def analyze_carrier(self, file_bytes, filename, selected_tools=None):
            return {
                "tool_availability": {"exiftool": True, "zsteg": True, "steghide": True},
                "exiftool": {"status": "success", "tag_count": 3, "suspicious_indicators": [{"type": "Suspicious metadata", "severity": "high"}], "warnings": ["trailer data"]},
                "zsteg": {"status": "success", "findings": [], "suspicious_indicators": []},
                "steghide": {"status": "unsupported_format", "embedded_data_detected": False, "suspicious_indicators": []},
                "risk_assessment": {"risk_level": "High", "summary": "Suspicious", "indicator_count": 1, "indicators": [], "tools_executed": ["ExifTool"], "tools_unavailable": [], "limitations": []},
            }

    monkeypatch.setattr(analysis, "ForensicOrchestrator", MockOrchestrator)
    assert main(["analyze", str(carrier), "--tool", "all"]) == 0
    captured = capsys.readouterr()
    assert "[ExifTool]" in captured.out
    assert "Potential suspicious findings" in captured.out
    assert "[+] Analysis completed" in captured.out
