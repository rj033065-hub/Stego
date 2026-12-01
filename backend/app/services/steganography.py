import io
import json
import os
import struct
import zlib
from typing import Dict, Any, Tuple, Optional
from PIL import Image
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

# Steganography Protocol Constants
MAGIC_HEADER = b"STEG"
PROTOCOL_VERSION_V1 = 1
PROTOCOL_VERSION_V2 = 2

# Version 1 Fixed Header: 4 (Magic) + 1 (Version) + 1 (Flags) + 4 (Length) + 4 (CRC32) = 14 bytes
V1_HEADER_SIZE = 14

# Version 2 Fixed Preamble: 4 (Magic) + 1 (Version) + 1 (Flags) + 2 (MetaLen) + 4 (PayloadLen) + 4 (CRC32) = 16 bytes
V2_PREAMBLE_SIZE = 16

FLAGS_TYPE_TEXT = 0
FLAGS_TYPE_FILE = 1

MAX_IMAGE_DIMENSION = 8192
MAX_FILE_SIZE_BYTES = 25 * 1024 * 1024  # 25 MB

ALLOWED_FILE_EXTENSIONS = {".txt", ".pdf", ".py", ".sh"}
MIME_TYPE_MAP = {
    ".txt": "text/plain",
    ".pdf": "application/pdf",
    ".py": "text/x-python",
    ".sh": "application/x-sh",
}

KDF_ITERATIONS = 100_000


class SteganographyError(Exception):
    """Base exception for steganography errors."""
    pass


class InvalidImageError(SteganographyError):
    """Raised when an uploaded file is not a valid PNG image."""
    pass


class PayloadTooLargeError(SteganographyError):
    """Raised when payload exceeds available capacity."""
    pass


class PayloadCorruptedError(SteganographyError):
    """Raised when header is invalid or CRC checksum mismatches."""
    pass


class NoPayloadFoundError(SteganographyError):
    """Raised when no valid steganography signature is found."""
    pass


class EmptyPayloadError(SteganographyError):
    """Raised when secret payload is empty."""
    pass


class UnsupportedFileTypeError(SteganographyError):
    """Raised when an uploaded payload file is not supported."""
    pass


class PasswordRequiredError(SteganographyError):
    """Raised when an encrypted payload is accessed without a password."""
    pass


class IncorrectPasswordError(SteganographyError):
    """Raised when an incorrect password is provided or ciphertext authentication fails."""
    pass


def format_bytes_human(num_bytes: int) -> str:
    """Format bytes into human-readable string (e.g. 1.2 KB, 3.4 MB)."""
    if num_bytes < 0:
        return "0 B"
    for unit in ["B", "KB", "MB", "GB"]:
        if num_bytes < 1024.0 or unit == "GB":
            if unit == "B":
                return f"{num_bytes} {unit}"
            return f"{num_bytes / 1024.0:.2f} {unit}"
        num_bytes /= 1024.0
    return f"{num_bytes:.2f} GB"


def sanitize_filename(filename: str) -> str:
    """Clean filename to prevent path traversal while preserving Unicode characters."""
    if not filename:
        return "payload.bin"
    # Normalize both separator styles before taking only the final path component.
    basename = filename.replace("\\", "/").split("/")[-1].strip()
    # NUL and control characters are invalid or unsafe in filenames.
    basename = "".join(ch for ch in basename if ch >= " " and ch not in '<>"|:*?')
    basename = basename.rstrip(" .")
    if not basename or basename in (".", ".."):
        return "payload.bin"
    if len(basename) > 255:
        stem, ext = os.path.splitext(basename)
        basename = stem[:255 - len(ext)] + ext
    return basename


def validate_file_payload(filename: str, file_bytes: bytes) -> str:
    """Validate file extension and file contents. Returns detected MIME type."""
    if not file_bytes:
        raise EmptyPayloadError("Payload file cannot be empty.")

    clean_name = sanitize_filename(filename)
    _, ext = os.path.splitext(clean_name.lower())

    if ext not in ALLOWED_FILE_EXTENSIONS:
        raise UnsupportedFileTypeError(
            f"Unsupported file type '{ext}'. Supported extensions are: {', '.join(sorted(ALLOWED_FILE_EXTENSIONS))}."
        )

    # Content signature check for PDF
    if ext == ".pdf":
        if len(file_bytes) < 5 or not file_bytes.startswith(b"%PDF-"):
            raise UnsupportedFileTypeError("File has .pdf extension but lacks a valid PDF header signature (%PDF-).")

    return MIME_TYPE_MAP.get(ext, "application/octet-stream")


