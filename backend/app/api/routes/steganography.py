import base64
from typing import Optional
from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from fastapi.responses import Response

from app.schemas.steganography import CapacityResponse, ExtractResponse
from app.services.steganography import (
    EmptyPayloadError,
    IncorrectPasswordError,
    InvalidImageError,
    NoPayloadFoundError,
    PasswordRequiredError,
    PayloadCorruptedError,
    PayloadTooLargeError,
    UnsupportedFileTypeError,
    embed_file,
    embed_text,
    estimate_capacity_from_bytes,
    extract_payload,
    sanitize_filename,
)

router = APIRouter(prefix="/steganography", tags=["Steganography"])


@router.post(
    "/capacity",
    response_model=CapacityResponse,
    status_code=status.HTTP_200_OK,
    summary="Estimate Steganography Capacity",
    description="Analyze a carrier PNG image and evaluate whether a text or file payload fits.",
)
async def get_capacity_post(
    file: UploadFile = File(..., description="Carrier PNG image"),
    payload_file: Optional[UploadFile] = File(None, description="Optional candidate file to test"),
    message: Optional[str] = Form(None, description="Optional text message to test"),
    is_encrypted: Optional[bool] = Form(False, description="Whether encryption overhead applies"),
) -> CapacityResponse:
    try:
        image_bytes = await file.read()

        payload_size = 0
        is_file = False
        filename = None

        if payload_file and payload_file.filename:
            file_bytes = await payload_file.read()
            payload_size = len(file_bytes)
            is_file = True
            filename = payload_file.filename
        elif message:
            payload_size = len(message.encode("utf-8"))

        capacity_info = estimate_capacity_from_bytes(
            image_bytes=image_bytes,
            payload_size_bytes=payload_size,
            is_encrypted=bool(is_encrypted),
            is_file=is_file,
            filename=filename,
        )
        return CapacityResponse(**capacity_info)
    except InvalidImageError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while analyzing image capacity.",
        )


@router.get(
    "/capacity",
    response_model=CapacityResponse,
    status_code=status.HTTP_200_OK,
    summary="Estimate Steganography Capacity (GET fallback)",
    include_in_schema=False,
)
async def get_capacity_get(file: UploadFile = File(...)) -> CapacityResponse:
    return await get_capacity_post(file=file)


@router.post(
    "/embed",
    status_code=status.HTTP_200_OK,
    summary="Embed Secret Text or File into PNG",
    description="Embeds text or a supported file (.txt, .pdf, .py, .sh) with optional AES-256-GCM encryption.",
    responses={
        200: {
            "content": {"image/png": {}},
            "description": "Stego-carrier PNG image containing the hidden payload.",
        },
        400: {"description": "Invalid image, unsupported file, or empty payload."},
        413: {"description": "Payload exceeds image capacity."},
    },
)
async def embed_message(
    file: UploadFile = File(..., description="Cover PNG image"),
    message: Optional[str] = Form(None, description="Secret text message (for text mode)"),
    payload_file: Optional[UploadFile] = File(None, description="Secret file (.txt, .pdf, .py, .sh)"),
    password: Optional[str] = Form(None, description="Optional AES-256-GCM password"),
):
    try:
        image_bytes = await file.read()

        has_file = payload_file is not None and bool(payload_file.filename)
        has_text = message is not None and len(message.strip()) > 0

        if not has_file and not has_text:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Must provide either a text message or an uploaded file payload.",
            )

        if has_file and payload_file:
            file_bytes = await payload_file.read()
            stego_png_bytes, metadata = embed_file(
                image_bytes=image_bytes,
                file_bytes=file_bytes,
                filename=payload_file.filename or "payload.bin",
                password=password,
            )
        else:
            stego_png_bytes, metadata = embed_text(
                image_bytes=image_bytes,
                secret_text=message or "",
                password=password,
            )

        orig_filename = sanitize_filename(file.filename or "carrier.png")
        stem = orig_filename[:-4] if orig_filename.lower().endswith(".png") else orig_filename
        filename = sanitize_filename(f"stego_{stem}.png")
        ascii_filename = filename.encode("ascii", "replace").decode("ascii")

        headers = {
            "Content-Disposition": f'attachment; filename="{ascii_filename}"',
            "X-Payload-Type": metadata.get("payload_type", "text"),
            "X-Is-Encrypted": str(metadata.get("is_encrypted", False)).lower(),
            "X-Payload-CRC32": metadata.get("crc32", ""),
        }
        if metadata.get("filename"):
            headers["X-Original-Filename"] = metadata["filename"]

        return Response(
            content=stego_png_bytes,
            media_type="image/png",
            headers=headers,
        )
    except (InvalidImageError, EmptyPayloadError, UnsupportedFileTypeError) as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except PayloadTooLargeError as e:
        raise HTTPException(status_code=status.HTTP_413_CONTENT_TOO_LARGE, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while embedding secret data.",
        )


