from typing import Optional
from pydantic import BaseModel, Field


class CapacityResponse(BaseModel):
    width: int = Field(..., description="Image width in pixels")
    height: int = Field(..., description="Image height in pixels")
    total_pixels: int = Field(..., description="Total pixel count")
    channels_used: int = Field(..., description="Number of color channels utilized (RGB=3)")
    mode: str = Field(..., description="Image color mode (RGB or RGBA)")
    header_overhead_bytes: int = Field(..., description="Protocol header overhead in bytes")
    total_capacity_bytes: int = Field(..., description="Total raw capacity in bytes")
    max_payload_bytes: int = Field(..., description="Usable payload capacity in bytes")
    formatted_capacity: str = Field(..., description="Human-readable usable capacity (e.g. 12.4 KB)")
    formatted_total_capacity: str = Field(..., description="Human-readable total capacity")

    # Phase 3 payload fit estimations
    payload_size_bytes: int = Field(default=0, description="Size of candidate payload in bytes")
    formatted_payload_size: str = Field(default="0 B", description="Formatted candidate payload size")
    fits_in_image: bool = Field(default=True, description="Whether candidate payload fits in carrier")
    remaining_bytes: int = Field(default=0, description="Bytes remaining after embedding")
    formatted_remaining_bytes: str = Field(default="0 B", description="Formatted remaining capacity")


class ExtractResponse(BaseModel):
    status: str = Field(default="success", description="Extraction operation status")
    version: int = Field(default=2, description="Steganography protocol version (1 or 2)")
    payload_type: str = Field(default="text", description="Payload type ('text' or 'file')")
    is_encrypted: bool = Field(default=False, description="Whether the payload is AES-256-GCM encrypted")
    secret_text: Optional[str] = Field(default=None, description="Decoded secret text message (if text payload)")
    filename: Optional[str] = Field(default=None, description="Original filename (if file payload)")
    mime_type: Optional[str] = Field(default=None, description="Detected or stored MIME type")
    payload_length_bytes: int = Field(..., description="Length of payload in bytes")
    formatted_payload_length: str = Field(..., description="Formatted payload size")
    crc32: str = Field(..., description="CRC32 checksum of extracted data in hex")
    checksum_verified: bool = Field(..., description="Whether integrity checksum matches")
    image_dimensions: str = Field(..., description="Dimensions of analyzed carrier image")
    file_data_base64: Optional[str] = Field(default=None, description="Base64-encoded file bytes for direct browser download")
