# AI-Powered Steganography & Steganalysis Platform

A local cybersecurity and digital-forensics platform for embedding, extracting, analyzing, and reporting on hidden PNG payloads.

The project provides a Next.js web workspace, a FastAPI backend, shared Python steganography services, and a standalone `stego` CLI. Web and CLI operations use the same packet, validation, encryption, extraction, and forensic implementations.

> **Responsible use:** This project can conceal information and analyze carrier files. Use it only with authorization, in accordance with applicable law, and without attempting to evade legitimate security controls.

## Problem Statement

Investigators and developers need a local, inspectable workflow for:

- Testing PNG LSB steganography
- Embedding text or supported file payloads
- Verifying payload integrity
- Encrypting and decrypting payloads
- Running available forensic tools
- Producing reproducible investigation reports

The interface does not fabricate findings. Optional external tools and provider integrations are reported as unavailable when not configured.

## Key Features

- PNG RGB/RGBA LSB text and file embedding
- TXT, PDF, PY, and SH payload support
- AES-256-GCM encryption with password-based extraction
- V1 text compatibility and V2 binary packet support
- CRC32 payload integrity verification
- Capacity estimation and image validation
- ExifTool, zsteg, and Steghide orchestration
- Optional OpenRouter AI interpretation
- JSON and escaped HTML forensic reports
- Standalone CLI with direct shared-service access
- CLI and web packet interoperability

## Screenshots

No maintained repository screenshots are currently available. The live Windows UI was manually verified for embedding and extraction, but no static demo asset was added.

## Architecture

```mermaid
flowchart LR
    Browser[Next.js web workspace] -->|multipart HTTP| API[FastAPI backend]
    CLI[stego CLI] --> Services[Shared Python services]
    API --> Services
    Services --> Stego[LSB steganography]
    Services --> Crypto[AES-256-GCM]
    Services --> Analysis[Steganalysis orchestrator]
    Services --> Report[JSON/HTML reports]
    Analysis --> ExifTool[ExifTool]
    Analysis --> Zsteg[zsteg]
    Analysis --> Steghide[Steghide]
    Services --> AI[OpenRouter service]
```

The web frontend sends multipart requests to FastAPI. The CLI imports the same Python service modules directly, so it does not implement or translate a separate packet format or cryptographic engine.

See [architecture.md](docs/architecture.md) for component and protocol details.

## Technology Stack

| Area | Technology |
|---|---|
| Frontend | Next.js 16, React 19, TypeScript 5, Tailwind CSS 4 |
| Backend | Python 3.11+, FastAPI, Pydantic 2, Uvicorn |
| Image processing | Pillow |
| Encryption | cryptography, AES-256-GCM, PBKDF2-HMAC-SHA256 |
| CLI | Python argparse, setuptools package |
| Testing | Pytest, HTTPX TestClient |
| AI | OpenRouter HTTP API |

## Windows Setup

```powershell
cd C:\path\to\stego\backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[server,test]"
copy .env.example .env
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

In another terminal:

```powershell
cd C:\path\to\stego\frontend
npm install
copy .env.local.example .env.local
npm run dev
```

Open `http://localhost:3000`.

## Linux Setup

```bash
cd /path/to/stego/backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[server,test]"
cp .env.example .env
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

In another terminal:

```bash
cd /path/to/stego/frontend
npm install
cp .env.local.example .env.local
npm run dev
```

Linux commands are documented but were not executed in the current Windows verification environment.

## CLI Installation

```bash
cd backend
python -m pip install -e .
stego --help
stego doctor
```

If a platform blocks the generated console script:

```bash
python -m cli --help
```

See [CLI guide](docs/cli.md) for Windows, Linux, external tools, and troubleshooting.

## CLI Command Reference

```text
stego embed carrier.png --text "Secret message" -o hidden.png
stego embed carrier.png --text "Secret" --encrypt -o hidden.png
stego embed carrier.png --payload-file secret.pdf -o hidden.png

stego extract hidden.png
stego extract hidden.png --password
stego extract hidden.png --output recovered.pdf --force

stego analyze suspicious.png --tool all --json
stego ai analyze suspicious.png --include-forensics
stego report suspicious.png --format json --output investigation.json
stego report suspicious.png --format html --output investigation.html
stego doctor
```

Passwords are prompted without echo. CLI output files require `--force` when they already exist.

## AI Configuration

Set `OPENROUTER_API_KEY` in `backend/.env` or the process environment. Never place it in frontend code or CLI arguments.

```ini
OPENROUTER_API_KEY=
OPENROUTER_MODEL="openai/gpt-4.1-mini"
OPENROUTER_BASE_URL="https://openrouter.ai/api/v1"
```

The frontend does not expose or call an OpenRouter key directly. AI analysis is available through the backend service and CLI.

## External Forensic Tools

Optional tools are ExifTool, zsteg, and Steghide. Configure executable overrides or install them on `PATH`:

```ini
EXIFTOOL_PATH=
ZSTEG_PATH=
STEGHIDE_PATH=
```

Run `stego doctor` to check availability. Missing tools are reported as limitations, not as negative findings.

## Security Features

- PNG signature and Pillow validation
- Carrier dimension and request limits
- Supported payload extensions and PDF signature validation
- AES-256-GCM and PBKDF2-HMAC-SHA256
- No plaintext fallback after authentication failure
- `shell=False` external-process execution
- Bounded analyzer output and execution timeouts
- Temporary-file cleanup
- CLI overwrite, symlink, traversal, and carrier-conflict protection
- Generic API error responses
- Backend-only API secrets
- Escaped HTML report content

## Testing

Backend and CLI:

```powershell
$env:PYTHONPATH="backend"
backend\.venv\Scripts\python.exe -m pytest backend/tests -v
backend\.venv\Scripts\python.exe -m pip check
backend\.venv\Scripts\python.exe -m pip_audit
```

Frontend:

```bash
cd frontend
npm run lint
npm run build
npm audit
```

Package:

```bash
cd backend
python -m pip wheel --no-deps --wheel-dir dist .
python -m pip install -e ".[server,test]"
stego --help
```

Phase 8 verification reported 116 passing backend/CLI tests, passing frontend lint/build, passing Windows live web workflows, and no npm or audited Python dependency vulnerabilities. External tools and live OpenRouter behavior remain environment-dependent.

## Limitations

- The API has no authentication or authorization.
- Rate limiting is process-local.
- Linux compatibility is documented but was not live-verified.
- ExifTool, zsteg, and Steghide availability varies by host.
- The live OpenRouter provider was not tested with credentials.
- AI and steganalysis results are investigative interpretations, not legal proof.
- Reports do not establish legal chain of custody.
- Recovered scripts are data only and are never executed.
- A public license has not yet been selected.
