import io
import os
import struct
import zlib
import pytest
from PIL import Image
from fastapi.testclient import TestClient

from app.main import app
from app.services.steganography import (
    MAGIC_HEADER,
    PROTOCOL_VERSION_V1,
    EmptyPayloadError,
    IncorrectPasswordError,
    InvalidImageError,
    NoPayloadFoundError,
    PasswordRequiredError,
    PayloadCorruptedError,
    PayloadTooLargeError,
    UnsupportedFileTypeError,
    embed_file,
    embed_payload,
    embed_text,
    extract_payload,
    extract_text,
)

client = TestClient(app)


def create_test_png(width: int = 150, height: int = 150, mode: str = "RGB", color=(100, 140, 180)) -> bytes:
    """Helper to generate an in-memory PNG carrier."""
    img = Image.new(mode, (width, height), color=color)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


# 1. Hiding and extracting a TXT file
def test_hide_and_extract_txt_file():
    cover = create_test_png(120, 120)
    txt_content = b"Confidential system log: authorization approved."
    filename = "audit_report.txt"

    stego, meta = embed_file(cover, txt_content, filename)
    assert meta["payload_type"] == "file"
    assert meta["filename"] == filename

    res = extract_payload(stego)
    assert res["status"] == "success"
    assert res["payload_type"] == "file"
    assert res["filename"] == filename
    assert res["mime_type"] == "text/plain"
    assert res["file_bytes"] == txt_content
    assert res["checksum_verified"] is True


# 2. Hiding and extracting a PDF file
def test_hide_and_extract_pdf_file():
    cover = create_test_png(150, 150)
    pdf_content = b"%PDF-1.7\n1 0 obj\n<< /Title (Forensic Brief) >>\nendobj\n%%EOF"
    filename = "security_brief.pdf"

    stego, _ = embed_file(cover, pdf_content, filename)
    res = extract_payload(stego)

    assert res["status"] == "success"
    assert res["filename"] == filename
    assert res["mime_type"] == "application/pdf"
    assert res["file_bytes"] == pdf_content


# 3. Hiding and extracting a Python script
def test_hide_and_extract_python_script():
    cover = create_test_png(150, 150)
    py_content = b"import sys\n\ndef run_audit():\n    return 'Audit pass'\n"
    filename = "forensic_analyzer.py"

    stego, _ = embed_file(cover, py_content, filename)
    res = extract_payload(stego)

    assert res["status"] == "success"
    assert res["filename"] == filename
    assert res["mime_type"] == "text/x-python"
    assert res["file_bytes"] == py_content


# 4. Hiding and extracting a Bash script
def test_hide_and_extract_bash_script():
    cover = create_test_png(150, 150)
    sh_content = b"#!/usr/bin/env bash\necho 'Collecting kernel metrics...'\nexit 0\n"
    filename = "deploy_sensor.sh"

    stego, _ = embed_file(cover, sh_content, filename)
    res = extract_payload(stego)

    assert res["status"] == "success"
    assert res["filename"] == filename
    assert res["mime_type"] == "application/x-sh"
    assert res["file_bytes"] == sh_content


# 5. Correct preservation of filenames and extensions
def test_preservation_of_filenames_and_extensions():
    cover = create_test_png(100, 100)
    for fname in ["test1.txt", "doc.pdf", "script.py", "setup.sh"]:
        data = b"%PDF-1.7\n%%EOF" if fname.endswith(".pdf") else b"Some data"
        stego, _ = embed_file(cover, data, fname)
        res = extract_payload(stego)
        assert res["filename"] == fname
        assert res["filename"].endswith(fname.split(".")[-1])


# 6. Encrypted file recovery with the correct password (AES-256-GCM)
def test_encrypted_file_recovery_correct_password():
    cover = create_test_png(160, 160)
    py_content = b"# Top secret script\nSECRET_KEY = 'alpha-omega-99'\n"
    filename = "classified.py"
    password = "CorrectSuperSecurePassword123!"

    stego, meta = embed_file(cover, py_content, filename, password=password)
    assert meta["is_encrypted"] is True

    # Attempt extraction without password -> should raise PasswordRequiredError
    with pytest.raises(PasswordRequiredError):
        extract_payload(stego)

    # Extract with correct password -> success
    res = extract_payload(stego, password=password)
    assert res["status"] == "success"
    assert res["is_encrypted"] is True
    assert res["filename"] == filename
    assert res["file_bytes"] == py_content


# 7. Incorrect password rejection
def test_incorrect_password_rejection():
    cover = create_test_png(140, 140)
    content = b"Secret payload"
    password = "CorrectPassword123"

    stego, _ = embed_file(cover, content, "secret.txt", password=password)

    # Attempt with wrong password
    with pytest.raises(IncorrectPasswordError):
        extract_payload(stego, password="WrongPassword999")

    # API test for 403 Forbidden
    resp = client.post(
        "/api/steganography/extract",
        files={"file": ("stego.png", stego, "image/png")},
        data={"password": "WrongPassword999"},
    )
    assert resp.status_code == 403