def validate_and_open_png(image_bytes: bytes) -> Image.Image:
    """
    Validate that bytes represent a valid PNG image and return a PIL Image in RGB or RGBA mode.
    Does not modify or mutate the original bytes.
    """
    if not image_bytes:
        raise InvalidImageError("Image data is empty.")

    if len(image_bytes) > MAX_FILE_SIZE_BYTES:
        raise InvalidImageError(f"Image exceeds maximum allowed size of {MAX_FILE_SIZE_BYTES // (1024 * 1024)} MB.")

    PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
    if not image_bytes.startswith(PNG_SIGNATURE):
        raise InvalidImageError("Uploaded file is not a valid PNG image (invalid signature).")

    try:
        img = Image.open(io.BytesIO(image_bytes))
        img.verify()
    except Exception as e:
        raise InvalidImageError(f"Corrupted or invalid PNG image: {str(e)}")

    img = Image.open(io.BytesIO(image_bytes))

    if img.format != "PNG":
        raise InvalidImageError(f"Expected PNG format, but found '{img.format}'.")

    width, height = img.size
    if width <= 0 or height <= 0:
        raise InvalidImageError("Invalid image dimensions.")

    if width > MAX_IMAGE_DIMENSION or height > MAX_IMAGE_DIMENSION:
        raise InvalidImageError(
            f"Image dimensions ({width}x{height}) exceed maximum allowed limit of {MAX_IMAGE_DIMENSION}x{MAX_IMAGE_DIMENSION}."
        )

    if img.mode not in ("RGB", "RGBA"):
        img = img.convert("RGBA" if "A" in img.getbands() or img.info.get("transparency") is not None else "RGB")

    return img


def calculate_capacity(
    img: Image.Image,
    payload_size_bytes: int = 0,
    is_encrypted: bool = False,
    is_file: bool = False,
    filename: Optional[str] = None,
) -> Dict[str, Any]:
    """Calculate the steganographic payload capacity for an image."""
    width, height = img.size
    total_pixels = width * height
    total_bits_available = total_pixels * 3  # RGB channels
    total_bytes_available = total_bits_available // 8

    # Base overhead estimation for Version 2:
    # 16 bytes preamble + JSON metadata overhead (~120 bytes unencrypted, ~220 bytes encrypted)
    fn_len = len(filename.encode("utf-8")) if filename else 10
    estimated_meta_len = 150 + fn_len + (120 if is_encrypted else 0)
    overhead_bytes = V2_PREAMBLE_SIZE + estimated_meta_len

    max_payload_bytes = max(0, total_bytes_available - overhead_bytes)
    total_needed = payload_size_bytes + overhead_bytes if payload_size_bytes > 0 else 0
    fits = (total_needed <= total_bytes_available) if payload_size_bytes > 0 else True
    remaining_bytes = max(0, total_bytes_available - total_needed)

    return {
        "width": width,
        "height": height,
        "total_pixels": total_pixels,
        "channels_used": 3,
        "mode": img.mode,
        "header_overhead_bytes": overhead_bytes,
        "total_capacity_bytes": total_bytes_available,
        "max_payload_bytes": max_payload_bytes,
        "formatted_capacity": format_bytes_human(max_payload_bytes),
        "formatted_total_capacity": format_bytes_human(total_bytes_available),
        "payload_size_bytes": payload_size_bytes,
        "formatted_payload_size": format_bytes_human(payload_size_bytes),
        "fits_in_image": fits,
        "remaining_bytes": remaining_bytes,
        "formatted_remaining_bytes": format_bytes_human(remaining_bytes),
    }


def estimate_capacity_from_bytes(
    image_bytes: bytes,
    payload_size_bytes: int = 0,
    is_encrypted: bool = False,
    is_file: bool = False,
    filename: Optional[str] = None,
) -> Dict[str, Any]:
    """Estimate capacity directly from raw image bytes."""
    img = validate_and_open_png(image_bytes)
    return calculate_capacity(
        img,
        payload_size_bytes=payload_size_bytes,
        is_encrypted=is_encrypted,
        is_file=is_file,
        filename=filename,
    )


