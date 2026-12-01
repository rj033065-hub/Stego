import os
import tempfile
from typing import Any, Dict, Optional
from app.services.analysis.base import BaseAnalyzer
from app.services import secure_temp_dir, sanitize_extension, is_safe_path


class SteghideAnalyzer(BaseAnalyzer):
    """Forensic carrier analyzer utilizing Steghide for JPEG, BMP, WAV, AU files."""

    tool_name: str = "steghide"
    # Steghide strictly does NOT support PNG!
    supported_extensions = {".jpg", ".jpeg", ".bmp", ".wav", ".au"}
    # Steghide uses flags like "info" and "extract"; we allow "-p" and "-f"
    SAFE_FLAGS = {"-p", "-f", "-sf", "-xf"}

    def analyze(self, file_bytes: bytes, filename: str) -> Dict[str, Any]:
        """Inspect file using 'steghide info' without extracting payload."""
        ext = os.path.splitext(filename)[1].lower()
        # Explicitly flag PNG as unsupported by Steghide
        if ext == ".png":
            return {
                "status": "unsupported_format",
                "tool": "Steghide",
                "message": "Steghide does not support PNG carriers. Steghide only analyzes JPEG, BMP, WAV, and AU formats.",
                "embedded_data_detected": False,
                "supported": False,
                "suspicious_indicators": [],
                "raw_output": "",
            }

        # Validate extension safely
        try:
            ext = sanitize_extension(ext, self.supported_extensions)
        except ValueError as e:
            return {
                "status": "unsupported_format",
                "tool": "Steghide",
                "message": str(e),
                "embedded_data_detected": False,
                "supported": False,
                "suspicious_indicators": [],
                "raw_output": "",
            }

        if not self.is_format_supported(ext):
            return {
                "status": "unsupported_format",
                "tool": "Steghide",
                "message": f"Format '{ext}' is not supported by Steghide. Supported formats: {', '.join(sorted(self.supported_extensions))}.",
                "embedded_data_detected": False,
                "supported": False,
                "suspicious_indicators": [],
                "raw_output": "",
            }

        if not self.is_available():
            return {
                "status": "unavailable",
                "tool": "Steghide",
                "message": "Steghide executable not found in PATH or environment configuration.",
                "install_hint": "Install Steghide on Windows (e.g. from SourceForge / choco / winget) or via WSL2/Docker.",
                "embedded_data_detected": False,
                "supported": True,
                "suspicious_indicators": [],
                "raw_output": "",
            }

        with secure_temp_dir() as tmp_dir:
            temp_path = os.path.join(tmp_dir, f"carrier{ext}")
            if not is_safe_path(temp_path, tmp_dir):
                raise RuntimeError("Temporary path escaped the secure temporary directory.")
            with open(temp_path, "wb") as f:
                f.write(file_bytes)

            # Query steghide info with an empty passphrase probe (-p "")
            code, stdout, stderr = self.run_safe_command(["info", temp_path, "-p", ""])  # safe flags only

            combined_output = (stdout + "\n" + stderr).strip()
            embedded_data_detected = False
            suspicious = []

            if "embedded file" in combined_output.lower() or "capacity:" in combined_output.lower():
                embedded_data_detected = True
                suspicious.append({
                    "type": "Steghide Embedded Data Header Detected",
                    "detail": "Steghide confirmed the presence of an embedded file signature inside this carrier.",
                    "severity": "high",
                })
            elif "passphrase" in combined_output.lower():
                suspicious.append({
                    "type": "Steghide Passphrase Challenge Encountered",
                    "detail": "Carrier responded to Steghide passphrase challenge. Hidden payload likely present.",
                    "severity": "high",
                })

            return {
                "status": "success",
                "tool": "Steghide",
                "message": "Steghide info query completed.",
                "supported": True,
                "embedded_data_detected": embedded_data_detected,
                "suspicious_indicators": suspicious,
                "raw_output": combined_output[:3000],
            }

    def extract(self, file_bytes: bytes, filename: str, password: Optional[str] = "") -> Dict[str, Any]:
        """Attempt explicit Steghide extraction with optional passphrase.
        Only called when explicitly requested by the user.
        """
        ext = os.path.splitext(filename)[1].lower()
        try:
            ext = sanitize_extension(ext, self.supported_extensions)
        except ValueError as e:
            return {"status": "error", "message": str(e), "extracted": False}

        if not self.is_format_supported(ext):
            return {"status": "error", "message": f"Steghide does not support format '{ext}'.", "extracted": False}

        if not self.is_available():
            return {"status": "unavailable", "message": "Steghide executable is not installed.", "extracted": False}

        with secure_temp_dir() as tmp_dir:
            temp_path = os.path.join(tmp_dir, f"carrier{ext}")
            if not is_safe_path(temp_path, tmp_dir):
                raise RuntimeError("Temporary path escaped the secure temporary directory.")
            with open(temp_path, "wb") as f:
                f.write(file_bytes)

            passphrase = password or ""
            out_file = os.path.join(tmp_dir, "extracted_output.bin")
            code, stdout, stderr = self.run_safe_command([
                "extract",
                "-sf",
                temp_path,
                "-p",
                passphrase,
                "-xf",
                out_file,
                "-f",
            ])

            if code == 0 and os.path.exists(out_file):
                with open(out_file, "rb") as ef:
                    extracted_bytes = ef.read()
                return {
                    "status": "success",
                    "extracted": True,
                    "size_bytes": len(extracted_bytes),
                    "file_bytes": extracted_bytes,
                    "message": "Steghide successfully extracted embedded payload.",
                }
            else:
                combined_err = (stdout + " " + stderr).strip()
                if "could not extract" in combined_err.lower() or "wrong" in combined_err.lower():
                    msg = "Steghide extraction failed: incorrect passphrase or no Steghide payload present."
                else:
                    msg = combined_err or "Steghide extraction failed."
                return {"status": "failed", "extracted": False, "message": msg}
