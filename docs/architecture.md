# System Architecture & Technical Specifications

```mermaid
flowchart TD
    U[User or investigator] --> W[Next.js frontend]
    U --> C[stego CLI]
    W -->|multipart REST| F[FastAPI backend]
    F --> S[Shared steganography service]
    C --> S
    S --> V[PNG, capacity, and payload validation]
    S --> L[LSB packet engine]
    S --> E[AES-256-GCM encryption]
    F --> A[Steganalysis orchestrator]
    C --> A
    A --> X[ExifTool]
    A --> Z[zsteg]
    A --> H[Steghide]
    F --> R[Forensic report service]
    C --> R
    R --> J[JSON report]
    R --> P[Escaped HTML report]
    F --> I[OpenRouter AI service]
    C --> I
```

## 1. Overview

The **AI-Powered Steganography & Steganalysis Platform** is architected as a decoupled, micro-modular web system designed for digital forensic researchers, threat analysts, and security engineers. The system adheres to strict defense-in-depth principles: zero persistence of uploaded carrier files, memory-isolated pipelines, and cryptographic integrity verification.

---

## 2. Component Topology

```
+-------------------------------------------------------+
|                 Next.js Frontend (Port 3000)          |
|  - App Router Client/Server Components               |
|  - Tailwind CSS Light Forensic Theme                  |
|  - Typed REST Client (src/lib/api.ts)                 |
+---------------------------+---------------------------+
                            |
                   HTTP / REST API
                (CORS: localhost:3000)
                            |
+---------------------------v---------------------------+
|                 FastAPI Backend (Port 8000)           |
|  - CORS & Error Handling Middleware                   |
|  - /api/health (System status probe)                  |
|  - /api/steganography/capacity (Capacity calculator)  |
|  - /api/steganography/embed (LSB synthesis)           |
|  - /api/steganography/extract (LSB recovery & verify) |
+---------------------------+---------------------------+
                            |
                   In-Memory Processing
                     (PIL / BytesIO)
                            |
+---------------------------v---------------------------+
|            Steganography Engine Protocol v1           |
|  - Magic Header: 'STEG' (4 bytes)                     |
|  - Version: 0x01 (1 byte)                             |
|  - Flags: 0x00 UTF-8 Text (1 byte)                    |
|  - Payload Length: uint32 (4 bytes)                   |
|  - Checksum: CRC32 (4 bytes)                          |
+-------------------------------------------------------+
```

---

## 3. Communication Protocol

### Health Check (`GET /api/health`)
- Used by the frontend `BackendStatus` component via client-side periodic polling (every 15s).
- Returns:
  ```json
  {
    "status": "ok",
    "application": "AI-Powered Steganography Platform",
    "version": "1.0.0"
  }
  ```

### Capacity Estimation (`POST /api/steganography/capacity`)
- Accepts a candidate PNG carrier (`multipart/form-data`).
- Validates PNG magic bytes and verifies structural integrity.
- Calculates total usable pixel coordinates $W \times H$.
- Derives available capacity using 3 bits/pixel (1 bit each in R, G, B) minus the 14-byte protocol header.
- Returns exact dimensions, total capacity, and human-readable formatting.

### Payload Embedding (`POST /api/steganography/embed`)
- Accepts a cover PNG file and a UTF-8 text message.
- Enforces payload bounds ($\text{Length} \le \text{Max Capacity}$).
- Encodes a 14-byte structured header containing the 32-bit CRC32 checksum.
- Sequentially modulates the LSB of Red, Green, and Blue pixel values.
- Preserves the Alpha channel completely untouched in RGBA carriers.
- Transmits the synthesized stego carrier as an attachment (`image/png`).

### Payload Extraction (`POST /api/steganography/extract`)
- Accepts a suspect carrier PNG file.
- Inspects the initial 112 bits (14 bytes) to parse the `STEG` magic signature and version.
- Reconstructs the indicated length of bytes from the subsequent LSBs.
- Computes CRC32 over the extracted payload bytes and verifies identity against the header checksum.
- Decodes the verified bytes as UTF-8 text.

---

## 4. Multi-Phase Roadmap

| Phase | Module | Status |
|---|---|---|
| **Phase 1** | Foundation, Architecture, Dashboard, Health Probing | **Completed** |
| **Phase 2** | PNG LSB Text Embedding, Capacity Estimator, Extraction & CRC32 | **Completed** |
| **Phase 3** | Script Concealment (Python & Bash encapsulation, AST safety) | *Planned* |
| **Phase 4** | Steganalysis Suite (Bit plane visualization, Chi-Square anomaly detection) | *Planned* |
| **Phase 5** | CLI AI-Assisted Steganalysis through the shared OpenRouter service | **Completed** |
| **Phase 6** | CLI forensic reports and evidence export | **Completed** |

## 5. Standalone CLI Foundation

The Phase 1 CLI is packaged under `backend/cli` and exposes the `stego` console command. It imports the existing `app.services.steganography` functions for embedding, extraction, and capacity/protocol behavior, and `app.services.analysis.ForensicOrchestrator` for carrier analysis and external-tool availability checks. It does not import or launch the FastAPI application, so commands run offline from the web server while sharing the same packet format, encryption, validation, and risk assessment implementation.

The existing steganography service reads both protocol versions: V1 uses a 14-byte header for plain text; V2 uses a 16-byte preamble plus JSON metadata and supports files and optional AES-256-GCM encryption. The CLI does not implement a separate packet or cryptographic format.

The CLI `ai analyze` command reuses `app.services.ai_analysis.OpenRouterAIService` and the backend OpenRouter settings directly; it does not start or call FastAPI. It can optionally run the existing forensic orchestrator, sends bounded finding summaries (not the image or recovered payload text) to the provider, and reports when forensic tools were not run. Configure `OPENROUTER_API_KEY` in `backend/.env`. The web UI still has no AI-analysis HTTP route.

The CLI `report` command runs the same forensic orchestrator and can optionally call the shared AI service. It exports local JSON or self-contained HTML, records a SHA-256 digest of the original evidence, and omits raw tool output and recovered payload text. The report is an investigative aid and does not claim legal chain-of-custody compliance. ExifTool, zsteg, and Steghide remain optional external executables, consistent with the analyzer services.

