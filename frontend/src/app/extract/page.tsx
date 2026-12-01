"use client";

import { useEffect, useState } from "react";
import {
  AlertCircle,
  Check,
  CheckCircle2,
  Copy,
  Download,
  FileSearch,
  LockKeyhole,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";
import { UploadArea } from "@/components/common/UploadArea";
import { extractSecretMessage } from "@/lib/api";
import { ExtractResponse } from "@/types";

export default function ExtractPage() {
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [password, setPassword] = useState("");
  const [isExtracting, setIsExtracting] = useState(false);
  const [extractError, setExtractError] = useState<string | null>(null);
  const [extractedData, setExtractedData] = useState<ExtractResponse | null>(null);
  const [copied, setCopied] = useState(false);
  const [copyError, setCopyError] = useState<string | null>(null);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const handleFileSelect = (selectedFile: File | null) => {
    setFile(selectedFile);
    setPreviewUrl(selectedFile ? URL.createObjectURL(selectedFile) : null);
    setExtractError(null);
    setExtractedData(null);
    setCopied(false);
    setCopyError(null);
  };

  const handleExtract = async () => {
    if (!file) return;
    setIsExtracting(true);
    setExtractError(null);
    setExtractedData(null);
    try {
      const result = await extractSecretMessage(file, password || undefined);
      setExtractedData(result);
    } catch (error: unknown) {
      const message = error instanceof Error ? error.message : "Extraction failed.";
      setExtractError(message);
    } finally {
      setIsExtracting(false);
    }
  };

  const handleCopy = async () => {
    if (!extractedData?.secret_text) return;
    try {
      await navigator.clipboard.writeText(extractedData.secret_text);
      setCopied(true);
      setCopyError(null);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopyError("Clipboard access is unavailable in this browser context.");
    }
  };

  const handleDownload = () => {
    if (!extractedData?.file_data_base64) return;
    const binary = window.atob(extractedData.file_data_base64);
    const bytes = new Uint8Array(binary.length);
    for (let index = 0; index < binary.length; index += 1) bytes[index] = binary.charCodeAt(index);
    const blob = new Blob([bytes], { type: extractedData.mime_type || "application/octet-stream" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = extractedData.filename || "extracted-payload";
    anchor.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div>
      <PageHeader
        title="Extract hidden data"
        description="Inspect a PNG carrier, provide a password if it is encrypted, and verify the backend-returned payload before download."
        badge="PNG · CRC32"
        breadcrumbs={[{ label: "Overview", href: "/dashboard" }, { label: "Extract Data" }]}
      />

      <div className="grid gap-5 xl:grid-cols-[minmax(300px,0.82fr)_minmax(0,1.18fr)]">
        <div className="space-y-5">
          <section className="app-surface p-5 sm:p-6">
            <div className="mb-5 flex items-center gap-3 border-b border-[#292929] pb-4">
              <span className="flex h-8 w-8 items-center justify-center rounded border border-[#4c3b25] bg-[#1d1811] text-[#d6a45c]"><FileSearch className="h-4 w-4" /></span>
              <div>
                <h2 className="text-sm font-medium text-[#e9e9eb]">Carrier image</h2>
                <p className="mt-1 text-[11px] text-[#828289]">Select a steganographic PNG, up to 25 MB.</p>
              </div>
            </div>
            <UploadArea onFileSelect={handleFileSelect} selectedFile={file} previewUrl={previewUrl} disabled={isExtracting} />
            <div className="mt-5">
              <label htmlFor="extract-password" className="mb-2 flex items-center gap-2 text-[11px] uppercase tracking-[0.1em] text-[#a3a3aa]"><LockKeyhole className="h-3.5 w-3.5 text-[#caa05e]" />Decryption password <span className="normal-case tracking-normal text-[#69696f]">· if required</span></label>
              <input id="extract-password" type="password" autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} disabled={!file || isExtracting} placeholder="Enter payload password" className="field-control h-10 px-3 text-xs placeholder:text-[#66666d]" />
            </div>
            <button type="button" onClick={handleExtract} disabled={!file || isExtracting} className="gold-button mt-5 min-h-11 w-full px-4 text-xs">
              {isExtracting ? <><RefreshCw className="h-4 w-4 animate-spin" />Inspecting carrier…</> : <><FileSearch className="h-4 w-4" />Extract payload</>}
            </button>
            {extractError && (
              <div role="alert" className="mt-4 flex items-start gap-2 rounded border border-[#5c3430] bg-[#211311] p-3 text-xs leading-5 text-[#e8a39b]">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                <div><p className="font-medium">Extraction could not be completed</p><p className="mt-1">{extractError}</p></div>
              </div>
            )}
          </section>
          <section className="app-surface p-5">
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-[#caa05e]" strokeWidth={1.7} />
              <h2 className="text-[11px] font-semibold uppercase tracking-[0.12em] text-[#d5d5d8]">Verification</h2>
            </div>
            <p className="mt-3 text-xs leading-5 text-[#929299]">Encrypted payloads require the original password. The backend verifies payload integrity and returns content only after successful extraction.</p>
          </section>
        </div>

        <section className="app-surface min-h-[420px] p-5 sm:p-6">
          <div className="flex items-center justify-between gap-3 border-b border-[#292929] pb-4">
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-[#caa05e]" strokeWidth={1.7} />
              <h2 className="text-xs font-semibold uppercase tracking-[0.12em] text-[#d5d5d8]">Recovered payload</h2>
            </div>
            {extractedData?.secret_text && (
              <button type="button" onClick={handleCopy} className="outline-button min-h-8 px-2.5 text-[11px]">
                {copied ? <Check className="h-3.5 w-3.5 text-[#9db88b]" /> : <Copy className="h-3.5 w-3.5" />}
                {copied ? "Copied" : "Copy text"}
              </button>
            )}
          </div>

          {copyError && <p role="alert" className="mt-3 text-xs text-[#e8a39b]">{copyError}</p>}
          {extractedData ? (
            <div className="pt-5">
              <div className="flex flex-col gap-3 rounded border border-[#344531] bg-[#131911] p-3 sm:flex-row sm:items-center sm:justify-between">
                <div className="flex items-center gap-2 text-xs text-[#d2e0c8]">
                  <CheckCircle2 className="h-4 w-4 shrink-0 text-[#9db88b]" />
                  <span>{extractedData.checksum_verified ? "Integrity verified" : "Payload returned — checksum not verified"}</span>
                </div>
                <span className="font-mono text-[10px] text-[#91a386]">CRC32 {extractedData.crc32}</span>
              </div>

              {extractedData.payload_type === "file" ? (
                <div className="mt-5 rounded border border-[#303030] bg-[#141414] p-4">
                  <p className="text-[10px] uppercase tracking-[0.12em] text-[#818188]">File payload</p>
                  <p className="mt-2 break-all text-sm font-medium text-[#e6e6e8]">{extractedData.filename || "Recovered file"}</p>
                  <p className="mt-1 text-xs text-[#929299]">{extractedData.mime_type || "Unknown type"} · {extractedData.formatted_payload_length}</p>
                  {extractedData.file_data_base64 ? (
                    <button type="button" onClick={handleDownload} className="gold-button mt-4 min-h-10 px-4 text-xs"><Download className="h-4 w-4" />Download recovered file</button>
                  ) : <p className="mt-3 text-xs text-[#77777d]">No downloadable file data was returned by the backend.</p>}
                </div>
              ) : (
                <div className="mt-5">
                  <p className="mb-2 text-[10px] uppercase tracking-[0.12em] text-[#818188]">Extracted text</p>
                  <pre className="app-scrollbar max-h-[360px] min-h-36 overflow-auto whitespace-pre-wrap break-words rounded border border-[#303030] bg-[#0d0d0d] p-4 font-mono text-xs leading-6 text-[#d8d8dc]">{extractedData.secret_text ?? ""}</pre>
                </div>
              )}

              <dl className="mt-5 grid gap-2 border-t border-[#292929] pt-4 text-xs sm:grid-cols-2">
                <div className="rounded border border-[#292929] bg-[#141414] p-3"><dt className="text-[10px] uppercase tracking-[0.1em] text-[#77777d]">Payload length</dt><dd className="mt-1.5 text-[#d4d4d8]">{extractedData.formatted_payload_length} ({extractedData.payload_length_bytes.toLocaleString()} bytes)</dd></div>
                <div className="rounded border border-[#292929] bg-[#141414] p-3"><dt className="text-[10px] uppercase tracking-[0.1em] text-[#77777d]">Carrier dimensions</dt><dd className="mt-1.5 text-[#d4d4d8]">{extractedData.image_dimensions}</dd></div>
                <div className="rounded border border-[#292929] bg-[#141414] p-3"><dt className="text-[10px] uppercase tracking-[0.1em] text-[#77777d]">Encryption</dt><dd className="mt-1.5 text-[#d4d4d8]">{extractedData.is_encrypted ? "AES-GCM protected" : "Not encrypted"}</dd></div>
                <div className="rounded border border-[#292929] bg-[#141414] p-3"><dt className="text-[10px] uppercase tracking-[0.1em] text-[#77777d]">Protocol</dt><dd className="mt-1.5 text-[#d4d4d8]">Version {extractedData.version}</dd></div>
              </dl>
            </div>
          ) : (
            <div className="flex min-h-[330px] flex-col items-center justify-center px-4 text-center">
              <span className="flex h-11 w-11 items-center justify-center rounded border border-[#303030] bg-[#151515] text-[#77777d]"><FileSearch className="h-4 w-4" /></span>
              <p className="mt-4 text-xs font-medium text-[#c9c9ce]">Waiting for a carrier</p>
              <p className="mt-1 max-w-xs text-[11px] leading-5 text-[#77777d]">Extraction results and file downloads will appear here only when returned by the backend.</p>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
