import os
import re
import tempfile
from typing import Any, Dict, List, Set
from app.services.analysis.base import BaseAnalyzer
from app.services import secure_temp_dir, sanitize_extension, is_safe_path


class ZstegAnalyzer(BaseAnalyzer):
    """Forensic bit-plane and LSB analyzer utilizing zsteg for PNG/BMP images."""

    tool_name: str = "zsteg"
    supported_extensions = {".png", ".bmp"}
    # zsteg only needs the "-a" flag for analysis
    SAFE_FLAGS: Set[str] = {"-a"}

    def analyze(self, file_bytes: bytes, filename: str) -> Dict[str, Any]:
        """Analyze bit-plane patterns and LSB channels for hidden data."""
        ext = os.path.splitext(filename)[1].lower()
        if ext not in self.supported_extensions:
            return {
                "status": "unsupported_format",
                "tool": "zsteg",
                "message": f"zsteg only supports PNG and BMP formats (received '{ext}').",
                "findings": [],
                "suspicious_indicators": [],
                "raw_output": "",
            }
        # Validate extension safely
        try:
            ext = sanitize_extension(ext, self.supported_extensions)
        except ValueError as e:
            return {
                "status": "unsupported_format",
                "tool": "zsteg",
                "message": str(e),
                "findings": [],
                "suspicious_indicators": [],
                "raw_output": "",
            }

        if not self.is_format_supported(ext):
            return {
                "status": "unsupported_format",
                "tool": "zsteg",
                "message": f"zsteg only supports PNG and BMP formats (received '{ext}').",
                "findings": [],
                "suspicious_indicators": [],
                "raw_output": "",
            }

        if not self.is_available():
            return {
                "status": "unavailable",
                "tool": "zsteg",
                "message": "zsteg executable not found in PATH or environment configuration.",
                "install_hint": "Install Ruby and run 'gem install zsteg', or run via WSL2/Docker.",
                "findings": [],
                "suspicious_indicators": [],
                "raw_output": "",
            }

        # Use secure temporary directory
        with secure_temp_dir() as tmp_dir:
            # Create a safe temporary file inside the temporary directory
            temp_path = os.path.join(tmp_dir, f"carrier{ext}")
            # Defense‑in‑depth: ensure the temporary path stays within the temporary directory
            if not is_safe_path(temp_path, tmp_dir):
                raise RuntimeError("Temporary path escaped the secure temporary directory.")
            with open(temp_path, "wb") as f:
                f.write(file_bytes)

            # Run zsteg with the safe flag -a
            code, stdout, stderr = self.run_safe_command(["-a", temp_path])

            if code != 0 and not stdout.strip():
                return {
                    "status": "error",
                    "tool": "zsteg",
                    "message": stderr or "zsteg returned a non-zero exit code.",
                    "findings": [],
                    "suspicious_indicators": [],
                    "raw_output": stderr,
                }

            # Parse lines from zsteg output (same as before)
            findings: List[Dict[str, str]] = []
            suspicious: List[Dict[str, str]] = []

            SUSPICIOUS_KEYWORDS = [
                "STEG", "password", "hidden", "flag{", "flag", "BEGIN RSA", "BEGIN OPENSSH",
                "zip archive", "gzip compressed", "PDF document", "ELF", "script",
                "#!/bin/", "#!/usr/bin", "PK\\x03\\x04", "eval(", "exec(",
            ]

            lines = stdout.splitlines()
            for line in lines:
                clean_line = line.strip()
                if not clean_line or clean_line.startswith("[?]"):
                    continue

                parts = clean_line.split("..", 1)
                channel_info = parts[0].strip() if len(parts) > 1 else "pattern"
                detail = parts[1].strip() if len(parts) > 1 else clean_line

                findings.append({"channel": channel_info, "detail": detail})

                for kw in SUSPICIOUS_KEYWORDS:
                    if re.search(r"\b" + re.escape(kw) + r"\b", detail, re.IGNORECASE) or kw in detail:
                        suspicious.append({
                            "type": "Known Payload Signature Detected",
                            "channel": channel_info,
                            "detail": f"Found signature '{kw}' in channel {channel_info}: {detail[:120]}",
                            "severity": "high",
                        })
                        break

            return {
                "status": "success",
                "tool": "zsteg",
                "message": f"zsteg analyzed {len(findings)} bit-plane combinations.",
                "findings_count": len(findings),
                "has_suspicious_payload": len(suspicious) > 0,
                "findings": findings[:50],
                "suspicious_indicators": suspicious,
                "raw_output": stdout[:5000],
            }
