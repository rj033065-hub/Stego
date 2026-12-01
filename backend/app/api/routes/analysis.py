import base64
from typing import Optional
from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from app.schemas.analysis import AnalysisResponse, SteghideExtractResponse
from app.services.analysis import ForensicOrchestrator

router = APIRouter(prefix="/analysis", tags=["Steganalysis"])
orchestrator = ForensicOrchestrator()


@router.get(
    "/tools",
    summary="Check Forensic Tool Availability",
    description="Returns whether ExifTool, zsteg, and Steghide are installed in the host environment.",
)
async def check_tools():
    return orchestrator.get_tool_availability()


@router.post(
    "/analyze",
    response_model=AnalysisResponse,
    status_code=status.HTTP_200_OK,
    summary="Analyze Suspicious Carrier File",
    description="Executes modular steganalysis using ExifTool, zsteg, and Steghide with transparent risk assessment.",
)
async def analyze_file(
    file: UploadFile = File(..., description="Carrier image to inspect (PNG, JPEG, BMP, etc.)"),
    selected_tools: Optional[str] = Form(None, description="Comma-separated tool list (e.g. 'exiftool,zsteg')"),
) -> AnalysisResponse:
    try:
        file_bytes = await file.read()
        filename = file.filename or "suspect_image.png"

        tools_list = None
        if selected_tools:
            tools_list = [t.strip().lower() for t in selected_tools.split(",") if t.strip()]

        result = orchestrator.analyze_carrier(
            file_bytes=file_bytes,
            filename=filename,
            selected_tools=tools_list,
        )
        return AnalysisResponse(**result)

    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred during steganalysis.",
        )


@router.post(
    "/steghide/extract",
    response_model=SteghideExtractResponse,
    status_code=status.HTTP_200_OK,
    summary="Explicit Steghide Extraction",
    description="Attempts explicit Steghide payload recovery with an optional passphrase. Never extracts automatically.",
)
async def extract_steghide_file(
    file: UploadFile = File(..., description="Steghide carrier (JPEG, BMP, WAV, AU)"),
    password: Optional[str] = Form("", description="Optional Steghide passphrase"),
) -> SteghideExtractResponse:
    try:
        file_bytes = await file.read()
        filename = file.filename or "carrier.jpg"

        res = orchestrator.steghide.extract(
            file_bytes=file_bytes,
            filename=filename,
            password=password,
        )

        b64_data = None
        if res.get("file_bytes"):
            b64_data = base64.b64encode(res["file_bytes"]).decode("utf-8")

        return SteghideExtractResponse(
            status=res["status"],
            extracted=res["extracted"],
            message=res["message"],
            size_bytes=res.get("size_bytes"),
            file_data_base64=b64_data,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Steghide extraction failed.",
        )

