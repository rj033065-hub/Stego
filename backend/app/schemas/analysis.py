from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class FormatInfo(BaseModel):
    filename: str
    extension: str
    size_bytes: int
    formatted_size: str
    is_png: bool
    is_jpeg: bool
    is_bmp: bool


class SuspiciousIndicator(BaseModel):
    type: str
    detail: str
    severity: str = "medium"
    channel: Optional[str] = None


class RiskAssessmentResponse(BaseModel):
    risk_level: str = Field(..., description="'Low', 'Medium', 'High', or 'Unknown'")
    summary: str
    indicator_count: int
    indicators: List[Dict[str, Any]]
    tools_executed: List[str]
    tools_unavailable: List[str]
    limitations: List[str]


class AnalysisResponse(BaseModel):
    format_info: FormatInfo
    tool_availability: Dict[str, bool]
    exiftool: Dict[str, Any]
    zsteg: Dict[str, Any]
    steghide: Dict[str, Any]
    risk_assessment: RiskAssessmentResponse


class SteghideExtractResponse(BaseModel):
    status: str
    extracted: bool
    message: str
    size_bytes: Optional[int] = None
    file_data_base64: Optional[str] = None

