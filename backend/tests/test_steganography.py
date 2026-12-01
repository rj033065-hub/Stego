import io
import pytest
from PIL import Image
from fastapi.testclient import TestClient

from app.main import app
from app.services.steganography import (
    EmptyPayloadError,
    InvalidImageError,
    NoPayloadFoundError,
    PayloadCorruptedError,
    PayloadTooLargeError,
    calculate_capacity,
    embed_text,
    extract_text,
    validate_and_open_png,
)

client = TestClient(app)


def create_test_png(width: int = 100, height: int = 100, mode: str = "RGB", color=(120, 150, 180)) -> bytes:
    """Helper to generate an in-memory PNG image."""
    img = Image.new(mode, (width, height), color=color)
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return buffer.getvalue()


def create_test_rgba_png(width: int = 100, height: int = 100) -> bytes:
    """Helper to generate an in-memory RGBA PNG image with transparency."""
    img = Image.new("RGBA", (width, height), color=(100, 150, 200, 128))
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return buffer.getvalue()


# 1. Embedding and extracting a normal text message
def test_embed_and_extract_normal_text():
    cover_bytes = create_test_png(width=50, height=50)
    secret = "Classified cybersecurity forensic payload."

    stego_bytes, meta = embed_text(cover_bytes, secret)
    assert len(stego_bytes) > 0
    assert meta["payload_length_bytes"] == len(secret.encode("utf-8"))

    result = extract_text(stego_bytes)
    assert result["secret_text"] == secret
    assert result["checksum_verified"] is True
    assert result["payload_length_bytes"] == len(secret.encode("utf-8"))


# 1b. API test: embed and extract normal text
def test_api_embed_and_extract():
    cover_bytes = create_test_png(width=60, height=60)
    secret = "Top Secret: Operation Nightfall"

    # Embed via API
    embed_resp = client.post(
        "/api/steganography/embed",
        files={"file": ("test.png", cover_bytes, "image/png")},
        data={"message": secret},
    )
    assert embed_resp.status_code == 200
    assert embed_resp.headers["content-type"] == "image/png"
    stego_png = embed_resp.content

    # Extract via API
    extract_resp = client.post(
        "/api/steganography/extract",
        files={"file": ("stego.png", stego_png, "image/png")},
    )
    assert extract_resp.status_code == 200
    data = extract_resp.json()
    assert data["secret_text"] == secret
    assert data["checksum_verified"] is True


# 2. Embedding and extracting Unicode text
def test_embed_and_extract_unicode():
    cover_bytes = create_test_png(width=80, height=80)
    unicode_secret = "🔐 Cyber Forensics: 🚀 密码 🕵️‍♂️ Привет мир • Ελληνικά • Café & ñoño"

    stego_bytes, _ = embed_text(cover_bytes, unicode_secret)
    result = extract_text(stego_bytes)

    assert result["secret_text"] == unicode_secret
    assert result["checksum_verified"] is True


# 3. Empty message handling
def test_empty_message_handling():
    cover_bytes = create_test_png(width=50, height=50)

    with pytest.raises(EmptyPayloadError):
        embed_text(cover_bytes, "")

    # API test
    resp = client.post(
        "/api/steganography/embed",
        files={"file": ("test.png", cover_bytes, "image/png")},
        data={"message": ""},
    )
    assert resp.status_code == 400


# 4. Invalid image handling
def test_invalid_image_handling():
    invalid_bytes = b"This is a text file pretending to be a PNG"

    with pytest.raises(InvalidImageError):
        embed_text(invalid_bytes, "Hello")

    with pytest.raises(InvalidImageError):
        extract_text(invalid_bytes)

    # API test
    resp = client.post(
        "/api/steganography/embed",
        files={"file": ("fake.png", invalid_bytes, "image/png")},
        data={"message": "test"},
    )
    assert resp.status_code == 400

    resp2 = client.post(
        "/api/steganography/extract",
        files={"file": ("fake.png", invalid_bytes, "image/png")},
    )
    assert resp2.status_code == 400