def _encrypt_payload(
    plaintext_bytes: bytes,
    password: str,
    meta_dict: Dict[str, Any],
) -> Tuple[bytes, Dict[str, Any]]:
    """Encrypt payload using AES-256-GCM with key derived from PBKDF2-HMAC-SHA256."""
    salt = os.urandom(16)
    nonce = os.urandom(12)

    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=KDF_ITERATIONS,
    )
    key = kdf.derive(password.encode("utf-8"))

    meta_dict["is_encrypted"] = True
    meta_dict["encryption"] = {
        "algorithm": "AES-256-GCM",
        "kdf": "PBKDF2-HMAC-SHA256",
        "iterations": KDF_ITERATIONS,
        "salt": salt.hex(),
        "nonce": nonce.hex(),
    }

    meta_bytes = json.dumps(meta_dict, separators=(",", ":")).encode("utf-8")
    aesgcm = AESGCM(key)
    # Ciphertext with appended 16-byte tag, binding metadata via associated_data
    ciphertext = aesgcm.encrypt(nonce, plaintext_bytes, associated_data=meta_bytes)

    return ciphertext, meta_dict


def _decrypt_payload(
    ciphertext: bytes,
    password: Optional[str],
    meta_dict: Dict[str, Any],
    meta_bytes: bytes,
) -> bytes:
    """Decrypt and authenticate payload using AES-256-GCM."""
    if not password:
        raise PasswordRequiredError("This carrier contains an encrypted payload. A password is required to extract.")

    enc_info = meta_dict.get("encryption", {})
    salt_hex = enc_info.get("salt")
    nonce_hex = enc_info.get("nonce")
    iterations = enc_info.get("iterations", KDF_ITERATIONS)

    if not salt_hex or not nonce_hex:
        raise PayloadCorruptedError("Corrupted encryption metadata: missing salt or nonce.")

    try:
        salt = bytes.fromhex(salt_hex)
        nonce = bytes.fromhex(nonce_hex)
    except ValueError:
        raise PayloadCorruptedError("Invalid hex encoding in encryption metadata.")

    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=iterations,
    )
    key = kdf.derive(password.encode("utf-8"))

    aesgcm = AESGCM(key)
    try:
        plaintext = aesgcm.decrypt(nonce, ciphertext, associated_data=meta_bytes)
        return plaintext
    except Exception:
        raise IncorrectPasswordError("Authentication failed: incorrect password or corrupted ciphertext.")


def embed_payload(
    image_bytes: bytes,
    payload_bytes: bytes,
    payload_type: str = "text",
    filename: Optional[str] = None,
    mime_type: Optional[str] = None,
    password: Optional[str] = None,
) -> Tuple[bytes, Dict[str, Any]]:
    """
    Embed an arbitrary binary payload or text message into a PNG image using Version 2 protocol.
    Supports optional AES-256-GCM encryption.
    """
    if not payload_bytes:
        raise EmptyPayloadError("Secret payload cannot be empty.")

    img = validate_and_open_png(image_bytes)
    width, height = img.size
    total_bytes_available = (width * height * 3) // 8

    # Build metadata dictionary
    meta_dict: Dict[str, Any] = {
        "payload_type": payload_type,
        "is_encrypted": False,
        "filename": sanitize_filename(filename) if filename else None,
        "mime_type": mime_type or ("text/plain" if payload_type == "text" else "application/octet-stream"),
        "raw_size": len(payload_bytes),
    }

    # Encrypt if password provided
    is_encrypted = bool(password and len(password.strip()) > 0)
    if is_encrypted:
        final_payload, meta_dict = _encrypt_payload(payload_bytes, password.strip(), meta_dict)
    else:
        final_payload = payload_bytes

    meta_bytes = json.dumps(meta_dict, separators=(",", ":")).encode("utf-8")
    meta_len = len(meta_bytes)
    payload_len = len(final_payload)

    total_packet_len = V2_PREAMBLE_SIZE + meta_len + payload_len
    if total_packet_len > total_bytes_available:
        raise PayloadTooLargeError(
            f"Payload total size ({format_bytes_human(total_packet_len)}) exceeds carrier capacity "
            f"({format_bytes_human(total_bytes_available)})."
        )

    # Flags byte: bit 0: is_file (1) / text (0); bit 1: is_encrypted (1) / plain (0)
    flags = (FLAGS_TYPE_FILE if payload_type == "file" else FLAGS_TYPE_TEXT)
    if is_encrypted:
        flags |= 0x02

    # CRC32 of meta + final_payload
    crc = zlib.crc32(meta_bytes + final_payload) & 0xFFFFFFFF

    # Pack Version 2 preamble:
    # 4s (MAGIC), B (VERSION=2), B (FLAGS), H (META_LEN), I (PAYLOAD_LEN), I (CRC32)
    preamble = struct.pack(">4sBBHII", MAGIC_HEADER, PROTOCOL_VERSION_V2, flags, meta_len, payload_len, crc)
    full_packet = preamble + meta_bytes + final_payload

    # Write bits into RGB LSBs
    def bit_generator(data: bytes):
        for byte in data:
            for bit_pos in range(7, -1, -1):
                yield (byte >> bit_pos) & 1

    bits = bit_generator(full_packet)
    pixels = img.load()
    has_alpha = img.mode == "RGBA"

    done = False
    bits_written = 0
    for y in range(height):
        for x in range(width):
            if done:
                break
            px = pixels[x, y]
            channels = [px[0], px[1], px[2]]
            for c_idx in range(3):
                try:
                    b = next(bits)
                    channels[c_idx] = (channels[c_idx] & ~1) | b
                    bits_written += 1
                except StopIteration:
                    done = True
                    break
            if has_alpha:
                pixels[x, y] = (channels[0], channels[1], channels[2], px[3])
            else:
                pixels[x, y] = (channels[0], channels[1], channels[2])
        if done:
            break

    out_buffer = io.BytesIO()
    img.save(out_buffer, format="PNG", optimize=False)
    stego_bytes = out_buffer.getvalue()

    result_meta = {
        "payload_type": payload_type,
        "is_encrypted": is_encrypted,
        "filename": meta_dict.get("filename"),
        "mime_type": meta_dict.get("mime_type"),
        "raw_size": len(payload_bytes),
        "packet_size": total_packet_len,
        "bits_written": bits_written,
        "crc32": f"{crc:08X}",
        "width": width,
        "height": height,
        "mode": img.mode,
    }

    return stego_bytes, result_meta


