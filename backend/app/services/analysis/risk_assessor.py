from typing import Any, Dict, List


def assess_risk(
    exif_res: Dict[str, Any],
    zsteg_res: Dict[str, Any],
    steghide_res: Dict[str, Any],
    format_info: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Transparent forensic risk assessment synthesizing findings across available tools.
    Provides clear risk classifications (Low, Medium, High, Unknown) without arbitrary AI scores.
    """
    tools_ran: List[str] = []
    tools_unavailable: List[str] = []
    all_indicators: List[Dict[str, str]] = []

    # 1. Process ExifTool
    if exif_res.get("status") == "success":
        tools_ran.append("ExifTool")
        all_indicators.extend(exif_res.get("suspicious_indicators", []))
    elif exif_res.get("status") == "unavailable":
        tools_unavailable.append("ExifTool")

    # 2. Process zsteg
    if zsteg_res.get("status") == "success":
        tools_ran.append("zsteg")
        all_indicators.extend(zsteg_res.get("suspicious_indicators", []))
    elif zsteg_res.get("status") == "unavailable":
        tools_unavailable.append("zsteg")

    # 3. Process Steghide
    if steghide_res.get("status") == "success":
        tools_ran.append("Steghide")
        all_indicators.extend(steghide_res.get("suspicious_indicators", []))
    elif steghide_res.get("status") == "unavailable":
        tools_unavailable.append("Steghide")

    # Determine Risk Level
    high_count = sum(1 for ind in all_indicators if ind.get("severity") == "high")
    med_count = sum(1 for ind in all_indicators if ind.get("severity") == "medium")

    if not tools_ran:
        risk_level = "Unknown"
        summary = "No forensic tools were available in the current environment to inspect this file."
    elif high_count > 0:
        risk_level = "High"
        summary = f"Detected {high_count} high-confidence indicator(s) suggesting the presence of covert or steganographic data."
    elif med_count > 0:
        risk_level = "Medium"
        summary = f"Identified {med_count} anomalous pattern(s) or suspicious metadata field(s) warranting closer manual inspection."
    else:
        risk_level = "Low"
        summary = "No overt steganographic signatures or metadata anomalies were identified by the tools that ran."

    limitations = [
        "Steganalysis is inherently probabilistic; lack of detection does not prove an image is clean.",
        "Custom or modern encryption layers (such as AES-256-GCM) appear as high-entropy pseudorandom noise and evade basic signature matching.",
        "Lossy compression or re-encoding may destroy or obscure LSB patterns.",
    ]

    if tools_unavailable:
        limitations.append(
            f"The following tools could not execute due to environment constraints: {', '.join(tools_unavailable)}."
        )

    return {
        "risk_level": risk_level,
        "summary": summary,
        "indicator_count": len(all_indicators),
        "indicators": all_indicators,
        "tools_executed": tools_ran,
        "tools_unavailable": tools_unavailable,
        "limitations": limitations,
    }