# 8. Tampered encrypted payload rejection (AES-GCM tag mismatch or CRC mismatch)
def test_tampered_encrypted_payload_rejection():
    cover = create_test_png(140, 140)
    content = b"Payload with tamper detection"
    password = "PasswordA"

    stego, _ = embed_file(cover, content, "data.txt", password=password)

    # Tamper with an image pixel in the payload region
    img = Image.open(io.BytesIO(stego))
    pixels = img.load()
    px = pixels[30, 2]
    pixels[30, 2] = (px[0] ^ 1, px[1], px[2])
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    tampered_bytes = buf.getvalue()

    with pytest.raises(PayloadCorruptedError):
        extract_payload(tampered_bytes, password=password)


# 9. Oversized file rejection
def test_oversized_file_rejection():
    # 20x20 image: 400 pixels * 3 bits = 1200 bits = 150 bytes total capacity
    cover = create_test_png(20, 20)
    oversized = b"A" * 1000

    with pytest.raises(PayloadTooLargeError):
        embed_file(cover, oversized, "large.txt")

    # API test for 413
    resp = client.post(
        "/api/steganography/embed",
        files={
            "file": ("cover.png", cover, "image/png"),
            "payload_file": ("large.txt", oversized, "text/plain"),
        },
    )
    assert resp.status_code == 413


# 10. Payload exceeding image capacity (capacity estimation endpoint check)
def test_payload_exceeding_capacity_check():
    cover = create_test_png(30, 30)
    large_payload = b"X" * 1500

    resp = client.post(
        "/api/steganography/capacity",
        files={
            "file": ("cover.png", cover, "image/png"),
            "payload_file": ("test.py", large_payload, "text/x-python"),
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["fits_in_image"] is False
    assert data["payload_size_bytes"] == len(large_payload)


# 11. Unicode filenames preservation
def test_unicode_filenames_preservation():
    cover = create_test_png(150, 150)
    unicode_names = ["relatório_segurança.pdf", "测试脚本_v1.py", "αρχείο_δοκιμής.txt"]

    for u_name in unicode_names:
        content = b"%PDF-1.7\n%%EOF" if u_name.endswith(".pdf") else b"Unicode filename test payload"
        stego, _ = embed_file(cover, content, u_name)
        res = extract_payload(stego)
        assert res["filename"] == u_name
        assert res["file_bytes"] == content


# 12. Phase 2 text compatibility
def test_phase2_text_compatibility():
    # Construct a real Phase 2 (Version 1) packet manually to guarantee backward compatibility
    cover = create_test_png(80, 80)
    phase2_msg = "Phase 2 legacy text message compatibility test."
    msg_bytes = phase2_msg.encode("utf-8")
    crc = zlib.crc32(msg_bytes) & 0xFFFFFFFF
    header = struct.pack(">4sBBII", MAGIC_HEADER, PROTOCOL_VERSION_V1, 0, len(msg_bytes), crc)
    v1_packet = header + msg_bytes

    # Embed using raw bit writing
    img = Image.open(io.BytesIO(cover))
    pixels = img.load()
    width, height = img.size

    def bit_gen(data):
        for byte in data:
            for bit_pos in range(7, -1, -1):
                yield (byte >> bit_pos) & 1

    bits = bit_gen(v1_packet)
    done = False
    for y in range(height):
        for x in range(width):
            if done:
                break
            px = pixels[x, y]
            ch = [px[0], px[1], px[2]]
            for c in range(3):
                try:
                    b = next(bits)
                    ch[c] = (ch[c] & ~1) | b
                except StopIteration:
                    done = True
                    break
            pixels[x, y] = tuple(ch)
        if done:
            break

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    v1_stego = buf.getvalue()

    # Extract with Phase 3 extract_payload
    res = extract_payload(v1_stego)
    assert res["status"] == "success"
    assert res["version"] == 1
    assert res["payload_type"] == "text"
    assert res["secret_text"] == phase2_msg
    assert res["checksum_verified"] is True


# 13. Confirming extracted scripts are never executed
def test_extracted_scripts_are_never_executed(monkeypatch):
    import subprocess
    import sys

    # Spy on subprocess.run, subprocess.Popen, os.system
    executed = False

    def fake_subprocess(*args, **kwargs):
        nonlocal executed
        executed = True
        raise RuntimeError("CRITICAL: Subprocess execution attempt detected!")

    monkeypatch.setattr(subprocess, "run", fake_subprocess)
    monkeypatch.setattr(subprocess, "Popen", fake_subprocess)
    monkeypatch.setattr(os, "system", fake_subprocess)

    cover = create_test_png(150, 150)
    malicious_script = b"import os; os.system('echo Malicious code executed')\n"
    filename = "attack.py"

    stego, _ = embed_file(cover, malicious_script, filename)

    # Perform extraction via service
    res = extract_payload(stego)
    assert res["filename"] == filename
    assert res["file_bytes"] == malicious_script

    # Perform extraction via API
    api_resp = client.post(
        "/api/steganography/extract",
        files={"file": ("stego.png", stego, "image/png")},
    )
    assert api_resp.status_code == 200

    # Ensure no execution took place
    assert executed is False