def embed_text(image_bytes: bytes, secret_text: str, password: Optional[str] = None) -> Tuple[bytes, Dict[str, Any]]:
    """Embed text using Version 2 (or backward compatible text)."""
    if not secret_text:
        raise EmptyPayloadError("Secret message cannot be empty.")

    payload_bytes = secret_text.encode("utf-8")
    stego_bytes, meta = embed_payload(
        image_bytes=image_bytes,
        payload_bytes=payload_bytes,
        payload_type="text",
        filename=None,
        mime_type="text/plain",
        password=password,
    )
    meta["payload_length_bytes"] = len(payload_bytes)
    meta["formatted_payload_length"] = format_bytes_human(len(payload_bytes))
    return stego_bytes, meta


def embed_file(
    image_bytes: bytes,
    file_bytes: bytes,
    filename: str,
    password: Optional[str] = None,
) -> Tuple[bytes, Dict[str, Any]]:
    """Embed a supported file (.txt, .pdf, .py, .sh) with optional AES-256-GCM encryption."""
    mime_type = validate_file_payload(filename, file_bytes)
    return embed_payload(
        image_bytes=image_bytes,
        payload_bytes=file_bytes,
        payload_type="file",
        filename=filename,
        mime_type=mime_type,
        password=password,
    )


def extract_payload(image_bytes: bytes, password: Optional[str] = None) -> Dict[str, Any]:
    """
    Extract payload from a stego PNG image.
    Fully backward compatible with Version 1 (Phase 2 plain text) and Version 2 (Phase 3 binary/encrypted).
    """
    img = validate_and_open_png(image_bytes)
    width, height = img.size
    pixels = img.load()

    def extract_bits():
        for y in range(height):
            for x in range(width):
                px = pixels[x, y]
                yield px[0] & 1
                yield px[1] & 1
                yield px[2] & 1

    bit_gen = extract_bits()

    def read_bytes(count: int) -> bytes:
        result = bytearray()
        for _ in range(count):
            byte_val = 0
            for _ in range(8):
                try:
                    bit = next(bit_gen)
                except StopIteration:
                    raise PayloadCorruptedError("Premature end of image data while reading payload.")
                byte_val = (byte_val << 1) | bit
            result.append(byte_val)
        return bytes(result)

    # 1. Read first 5 bytes: Magic (4) + Version (1)
    sig_and_ver = read_bytes(5)
    magic, version = struct.unpack(">4sB", sig_and_ver)

    if magic != MAGIC_HEADER:
        raise NoPayloadFoundError("No valid steganographic message signature detected in this image.")

    # 2. Version 1 Handling (Phase 2 backward compatibility)
    if version == PROTOCOL_VERSION_V1:
        # Next 9 bytes: Flags (1) + PayloadLen (4) + CRC32 (4)
        v1_rest = read_bytes(9)
        flags, payload_len, expected_crc = struct.unpack(">BII", v1_rest)

        total_bytes_available = (width * height * 3) // 8
        if payload_len > total_bytes_available - V1_HEADER_SIZE:
            raise PayloadCorruptedError(f"Corrupted header: indicated payload length ({payload_len}) exceeds capacity.")

        raw_payload = read_bytes(payload_len)
        actual_crc = zlib.crc32(raw_payload) & 0xFFFFFFFF
        if actual_crc != expected_crc:
            raise PayloadCorruptedError(
                f"Payload integrity check failed: CRC32 mismatch (expected {expected_crc:08X}, got {actual_crc:08X})."
            )

        try:
            secret_text = raw_payload.decode("utf-8")
        except UnicodeDecodeError as e:
            raise PayloadCorruptedError(f"Failed to decode payload as valid UTF-8 text: {str(e)}")

        return {
            "status": "success",
            "version": 1,
            "payload_type": "text",
            "is_encrypted": False,
            "secret_text": secret_text,
            "filename": None,
            "mime_type": "text/plain",
            "payload_length_bytes": payload_len,
            "formatted_payload_length": format_bytes_human(payload_len),
            "crc32": f"{actual_crc:08X}",
            "checksum_verified": True,
            "image_dimensions": f"{width}x{height}",
            "file_bytes": None,
        }

    # 3. Version 2 Handling (Phase 3 binary, file, and encryption support)
    if version == PROTOCOL_VERSION_V2:
        # Next 11 bytes: Flags (1) + MetaLen (2) + PayloadLen (4) + CRC32 (4)
        v2_rest = read_bytes(11)
        flags, meta_len, payload_len, expected_crc = struct.unpack(">BHII", v2_rest)

        total_bytes_available = (width * height * 3) // 8
        if (V2_PREAMBLE_SIZE + meta_len + payload_len) > total_bytes_available:
            raise PayloadCorruptedError("Corrupted header: packet size exceeds total image capacity.")

        meta_bytes = read_bytes(meta_len)
        raw_payload = read_bytes(payload_len)

        # Verify CRC32 of meta + payload
        actual_crc = zlib.crc32(meta_bytes + raw_payload) & 0xFFFFFFFF
        if actual_crc != expected_crc:
            raise PayloadCorruptedError(
                f"Payload integrity check failed: CRC32 mismatch (expected {expected_crc:08X}, got {actual_crc:08X}). "
                "Data has been altered or corrupted."
            )

        try:
            meta_dict = json.loads(meta_bytes.decode("utf-8"))
        except Exception:
            raise PayloadCorruptedError("Malformed metadata header in carrier packet.")

        is_encrypted = meta_dict.get("is_encrypted", False)
        payload_type = meta_dict.get("payload_type", "text")
        filename = meta_dict.get("filename")
        mime_type = meta_dict.get("mime_type")
        if payload_type not in ("text", "file"):
            raise PayloadCorruptedError("Malformed metadata: unsupported payload type.")
        if not isinstance(is_encrypted, bool):
            raise PayloadCorruptedError("Malformed metadata: invalid encryption flag.")

        # Decrypt if encrypted
        if is_encrypted:
            plaintext_bytes = _decrypt_payload(raw_payload, password, meta_dict, meta_bytes)
        else:
            plaintext_bytes = raw_payload

        secret_text = None
        file_bytes = None

        if payload_type == "text":
            try:
                secret_text = plaintext_bytes.decode("utf-8")
            except UnicodeDecodeError as e:
                raise PayloadCorruptedError(f"Failed to decode text payload as UTF-8: {str(e)}")
        else:
            if not isinstance(filename, str) or not filename:
                raise PayloadCorruptedError("Malformed metadata: file payload filename is missing.")
            filename = sanitize_filename(filename)
            try:
                mime_type = validate_file_payload(filename, plaintext_bytes)
            except (EmptyPayloadError, UnsupportedFileTypeError) as exc:
                raise PayloadCorruptedError(str(exc)) from exc
            file_bytes = plaintext_bytes

        return {
            "status": "success",
            "version": 2,
            "payload_type": payload_type,
            "is_encrypted": is_encrypted,
            "secret_text": secret_text,
            "filename": filename,
            "mime_type": mime_type,
            "payload_length_bytes": len(plaintext_bytes),
            "formatted_payload_length": format_bytes_human(len(plaintext_bytes)),
            "crc32": f"{actual_crc:08X}",
            "checksum_verified": True,
            "image_dimensions": f"{width}x{height}",
            "file_bytes": file_bytes,
        }

    raise PayloadCorruptedError(f"Unsupported steganography version ({version}).")


def extract_text(image_bytes: bytes, password: Optional[str] = None) -> Dict[str, Any]:
    """Compatibility wrapper that extracts text messages (Phase 2 interface)."""
    result = extract_payload(image_bytes, password=password)
    return result