@router.post(
    "/extract",
    response_model=ExtractResponse,
    status_code=status.HTTP_200_OK,
    summary="Extract Secret Text or File from PNG",
    description="Extracts and verifies payload from stego PNG with support for text, files, and AES-256-GCM.",
    responses={
        200: {"description": "Successfully extracted and verified payload."},
        400: {"description": "Invalid image format."},
        401: {"description": "Password required for encrypted payload."},
        403: {"description": "Incorrect password or authentication failed."},
        404: {"description": "No valid steganographic message found in carrier."},
        422: {"description": "Payload integrity verification failed or corrupted."},
    },
)
async def extract_message(
    file: UploadFile = File(..., description="Stego PNG image to analyze"),
    password: Optional[str] = Form(None, description="Optional password for encrypted payloads"),
) -> ExtractResponse:
    try:
        image_bytes = await file.read()
        result = extract_payload(image_bytes, password=password)

        file_b64 = None
        if result.get("file_bytes"):
            file_b64 = base64.b64encode(result["file_bytes"]).decode("utf-8")

        return ExtractResponse(
            status=result["status"],
            version=result["version"],
            payload_type=result["payload_type"],
            is_encrypted=result["is_encrypted"],
            secret_text=result["secret_text"],
            filename=result["filename"],
            mime_type=result["mime_type"],
            payload_length_bytes=result["payload_length_bytes"],
            formatted_payload_length=result["formatted_payload_length"],
            crc32=result["crc32"],
            checksum_verified=result["checksum_verified"],
            image_dimensions=result["image_dimensions"],
            file_data_base64=file_b64,
        )
    except InvalidImageError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except NoPayloadFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except PasswordRequiredError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))
    except IncorrectPasswordError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except PayloadCorruptedError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while extracting secret data.",
        )


@router.post(
    "/extract/download",
    status_code=status.HTTP_200_OK,
    summary="Download Extracted File Directly",
    description="Extracts payload and streams the recovered file directly with original filename and MIME type.",
)
async def download_extracted_file(
    file: UploadFile = File(..., description="Stego PNG image to analyze"),
    password: Optional[str] = Form(None, description="Optional password if encrypted"),
):
    try:
        image_bytes = await file.read()
        result = extract_payload(image_bytes, password=password)

        if result.get("payload_type") == "file" and result.get("file_bytes"):
            content = result["file_bytes"]
            filename = result.get("filename") or "extracted_file.bin"
            media_type = result.get("mime_type") or "application/octet-stream"
        else:
            content = (result.get("secret_text") or "").encode("utf-8")
            filename = "secret_message.txt"
            media_type = "text/plain"

        return Response(
            content=content,
            media_type=media_type,
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
            },
        )
    except InvalidImageError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except NoPayloadFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except PasswordRequiredError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))
    except IncorrectPasswordError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except PayloadCorruptedError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while downloading the extracted file.",
        )
