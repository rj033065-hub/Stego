import os
from typing import Any, Dict, Optional
from app.services.analysis.exiftool_analyzer import ExifToolAnalyzer
from app.services.analysis.zsteg_analyzer import ZstegAnalyzer
from app.services.analysis.steghide_analyzer import SteghideAnalyzer
from app.services.analysis.risk_assessor import assess_risk
from app.core.config import settings

SUPPORTED_INSPECTION_FORMATS = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp", ".wav"}


def format_bytes(b: int) -> str:
    for u in ["B", "KB", "MB"]:
        if b < 1024:
            return f"{b} {u}"
        b //= 1024
    return f"{b} MB"


class ForensicOrchestrator:
    """Orchestrates comprehensive multi-tool steganalysis across available forensic analyzers."""

    def __init__(self):
        self.exiftool = ExifToolAnalyzer(executable_override=settings.EXIFTOOL_PATH)
        self.zsteg = ZstegAnalyzer(executable_override=settings.ZSTEG_PATH)
        self.steghide = SteghideAnalyzer(executable_override=settings.STEGHIDE_PATH)

    def get_tool_availability(self) -> Dict[str, bool]:
        """Check presence of external tools in current system environment."""
        return {
            "exiftool": self.exiftool.is_available(),
            "zsteg": self.zsteg.is_available(),
            "steghide": self.steghide.is_available(),
        }

    def analyze_carrier(
        self,
        file_bytes: bytes,
        filename: str,
        selected_tools: Optional[list[str]] = None,
    ) -> Dict[str, Any]:
        """Perform comprehensive forensic inspection on uploaded carrier file."""
        if not file_bytes:
            raise ValueError("Uploaded file data is empty.")

        ext = os.path.splitext(filename)[1].lower()
        if not ext or ext not in SUPPORTED_INSPECTION_FORMATS:
            raise ValueError(
                f"Unsupported file format '{ext}'. Supported formats: {', '.join(sorted(SUPPORTED_INSPECTION_FORMATS))}."
            )

        format_info = {
            "filename": filename,
            "extension": ext,
            "size_bytes": len(file_bytes),
            "formatted_size": format_bytes(len(file_bytes)),
            "is_png": ext == ".png",
            "is_jpeg": ext in (".jpg", ".jpeg"),
            "is_bmp": ext == ".bmp",
        }

        # Determine which tools to invoke
        active_tools = selected_tools or ["exiftool", "zsteg", "steghide"]

        # 1. Run ExifTool
        if "exiftool" in active_tools:
            exif_res = self.exiftool.analyze(file_bytes, filename)
        else:
            exif_res = {"status": "skipped", "tool": "ExifTool", "message": "Excluded by user selection."}

        # 2. Run zsteg (strictly PNG and BMP)
        if "zsteg" in active_tools:
            zsteg_res = self.zsteg.analyze(file_bytes, filename)
        else:
            zsteg_res = {"status": "skipped", "tool": "zsteg", "message": "Excluded by user selection."}

        # 3. Run Steghide (strictly JPEG, BMP, WAV, AU - NOT PNG)
        if "steghide" in active_tools:
            steghide_res = self.steghide.analyze(file_bytes, filename)
        else:
            steghide_res = {"status": "skipped", "tool": "Steghide", "message": "Excluded by user selection."}

        # 4. Synthesize Risk Assessment
        risk_res = assess_risk(exif_res, zsteg_res, steghide_res, format_info)

        return {
            "format_info": format_info,
            "tool_availability": self.get_tool_availability(),
            "exiftool": exif_res,
            "zsteg": zsteg_res,
            "steghide": steghide_res,
            "risk_assessment": risk_res,
        }

