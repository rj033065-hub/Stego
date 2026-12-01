"use client";

import { ChangeEvent, useEffect, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  Download,
  FileLock2,
  FileUp,
  Info,
  LockKeyhole,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";
import { UploadArea } from "@/components/common/UploadArea";
import { estimateCapacity, embedSecretMessage } from "@/lib/api";
import { CapacityResponse } from "@/types";

type PayloadMode = "text" | "file";

const supportedPayloadExtensions = [".txt", ".pdf", ".py", ".sh"];

export default function HideDataPage() {
  const [carrier, setCarrier] = useState<File | null>(null);
  const [payloadMode, setPayloadMode] = useState<PayloadMode>("text");
  const [message, setMessage] = useState("");
  const [payloadFile, setPayloadFile] = useState<File | null>(null);
  const [payloadError, setPayloadError] = useState<string | null>(null);
  const [password, setPassword] = useState("");
  const [capacity, setCapacity] = useState<CapacityResponse | null>(null);
  const [capacityError, setCapacityError] = useState<string | null>(null);
  const [capacityLoading, setCapacityLoading] = useState(false);
  const [embedding, setEmbedding] = useState(false);
  const [embedError, setEmbedError] = useState<string | null>(null);
  const [output, setOutput] = useState<{ url: string; filename: string; size: number } | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  useEffect(() => {
    return () => {
      if (output?.url) URL.revokeObjectURL(output.url);
    };
  }, [output]);

  useEffect(() => {
    if (!carrier) return;

    let active = true;
    const timer = window.setTimeout(() => {
      setCapacityLoading(true);
      setCapacityError(null);
      const payload = {
        message: payloadMode === "text" && message ? message : undefined,
        payloadFile: payloadMode === "file" ? payloadFile ?? undefined : undefined,
        password: password || undefined,
      };
      estimateCapacity(carrier, payload)
        .then((response) => {
          if (active) setCapacity(response);
        })
        .catch((error: unknown) => {
          if (active) {
            setCapacity(null);
            setCapacityError(error instanceof Error ? error.message : "Could not estimate image capacity.");
          }
        })
        .finally(() => {
          if (active) setCapacityLoading(false);
        });
    }, 250);

    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [carrier, message, password, payloadFile, payloadMode]);

  const textBytes = new TextEncoder().encode(message).length;
  const payloadReady = payloadMode === "text" ? message.trim().length > 0 : payloadFile !== null;
  const tooLarge = capacity?.fits_in_image === false ||
    (payloadMode === "text" && capacity !== null && textBytes > capacity.max_payload_bytes);

  const selectCarrier = (file: File | null) => {
    setCarrier(file);
    setPreviewUrl(file ? URL.createObjectURL(file) : null);
    setCapacity(null);
    setCapacityError(null);
    setCapacityLoading(Boolean(file));
    setOutput((previous) => {
      if (previous?.url) URL.revokeObjectURL(previous.url);
      return null;
    });
    setEmbedError(null);
  };

  const selectPayloadFile = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    setCapacity(null);
    setCapacityLoading(false);
    setPayloadError(null);
    if (!file) {
      setPayloadFile(null);
      return;
    }
    const extension = file.name.slice(file.name.lastIndexOf(".")).toLowerCase();
    if (!supportedPayloadExtensions.includes(extension)) {
      setPayloadFile(null);
      setPayloadError("Choose a TXT, PDF, PY, or SH file.");
      event.target.value = "";
      return;
    }
    if (file.size > 25 * 1024 * 1024) {
      setPayloadFile(null);
      setPayloadError("Payload file exceeds the 25 MB limit.");
      event.target.value = "";
      return;
    }
    setCapacityLoading(Boolean(carrier));
    setPayloadFile(file);
  };

  const handleEmbed = async () => {
    if (!carrier || !payloadReady || tooLarge || !capacity) return;
    setEmbedding(true);
    setEmbedError(null);
    setOutput((previous) => {
      if (previous?.url) URL.revokeObjectURL(previous.url);
      return null;
    });
    try {
      const { blob, filename } = await embedSecretMessage(
        carrier,
        payloadMode === "text" ? message : payloadFile!,
        password || undefined,
      );
      setOutput({ url: URL.createObjectURL(blob), filename, size: blob.size });
    } catch (error: unknown) {
      setEmbedError(error instanceof Error ? error.message : "Failed to embed the payload.");
    } finally {
      setEmbedding(false);
    }
  };

  const usagePercent = capacity && payloadReady
    ? Math.min(100, ((capacity.payload_size_bytes ?? (payloadMode === "text" ? textBytes : payloadFile?.size ?? 0)) /
      Math.max(capacity.max_payload_bytes, 1)) * 100)
    : 0;

  return (
    <div>
      <PageHeader
        title="Embed data in an image"
        description="Conceal a text message or supported file inside a PNG carrier. Capacity and payload validation are provided by the backend."
        badge="PNG · RGB LSB"
        breadcrumbs={[{ label: "Overview", href: "/dashboard" }, { label: "Embed Data" }]}
      />

      <div className="grid gap-5 xl:grid-cols-[minmax(0,1.3fr)_minmax(300px,0.7fr)]">
        <div className="space-y-5">
          <section className="app-surface p-5 sm:p-6">
            <div className="mb-5 flex items-center gap-3 border-b border-[#292929] pb-4">
              <span className="flex h-8 w-8 items-center justify-center rounded border border-[#4c3b25] bg-[#1d1811] text-[#d6a45c]"><FileUp className="h-4 w-4" /></span>
              <div>
                <h2 className="text-sm font-medium text-[#e9e9eb]">Carrier image</h2>
                <p className="mt-1 text-[11px] text-[#828289]">Select a lossless PNG, up to 25 MB.</p>
              </div>
            </div>
            <UploadArea onFileSelect={selectCarrier} selectedFile={carrier} previewUrl={previewUrl} disabled={embedding} />

            {carrier && (
              <div className="mt-5 border-t border-[#292929] pt-4">
                {capacityLoading ? (
                  <p className="flex items-center gap-2 text-xs text-[#9b9ba1]"><RefreshCw className="h-3.5 w-3.5 animate-spin text-[#d6a45c]" />Calculating capacity with the backend…</p>
                ) : capacity ? (
                  <div className="grid gap-3 sm:grid-cols-3">
                    <div className="rounded border border-[#292929] bg-[#141414] p-3">
                      <p className="text-[10px] uppercase tracking-[0.1em] text-[#77777d]">Resolution</p>
                      <p className="mt-1.5 font-mono text-xs text-[#dedee1]">{capacity.width} × {capacity.height} <span className="text-[#77777d]">({capacity.mode})</span></p>
                    </div>
                    <div className="rounded border border-[#292929] bg-[#141414] p-3">
                      <p className="text-[10px] uppercase tracking-[0.1em] text-[#77777d]">Usable capacity</p>
                      <p className="mt-1.5 font-mono text-xs text-[#d6a45c]">{capacity.formatted_capacity}</p>
                    </div>
                    <div className="rounded border border-[#292929] bg-[#141414] p-3">
                      <p className="text-[10px] uppercase tracking-[0.1em] text-[#77777d]">Payload size</p>
                      <p className={`mt-1.5 font-mono text-xs ${tooLarge ? "text-[#e7a097]" : "text-[#dedee1]"}`}>
                        {capacity.formatted_payload_size ?? (payloadMode === "text" ? `${textBytes.toLocaleString()} B` : payloadFile ? `${(payloadFile.size / 1024).toFixed(1)} KB` : "Not selected")}
                      </p>
                    </div>
                    {payloadReady && (
                      <div className="sm:col-span-3">
                        <div className="mb-1.5 flex justify-between text-[10px] text-[#85858c]">
                          <span>Estimated payload utilization</span><span className={tooLarge ? "text-[#e7a097]" : "text-[#d6a45c]"}>{usagePercent.toFixed(1)}%</span>
                        </div>
                        <div className="h-1 overflow-hidden rounded-full bg-[#292929]">
                          <div className={`h-full transition-[width] ${tooLarge ? "bg-[#bd6c5e]" : "bg-[#c58b3a]"}`} style={{ width: `${usagePercent}%` }} />
                        </div>
                      </div>
                    )}
                  </div>
                ) : capacityError ? (
                  <p role="alert" className="flex items-start gap-2 rounded border border-[#5c3430] bg-[#211311] p-3 text-xs leading-5 text-[#e8a39b]"><AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />{capacityError}</p>
                ) : null}
              </div>
            )}
          </section>

          <section className="app-surface p-5 sm:p-6">
            <div className="mb-5 flex items-center gap-3 border-b border-[#292929] pb-4">
              <span className="flex h-8 w-8 items-center justify-center rounded border border-[#4c3b25] bg-[#1d1811] text-[#d6a45c]"><FileLock2 className="h-4 w-4" /></span>
              <div>
                <h2 className="text-sm font-medium text-[#e9e9eb]">Secret payload</h2>
                <p className="mt-1 text-[11px] text-[#828289]">Text or a supported document/script. Uploaded scripts are never executed.</p>
              </div>
            </div>

            <div className="mb-4 flex border-b border-[#303030]">
              {(["text", "file"] as const).map((mode) => (
                <button key={mode} type="button" onClick={() => { setPayloadMode(mode); setCapacity(null); setCapacityLoading(Boolean(carrier)); }} className={`border-b-2 px-4 py-2.5 text-xs capitalize transition-colors ${payloadMode === mode ? "border-[#c58b3a] text-[#e1ba76]" : "border-transparent text-[#83838a] hover:text-[#d4d4d8]"}`}>
                  {mode === "text" ? "Text message" : "File payload"}
                </button>
              ))}
            </div>

            {payloadMode === "text" ? (
              <div>
                <label htmlFor="secret-message" className="mb-2 block text-[11px] uppercase tracking-[0.1em] text-[#a3a3aa]">Message</label>
                <textarea id="secret-message" rows={6} disabled={!carrier || embedding} value={message} onChange={(event) => { setMessage(event.target.value); setCapacity(null); setCapacityLoading(Boolean(carrier)); }} placeholder={carrier ? "Enter the text to embed…" : "Select a carrier image first."} className="field-control resize-y px-3 py-3 font-mono text-xs leading-5 placeholder:text-[#66666d]" />
                <p className="mt-2 text-right text-[10px] text-[#77777d]">{textBytes.toLocaleString()} UTF-8 bytes</p>
              </div>
            ) : (
              <div>
                <label htmlFor="payload-file" className="mb-2 block text-[11px] uppercase tracking-[0.1em] text-[#a3a3aa]">Payload file · TXT / PDF / PY / SH</label>
                <input id="payload-file" type="file" accept=".txt,.pdf,.py,.sh" disabled={!carrier || embedding} onChange={selectPayloadFile} className="block w-full text-xs text-[#a1a1aa] file:mr-3 file:rounded file:border file:border-[#3a3a3a] file:bg-[#1b1b1b] file:px-3 file:py-2 file:text-xs file:text-[#d4d4d8] hover:file:border-[#70552d]" />
                {payloadFile && <p className="mt-3 text-xs text-[#b8b8bd]">{payloadFile.name} <span className="text-[#77777d]">· {(payloadFile.size / 1024).toFixed(1)} KB</span></p>}
                {payloadError && <p role="alert" className="mt-2 text-xs text-[#e8a39b]">{payloadError}</p>}
              </div>
            )}

            <div className="mt-5">
              <label htmlFor="embed-password" className="mb-2 flex items-center gap-2 text-[11px] uppercase tracking-[0.1em] text-[#a3a3aa]"><LockKeyhole className="h-3.5 w-3.5 text-[#caa05e]" />Encryption password <span className="normal-case tracking-normal text-[#69696f]">· optional</span></label>
              <input id="embed-password" type="password" autoComplete="new-password" value={password} onChange={(event) => { setPassword(event.target.value); setCapacity(null); setCapacityLoading(Boolean(carrier)); }} disabled={!carrier || embedding} placeholder="Leave blank for an unencrypted payload" className="field-control h-10 px-3 text-xs placeholder:text-[#66666d]" />
              <p className="mt-2 text-[10px] leading-5 text-[#77777d]">Encryption is handled by the backend using AES-256-GCM. Keep this password to extract the payload later.</p>
            </div>

            {tooLarge && <p role="alert" className="mt-4 flex items-center gap-2 rounded border border-[#5c3430] bg-[#211311] p-3 text-xs text-[#e8a39b]"><AlertCircle className="h-4 w-4 shrink-0" />The selected payload exceeds this carrier’s backend-reported capacity.</p>}
            <button type="button" onClick={handleEmbed} disabled={!carrier || !payloadReady || !capacity || capacityLoading || tooLarge || embedding} className="gold-button mt-5 min-h-11 w-full px-4 text-xs">
              {embedding ? <><RefreshCw className="h-4 w-4 animate-spin" />Embedding payload…</> : <><FileLock2 className="h-4 w-4" />Embed payload</>}
            </button>
            {embedError && <p role="alert" className="mt-3 flex items-start gap-2 rounded border border-[#5c3430] bg-[#211311] p-3 text-xs leading-5 text-[#e8a39b]"><AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />{embedError}</p>}
          </section>
        </div>

        <aside className="space-y-5">
          <section className="app-surface min-h-[310px] p-5 sm:p-6">
            <div className="flex items-center gap-2 border-b border-[#292929] pb-4">
              <ShieldCheck className="h-4 w-4 text-[#caa05e]" strokeWidth={1.7} />
              <h2 className="text-xs font-semibold uppercase tracking-[0.12em] text-[#d5d5d8]">Output</h2>
            </div>
            {output ? (
              <div className="pt-5">
                <div className="flex items-start gap-3 rounded border border-[#344531] bg-[#131911] p-3">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#9db88b]" />
                  <div>
                    <p className="text-xs font-medium text-[#d2e0c8]">Payload embedded successfully</p>
                    <p className="mt-1 text-[11px] text-[#8fa086]">The backend returned a downloadable PNG carrier.</p>
                  </div>
                </div>
                <dl className="mt-4 space-y-3 rounded border border-[#292929] bg-[#141414] p-3 text-xs">
                  <div className="flex justify-between gap-3"><dt className="text-[#85858c]">Output file</dt><dd className="max-w-[65%] truncate text-right text-[#d4d4d8]" title={output.filename}>{output.filename}</dd></div>
                  <div className="flex justify-between"><dt className="text-[#85858c]">File size</dt><dd className="text-[#d4d4d8]">{(output.size / 1024).toFixed(1)} KB</dd></div>
                </dl>
                <a href={output.url} download={output.filename} className="gold-button mt-4 min-h-11 w-full px-4 text-xs"><Download className="h-4 w-4" />Download PNG</a>
              </div>
            ) : (
              <div className="flex min-h-[225px] flex-col items-center justify-center text-center">
                <span className="flex h-11 w-11 items-center justify-center rounded border border-[#303030] bg-[#151515] text-[#77777d]"><Download className="h-4 w-4" /></span>
                <p className="mt-4 text-xs font-medium text-[#c9c9ce]">No output yet</p>
                <p className="mt-1 max-w-[220px] text-[11px] leading-5 text-[#77777d]">The returned PNG will be available here after a successful embed.</p>
              </div>
            )}
          </section>

          <section className="app-surface p-5">
            <div className="flex items-center gap-2 border-b border-[#292929] pb-3">
              <Info className="h-4 w-4 text-[#caa05e]" strokeWidth={1.7} />
              <h2 className="text-[11px] font-semibold uppercase tracking-[0.12em] text-[#d5d5d8]">Protocol notes</h2>
            </div>
            <ul className="mt-3 space-y-3 text-[11px] leading-5 text-[#93939a]">
              <li>PNG carrier; RGB least-significant bits are used.</li>
              <li>Optional AES-256-GCM encryption is applied by the backend.</li>
              <li>TXT, PDF, PY, and SH file payloads are supported. Scripts are stored as data and never run.</li>
            </ul>
          </section>
        </aside>
      </div>
    </div>
  );
}
