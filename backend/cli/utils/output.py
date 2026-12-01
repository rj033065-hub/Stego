import json
import sys
from typing import Any


def emit_result(result: dict[str, Any], *, json_output: bool = False) -> None:
    if json_output:
        print(json.dumps(result, ensure_ascii=False))
        return

    for key, value in result.items():
        if isinstance(value, (dict, list)):
            formatted = json.dumps(value, ensure_ascii=False, indent=2)
            print(f"{key}: {formatted}")
        else:
            print(f"{key}: {value}")


def emit_embed_result(result: dict[str, Any], *, json_output: bool = False) -> None:
    if json_output:
        emit_result(result, json_output=True)
        return

    encrypted = result["metadata"]["is_encrypted"]
    print("[+] Carrier validated")
    print("[+] Payload validated")
    print(f"[+] Encryption: {'Enabled' if encrypted else 'Disabled'}")
    print("[+] Embedding successful")
    print(f"[+] Output: {result['output']}")


def emit_extract_result(result: dict[str, Any], *, json_output: bool = False) -> None:
    if json_output:
        emit_result(result, json_output=True)
        return

    if result.get("payload_type") == "text" and "output" not in result:
        print(result.get("secret_text") or "")


def emit_analysis_result(result: dict[str, Any], *, json_output: bool = False) -> None:
    if json_output:
        emit_result(result, json_output=True)
        return

    for tool in result.get("tools", []):
        name = tool["tool"]
        display_name = {
            "exiftool": "ExifTool",
            "zsteg": "zsteg",
            "steghide": "Steghide",
        }.get(name, name)
        status = tool["execution_status"]
        print(f"\n[{display_name}]")
        if status == "unavailable":
            print("[-] Tool unavailable")
        elif status == "unsupported_format":
            print("[-] Unsupported image format")
        elif status == "error":
            print("[-] Tool execution failed")
            for error in tool["errors"]:
                print(f"[-] {error}")
        elif status == "skipped":
            print("[-] Tool excluded by selection")
        elif not tool.get("potential_suspicious", False):
            print("[-] No suspicious findings")
        else:
            print("[!] Potential suspicious findings detected")

        for warning in tool["warnings"]:
            print(f"[!] {warning}")

    risk = result.get("risk_assessment", {})
    print("\n[+] Analysis completed")


def emit_ai_result(result: dict[str, Any], *, json_output: bool = False) -> None:
    if json_output:
        emit_result(result, json_output=True)
        return

    print("\nAI ANALYSIS")
    print("-----------")
    print(f"Risk Level: {result['risk_level']}")

    print("\nConfirmed Findings:")
    confirmed = result["confirmed_findings"]
    print("\n".join(f"- {item}" for item in confirmed) if confirmed else "- None confirmed")

    print("\nPotential Indicators:")
    potential = result["potential_indicators"]
    print("\n".join(f"- {item}" for item in potential) if potential else "- None identified")

    print("\nInconclusive Results:")
    inconclusive = result["inconclusive_results"]
    print("\n".join(f"- {item}" for item in inconclusive) if inconclusive else "- No inconclusive checks reported")

    print("\nRecommendations:")
    recommendations = result["recommendations"]
    print("\n".join(f"- {item}" for item in recommendations) if recommendations else "- No recommendations provided")


def emit_report_result(result: dict[str, Any]) -> None:
    if result["output_path"] is not None:
        print(f"[+] {result['format'].upper()} report written: {result['output_path']}")
        return

    report = result["report"]
    if result["format"] == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(report, end="")


def emit_doctor_result(result: dict[str, Any], *, json_output: bool = False) -> None:
    if json_output:
        emit_result(result, json_output=True)
        return

    print("STEGO CLI SYSTEM DIAGNOSTICS")
    print()
    categories = ("Core", "AI", "External Tools", "System")
    status_markers = {"ok": "[+]", "warning": "[!]", "error": "[-]"}
    for category in categories:
        print(category)
        for check in result["checks"]:
            if check["category"] == category:
                marker = status_markers[check["status"]]
                print(f"{marker} {check['name']}: {check['detail']}")
        print()
    print(f"System status: {result['system_status']}")


def emit_error(message: str, *, json_output: bool = False) -> None:
    if json_output:
        print(json.dumps({"error": message}, ensure_ascii=False), file=sys.stderr)
    else:
        print(f"Error: {message}", file=sys.stderr)
