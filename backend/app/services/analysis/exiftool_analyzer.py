import json
import os
import tempfile
from typing import Any, Dict, List
from app.services.analysis.base import BaseAnalyzer
from app.services import secure_temp_dir, sanitize_extension, is_safe_path


class ExifToolAnalyzer(BaseAnalyzer):
    """Forensic metadata analyzer utilizing ExifTool."""

    tool_name: str = "exiftool"
    # ExifTool supports virtually all standard image and container formats
    supported_extensions = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".tiff", ".webp"}
    # ExifTool flags we allow: -j (json), -G (group names)
    SAFE_FLAGS = {"-j", "-G"}

    def analyze(self, file_bytes: bytes, filename: str) -> Dict[str, Any]:
        """Inspect file metadata and flag forensic anomalies."""
        ext = os.path.splitext(filename)[1].lower()
        # Validate extension safely (though ExifTool supports many, we still
        # ensure it is a known safe image type).
        try:
            ext = sanitize_extension(ext, self.supported_extensions)
        except ValueError as e:
            return {
                "status": "unsupported_format",
                "tool": "ExifTool",
                "message": str(e),
                "metadata": {},
                "suspicious_indicators": [],
                "warnings": [],
            }

        if not self.is_format_supported(ext):
            return {
                "status": "unsupported_format",
                "tool": "ExifTool",
                "message": f"File extension '{ext}' is not supported by ExifTool analyzer.",
                "metadata": {},
                "suspicious_indicators": [],
                "warnings": [],
            }

        if not self.is_available():
            return {
                "status": "unavailable",
                "tool": "ExifTool",
                "message": "ExifTool executable not found in PATH or environment configuration.",
                "install_hint": "Install ExifTool on Windows (choco install exiftool / winget install OliverBetz.ExifTool) or via WSL2/Docker.",
                "metadata": {},
                "suspicious_indicators": [],
                "warnings": [],
            }

        # Use secure temporary directory
        with secure_temp_dir() as tmp_dir:
            temp_path = os.path.join(tmp_dir, f"carrier{ext}")
            # Defense‑in‑depth: verify the temp_path stays inside tmp_dir
            if not is_safe_path(temp_path, tmp_dir):
                raise RuntimeError("Temporary path escaped the secure temporary directory.")
            with open(temp_path, "wb") as f:
                f.write(file_bytes)

            # Invoke ExifTool with JSON output (-j) and group names (-G)
            code, stdout, stderr = self.run_safe_command(["-j", "-G", temp_path])

            if code != 0 or not stdout.strip():
                return {
                    "status": "error",
                    "tool": "ExifTool",
                    "message": stderr or "ExifTool completed with a non-zero exit code.",
                    "metadata": {},
                    "suspicious_indicators": [],
                    "warnings": [stderr] if stderr else [],
                }

            try:
                records = json.loads(stdout)
                tags = records[0] if records and isinstance(records, list) else {}
            except Exception as e:
                return {
                    "status": "error",
                    "tool": "ExifTool",
                    "message": f"Failed to parse ExifTool JSON output: {str(e)}",
                    "metadata": {},
                    "suspicious_indicators": [],
                    "warnings": [],
                }

            # Filter tags and identify suspicious indicators
            suspicious: List[Dict[str, str]] = []
            warnings: List[str] = []

            # Check for warnings reported by ExifTool (e.g. trailer bytes after image EOF)
            for k, v in tags.items():
                if "Warning" in k:
                    msg = str(v)
                    warnings.append(msg)
                    if "trailer" in msg.lower() or "extra bytes" in msg.lower() or "corrupt" in msg.lower():
                        suspicious.append({
                            "type": "Trailer Data / File Structure Anomaly",
                            "detail": f"ExifTool reported: '{msg}'. Data appended after image EOF is a common steganographic carrier technique.",
                            "severity": "high",
                        })

            # Check Comment / UserComment / Software fields
            for key, val in tags.items():
                val_str = str(val)
                key_lower = key.lower()

                # Steganography software signatures
                for stego_sig in ["steghide", "outguess", "openstego", "jsteg", "f5", "stegseek"]:
                    if stego_sig in val_str.lower():
                        suspicious.append({
                            "type": "Steganography Software Signature Detected",
                            "detail": f"Metadata tag '{key}' references known steganography tool: '{val_str}'",
                            "severity": "high",
                        })

                # Base64 or high‑entropy comment checks
                if "comment" in key_lower and len(val_str) > 64:
                    if any(c in val_str for c in ["==", "=", "/"]):
                        suspicious.append({
                            "type": "Suspicious Long/Encoded Metadata Comment",
                            "detail": f"Tag '{key}' contains {len(val_str)} characters of potentially encoded data.",
                            "severity": "medium",
                        })

            # Sanitize tags (remove temporary file paths)
            clean_tags = {k: v for k, v in tags.items() if k not in ("SourceFile", "File:Directory")}

            return {
                "status": "success",
                "tool": "ExifTool",
                "message": "Metadata extraction completed successfully.",
                "tag_count": len(clean_tags),
                "metadata": clean_tags,
                "suspicious_indicators": suspicious,
                "warnings": warnings,
            }
