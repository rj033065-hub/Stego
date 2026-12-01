import sys
from argparse import ArgumentParser, Namespace
from getpass import getpass

from cli.utils.validation import CLIError, validate_input_path, validate_output_path, write_output_file


def configure_parser(parser: ArgumentParser) -> None:
    payload = parser.add_mutually_exclusive_group(required=True)
    payload.add_argument("--text", help="Text payload to embed")
    payload.add_argument("--payload-file", help="File payload (.txt, .pdf, .py, or .sh)")
    parser.add_argument("--encrypt", action="store_true", help="Encrypt the payload; prompts for a password")
    parser.add_argument("-o", "--output", help="Output PNG path (default: stego_<carrier name>)")
    parser.add_argument("--force", action="store_true", help="Overwrite an existing output file")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    parser.add_argument("carrier", help="PNG carrier image")


def run(args: Namespace) -> dict:
    from app.services.steganography import (
        EmptyPayloadError,
        embed_file,
        embed_text,
        estimate_capacity_from_bytes,
        validate_file_payload,
    )

    carrier_path = validate_input_path(args.carrier)
    default_name = f"stego_{carrier_path.name}"
    output_path = validate_output_path(args.output or str(carrier_path.with_name(default_name)), force=args.force)
    if output_path == carrier_path or (
        output_path.exists() and output_path.samefile(carrier_path)
    ):
        raise CLIError("Output path must not overwrite the carrier image.")

    image_bytes = carrier_path.read_bytes()

    if args.payload_file:
        payload_path = validate_input_path(args.payload_file)
        payload_bytes = payload_path.read_bytes()
        validate_file_payload(payload_path.name, payload_bytes)
        payload_type = "file"
        payload_filename = payload_path.name
    else:
        if not args.text:
            raise EmptyPayloadError("Secret message cannot be empty.")
        payload_bytes = args.text.encode("utf-8")
        payload_type = "text"
        payload_filename = None

    capacity = estimate_capacity_from_bytes(
        image_bytes=image_bytes,
        payload_size_bytes=len(payload_bytes),
        is_encrypted=args.encrypt,
        is_file=payload_type == "file",
        filename=payload_filename,
    )

    password = None
    if args.encrypt:
        password = getpass("Password: ")
        if not password.strip():
            raise CLIError("Password cannot be empty.")

    print("Embedding payload...", file=sys.stderr)
    if payload_type == "file":
        if payload_filename is None:
            raise CLIError("File payload name was unavailable.", exit_code=1)
        stego_bytes, metadata = embed_file(
            image_bytes=image_bytes,
            file_bytes=payload_bytes,
            filename=payload_filename,
            password=password,
        )
    else:
        stego_bytes, metadata = embed_text(
            image_bytes=image_bytes,
            secret_text=args.text,
            password=password,
        )

    write_output_file(output_path, stego_bytes, force=args.force)
    return {
        "status": "success",
        "output": str(output_path),
        "metadata": metadata,
        "capacity_estimate": {
            "is_estimate": True,
            "payload_size_bytes": len(payload_bytes),
            "estimated_max_payload_bytes": capacity["max_payload_bytes"],
            "formatted_estimated_capacity": capacity["formatted_capacity"],
        },
    }
