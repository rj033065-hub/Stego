# Stego CLI: installation and use

The CLI is a Python package over the existing backend services. It runs locally and does not require a FastAPI server or any frontend dependencies. The package requires Python `>=3.11,<4`. Windows CLI installation and regression checks were run in this environment with Python 3.12.13; Linux installation instructions are provided below, but Linux was not available for verification in this run.

## Windows installation

Open PowerShell:

```powershell
cd C:\path\to\stego\backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
stego --help
stego doctor
```

In Command Prompt, activate the same environment with:

```cmd
cd C:\path\to\stego\backend
py -3.12 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -e .
stego --help
stego doctor
```

Installation into a virtual environment is per-user and does not require administrator privileges. If PowerShell blocks activation, run the environment's executables directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\stego.exe --help
.\.venv\Scripts\stego.exe doctor
```

Quote file paths that contain spaces, for example:

```powershell
stego analyze "C:\Cases\Case 12\suspicious image.png" --json
```

## Linux installation

From Bash on Ubuntu, Debian, or another Python 3.11+ distribution:

```bash
cd /path/to/stego/backend
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --upgrade pip
python3 -m pip install -e .
stego --help
stego doctor
```

If the operating system does not provide `venv`, install its Python venv package using the distribution's package manager, then repeat the commands above. Installing the CLI into a user-owned virtual environment does not require root privileges.

## Dependencies and backend server

The CLI's required dependencies are declared once in `pyproject.toml`: Pillow, cryptography, pydantic-settings, and HTTPX. The CLI-only editable install does not install FastAPI or frontend packages.

For the FastAPI backend, `backend/requirements.txt` installs the project plus its `server` extra:

```bash
python -m pip install -r requirements.txt
```

To run the backend tests from the `backend` directory, install the server and test extras:

```bash
python -m pip install -e ".[server,test]"
python -m pytest tests -q
```

The package exposes a `stego` console script through the project entry point. All commands work from both activated and directly referenced virtual environments:

```text
stego --help
stego doctor
stego embed --help
stego extract --help
stego analyze --help
stego ai --help
stego report --help
```

## Configuration

CLI operations do not need a server process. The application reads supported settings from environment variables and, when running from the source checkout, `backend/.env`. The backend `.gitignore` excludes `.env` files; `.env.example` contains placeholders only.

Set `OPENROUTER_API_KEY` in `backend/.env` or in the current shell to enable AI analysis. Never pass the key as a command-line argument:

```powershell
$env:OPENROUTER_API_KEY = "<your-key>"
```

```bash
export OPENROUTER_API_KEY="<your-key>"
```

Optional executable overrides can be set using `EXIFTOOL_PATH`, `ZSTEG_PATH`, and `STEGHIDE_PATH`. Values should point to executable files; otherwise the CLI searches `PATH`. Paths containing spaces should be quoted in `.env`, for example `EXIFTOOL_PATH="C:\Tools\ExifTool\exiftool.exe"`.

## Optional forensic tools

ExifTool, zsteg, and Steghide are optional. `stego doctor` reports availability; missing tools do not prevent embed, extract, AI-only, or report commands from starting. Some analyses are format-specific: zsteg targets PNG/BMP, while Steghide targets JPEG/BMP/WAV/AU.

Typical installation choices include:

- **Windows:** Install ExifTool using its Windows distribution (or a trusted package manager); install Ruby for Windows before `gem install zsteg`; install a trusted Windows Steghide build if available. Add executables to the current user's `PATH`, or set the corresponding `*_PATH` setting.
- **Ubuntu/Debian:** Install ExifTool and Steghide with the distribution packages (`libimage-exiftool-perl` and `steghide`). Install Ruby, then use `gem install --user-install zsteg` and ensure the user gem executable directory is on `PATH`.

Package availability and executable names vary by distribution and Windows setup. Check `stego doctor` after installation; you do not need to install every tool.

## Commands

### Embed and extract

```bash
stego embed carrier.png --text "Investigation note"
stego embed carrier.png --payload-file "case notes.txt" --output hidden.png
stego extract hidden.png
stego extract hidden.png --output recovered.txt --force
```

Passwords are requested interactively and are not echoed. To encrypt an embedded payload and prompt for its password during extraction:

```bash
stego embed carrier.png --text "Confidential note" --encrypt --output encrypted.png
stego extract encrypted.png --password
```

Do not place passwords directly in command arguments. The CLI does not execute recovered scripts; supported script files are handled as data.

### Steganalysis

```bash
stego analyze suspicious.png
stego analyze suspicious.png --tool zsteg --json
stego doctor
```

### AI analysis

```bash
stego ai analyze suspicious.png
stego ai analyze suspicious.png --include-forensics
stego ai analyze suspicious.png --model openai/gpt-4.1-mini --json
```

AI analysis requires an OpenRouter key and network access. The model comes from backend configuration unless `--model` is specified. AI output is an interpretation, not verified evidence; no API key is displayed.

### Forensic reports

```bash
stego report suspicious.png
stego report suspicious.png --output investigation.json
stego report suspicious.png --format html --output investigation.html
stego report suspicious.png --include-ai --output investigation.json
stego report suspicious.png --format html --output investigation.html --force
```

JSON is the default format and is written to stdout unless `--output` is supplied. Reports include a SHA-256 digest of the original evidence. They omit raw tool output and recovered payload text, escape untrusted content in HTML, and do not claim legal chain-of-custody compliance. Existing reports are not overwritten without `--force`; the source evidence is never used as the report destination.

## Troubleshooting and security limits

- **`stego` not found:** Activate the virtual environment, or invoke `.venv\Scripts\stego.exe` on Windows / `.venv/bin/stego` on Linux. A system-wide pip install may put the script directory outside `PATH`; using a virtual environment avoids that and does not require administrator privileges.
- **Unsupported Python:** Check `python --version` or `python3 --version`; use Python 3.11+.
- **Missing Python package:** Reinstall with `python -m pip install -e .` inside the active environment. Use `-e ".[server,test]"` only when setting up backend development/tests.
- **Forensic tool unavailable:** Check `stego doctor`, then verify the executable is on `PATH` or configure its `*_PATH` setting. Missing optional tools are reported rather than silently treated as clean results.
- **Output permission error:** Choose a report/output directory writable by the current user.
- **AI unavailable:** Check that the key is configured in the environment or `backend/.env`, then check network access and provider/model availability. Never expose the key in terminal history or logs.

Steganalysis is probabilistic: absence of findings is not proof that a file is clean. Reports and AI interpretations are investigative aids, not legal attestations. Preserve original evidence separately and use trusted procedures appropriate to the investigation.
