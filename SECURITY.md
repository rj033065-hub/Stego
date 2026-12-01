# Security Policy

## Security Design

- The steganography service accepts only validated PNG carriers and enforces image size and
  dimension limits.
- Payload file names are sanitized and only `.txt`, `.pdf`, `.py`, and `.sh` extensions are
  accepted. PDF payloads must contain a valid `%PDF-` signature.
- Recovered `.py` and `.sh` files are ordinary data; no recovered script is executed.
- AES-256-GCM encrypts payload bytes. PBKDF2-HMAC-SHA256 derives a 256-bit key using a random
  16-byte salt. AES-GCM verifies ciphertext authentication and metadata-associated data.
- Password prompts use the CLI's no-echo input; password values are not written to normal or
  JSON output.
- External analyzers use `subprocess.run(shell=False)`, argument allowlists, bounded output,
  timeouts, and temporary directories cleaned after use.
- OpenRouter API keys remain server-side/backend-only. AI and forensic context are bounded,
  and AI responses are treated as untrusted JSON.
- Request-size and in-memory rate-limit middleware protect sensitive API routes.
- CLI output and report paths reject existing files unless `--force` is supplied and reject
  symbolic-link output targets and carrier/report overwrite conflicts.

## Supported Files

- PNG carriers: RGB/RGBA only for the steganography engine.
- Steganalysis: PNG, JPEG, BMP, GIF, TIFF, WebP, WAV, and AU routing varies by analyzer.
- Payload files: `.txt`, `.pdf`, `.py`, `.sh`.

## Responsible Reporting

Do not publish an exploit or secret data before coordinated disclosure. Report suspected
vulnerabilities privately to the repository maintainer with:

1. Affected component and version.
2. Reproduction steps and minimal non-sensitive evidence.
3. Expected and observed behavior.
4. Potential impact and suggested mitigation.

Until a maintainer-defined security contact is published, open a private security disclosure
through the repository's hosting platform if available. Do not include passwords, API keys,
private carrier data, or recovered payloads in reports.

## Known Limitations

- This project provides no authentication or authorization for API resources. Add
  authentication and network controls before exposing it publicly.
- Rate limiting is process-local and does not protect horizontally scaled deployments.
- CORS restricts browser origins but is not an authentication boundary.
- KDF iterations are part of the existing packet format and must remain compatible with
  current images. Increasing them would require a backward-compatible format strategy.
- External tool detection depends on PATH or configured executable overrides.
- Steganalysis findings are probabilistic and not forensic proof.
