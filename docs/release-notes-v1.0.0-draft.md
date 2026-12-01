# StegoForensics v1.0.0 - Release Notes Draft

## Highlights

- Next.js forensic web workspace
- FastAPI steganography and extraction API
- Shared Python LSB steganography engine
- Text and TXT/PDF/PY/SH payload support
- AES-256-GCM payload encryption
- ExifTool, zsteg, and Steghide integration
- Optional OpenRouter AI interpretation
- JSON and HTML forensic reports
- Standalone `stego` CLI
- Cross-compatibility between web and CLI packet processing

## Verification

- 116 backend and CLI pytest tests passed on Windows.
- Frontend ESLint passed.
- Next.js production build passed.
- Live FastAPI health and web hide/extract workflows passed.
- Package and wheel creation passed.
- npm audit reported zero vulnerabilities.
- Python pip-audit reported no known vulnerabilities after pip upgrade.

## Environment-Dependent Features

- ExifTool, zsteg, and Steghide were unavailable during verification.
- OpenRouter was not tested with a live API key.
- Linux compatibility is documented but was not live-tested.

## Known Limitations

- The API has no authentication or authorization.
- Rate limiting is process-local.
- Steganalysis and AI interpretation are probabilistic investigative aids.
- Reports do not establish legal chain of custody.

## Deployment Guidance

Use the application only in authorized environments. Add authentication and shared rate limiting before exposing the API beyond a trusted network.
