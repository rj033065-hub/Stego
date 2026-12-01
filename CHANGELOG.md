# Changelog

## Unreleased / Phase 8

### Verification
- Completed 116-test backend and CLI pytest suite.
- Completed frontend ESLint and Next.js production build verification.
- Verified live Windows FastAPI health and Next.js hide/extract UI workflows.
- Verified CLI text/file embedding and extraction, doctor, help commands, analysis routing,
  JSON/HTML reports, and CLI entry-point installation.
- Verified CLI-generated V2 text payload extraction through the actual website UI.
- Verified website/API text and encrypted-text embedding and CLI-to-website text extraction.
- Verified website/API text embedding can be extracted by the CLI.
- Built a distributable 0.1.0 Python wheel for package verification.
- Replaced the Windows verification environment's vulnerable pip 25.0.1 with pip 26.3.

### Security and Maintenance
- Removed a live-looking OpenRouter key from the workspace `.env`; users must rotate/revoke
  it and configure a replacement only through environment configuration.
- Set application debug mode off by default and removed exception-detail leakage.
- Removed duplicate CORS registration.
- Added security response headers.
- Updated deprecated FastAPI/Starlette status constants.
- Added symbolic-link rejection for CLI output paths.
- Added Steghide extraction flags to the subprocess argument allowlist.
- Added a root `.gitignore` for environment files, virtual environments, build output, and
  generated frontend artifacts.
- Updated Pydantic health schema examples to the current Pydantic API.

## Existing Implemented Features

- PNG RGB/RGBA LSB steganography with V1 compatibility and V2 binary packets.
- Text, TXT, PDF, PY, and SH payload support.
- AES-256-GCM encryption and password-based extraction.
- ExifTool, zsteg, and Steghide orchestration.
- OpenRouter AI interpretation with bounded context and response validation.
- JSON and escaped HTML forensic reports with SHA-256 evidence digest.
- Standalone `stego` CLI with embed, extract, analyze, AI, report, and doctor commands.
