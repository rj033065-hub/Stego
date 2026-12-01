import sys
from argparse import ArgumentParser, Namespace
from getpass import getpass

from cli.utils.validation import CLIError, validate_input_path, validate_output_path, write_output_file


def configure_parser(parser: ArgumentParser) -> None:
    parser.add_argument("-o", "--output", help="Path for an extracted file payload")
    parser.add_argument("--password", action="store_true", help="Prompt for a password if the payload is encrypted")
    parser.add_argument("--force", action="store_true", help="Overwrite an existing output file")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    parser.add_argument("carrier", help="PNG carrier image")


def run(args: Namespace) -> dict:
    from app.services.steganography import extract_payload, sanitize_filename

    carrier_path = validate_input_path(args.carrier)
    password = getpass("Password: ") if args.password else None
    if args.password and (password is None or not password.strip()):
        raise CLIError("Password cannot be empty.")
    print("[+] Carrier loaded", file=sys.stderr)
    result = extract_payload(carrier_path.read_bytes(), password=password)
    print("[+] Hidden payload detected", file=sys.stderr)
    if result["is_encrypted"]:
        print("[+] Decryption successful", file=sys.stderr)
    output = {key: value for key, value in result.items() if key != "file_bytes"}

    if result["payload_type"] == "file":
        default_name = sanitize_filename(result.get("filename") or "extracted_file.bin")
        destination = args.output or str(carrier_path.with_name(default_name))
        output_path = validate_output_path(destination, force=args.force)
        if output_path == carrier_path or (
            output_path.exists() and output_path.samefile(carrier_path)
        ):
            raise CLIError("Output path must not overwrite the carrier image.")
        file_bytes = result.get("file_bytes")
        if file_bytes is None:
            raise CLIError("The extracted file payload was empty or unavailable.", exit_code=1)
        write_output_file(output_path, file_bytes, force=args.force)
        output["output"] = str(output_path)
        print("[+] Extraction successful", file=sys.stderr)
        print(f"[+] Recovered: {output_path}", file=sys.stderr)
    elif args.output:
        output_path = validate_output_path(args.output, force=args.force)
        if output_path == carrier_path or (
            output_path.exists() and output_path.samefile(carrier_path)
        ):
            raise CLIError("Output path must not overwrite the carrier image.")
        text_bytes = (result.get("secret_text") or "").encode("utf-8")
        write_output_file(output_path, text_bytes, force=args.force)
        output["output"] = str(output_path)
        print("[+] Extraction successful", file=sys.stderr)
        print(f"[+] Recovered: {output_path}", file=sys.stderr)
    else:
        print("[+] Extraction successful", file=sys.stderr)

    return output