# 5. Oversized payload rejection
def test_oversized_payload_rejection():
    # 10x10 image = 100 pixels * 3 bits = 300 bits = 37 bytes. Minus 14 byte header = 23 bytes capacity.
    cover_bytes = create_test_png(width=10, height=10)
    oversized_secret = "A" * 50  # 50 bytes > 23 bytes capacity

    with pytest.raises(PayloadTooLargeError):
        embed_text(cover_bytes, oversized_secret)

    # API test
    resp = client.post(
        "/api/steganography/embed",
        files={"file": ("small.png", cover_bytes, "image/png")},
        data={"message": oversized_secret},
    )
    assert resp.status_code == 413


# 6. Image without a hidden message
def test_image_without_hidden_message():
    plain_image = create_test_png(width=50, height=50)

    with pytest.raises(NoPayloadFoundError):
        extract_text(plain_image)

    # API test
    resp = client.post(
        "/api/steganography/extract",
        files={"file": ("clean.png", plain_image, "image/png")},
    )
    assert resp.status_code == 404


# 7. Corrupted payload detection (tampered LSB bits fail CRC32)
def test_corrupted_payload_detection():
    cover_bytes = create_test_png(width=60, height=60)
    secret = "Integrity is crucial in steganography."

    stego_bytes, _ = embed_text(cover_bytes, secret)

    # Tamper with stego image pixel data
    img = Image.open(io.BytesIO(stego_bytes))
    pixels = img.load()
    # Flip bit on a pixel located well within the payload body (after 14 byte header = 112 bits / 3 ≈ pixel 38)
    px = pixels[10, 5]
    # Flip the lowest bit of red channel
    tampered_px = (px[0] ^ 1, px[1], px[2])
    pixels[10, 5] = tampered_px

    tampered_buffer = io.BytesIO()
    img.save(tampered_buffer, format="PNG")
    tampered_bytes = tampered_buffer.getvalue()

    with pytest.raises(PayloadCorruptedError):
        extract_text(tampered_bytes)

    # API test
    resp = client.post(
        "/api/steganography/extract",
        files={"file": ("tampered.png", tampered_bytes, "image/png")},
    )
    assert resp.status_code == 422


# 8. Capacity estimation
def test_capacity_estimation():
    width, height = 120, 80
    cover_bytes = create_test_png(width=width, height=height)

    img = validate_and_open_png(cover_bytes)
    info = calculate_capacity(img)

    expected_pixels = width * height
    expected_bits = expected_pixels * 3
    expected_total_bytes = expected_bits // 8
    expected_payload = expected_total_bytes - 176

    assert info["total_pixels"] == expected_pixels
    assert info["total_capacity_bytes"] == expected_total_bytes
    assert info["max_payload_bytes"] == expected_payload
    assert "KB" in info["formatted_capacity"] or "B" in info["formatted_capacity"]

    # API test
    resp = client.post(
        "/api/steganography/capacity",
        files={"file": ("test.png", cover_bytes, "image/png")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["width"] == width
    assert data["height"] == height
    assert data["max_payload_bytes"] == expected_payload


# 9. Confirming the original image is not modified
def test_original_image_not_modified():
    cover_bytes = create_test_png(width=50, height=50)
    cover_copy = bytes(cover_bytes)

    secret = "Test immutability of original image bytes."
    stego_bytes, _ = embed_text(cover_bytes, secret)

    # Verify original bytes remain exactly untouched byte-for-byte
    assert cover_bytes == cover_copy
    # Verify stego bytes are different from cover bytes
    assert stego_bytes != cover_bytes


# 10. RGBA transparency preservation
def test_rgba_transparency_preserved():
    rgba_bytes = create_test_rgba_png(width=50, height=50)
    secret = "RGBA alpha channel test"

    stego_bytes, meta = embed_text(rgba_bytes, secret)
    assert meta["mode"] == "RGBA"

    # Verify stego image retains RGBA mode and alpha channel
    stego_img = Image.open(io.BytesIO(stego_bytes))
    assert stego_img.mode == "RGBA"
    # Alpha channel of pixel (0,0) should remain 128
    assert stego_img.getpixel((0, 0))[3] == 128

    # Verify extraction succeeds
    result = extract_text(stego_bytes)
    assert result["secret_text"] == secret

