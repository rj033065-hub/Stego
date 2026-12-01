"use client";

import { useState } from "react";
import { Check, Copy, LockKeyhole, Server, Shield } from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";
import { Toast } from "@/components/common/Feedback";

export default function SettingsPage() {
  const [copied, setCopied] = useState(false);
  const [copyError, setCopyError] = useState<string | null>(null);
  const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

  const copyEndpoint = async () => {
    try {
      await navigator.clipboard.writeText(apiUrl);
      setCopied(true);
      setCopyError(null);
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopied(false);
      setCopyError("Clipboard access is unavailable in this browser context.");
    }
  };

  return (
    <div>
      <PageHeader
        title="Settings"
        description="Review the frontend’s configured service endpoint and the security boundaries of this local workspace."
        breadcrumbs={[{ label: "Overview", href: "/dashboard" }, { label: "Settings" }]}
      />

      <div className="max-w-3xl space-y-5">
        <section className="app-surface p-5 sm:p-6">
          <div className="flex items-center gap-3 border-b border-[#292929] pb-4">
            <span className="flex h-8 w-8 items-center justify-center rounded border border-[#4c3b25] bg-[#1d1811] text-[#d6a45c]"><Server className="h-4 w-4" /></span>
            <div>
              <h2 className="text-sm font-medium text-[#e9e9eb]">Backend service</h2>
              <p className="mt-1 text-[11px] text-[#828289]">Compile-time public endpoint configuration.</p>
            </div>
          </div>
          <label htmlFor="backend-url" className="mb-2 mt-5 block text-[11px] uppercase tracking-[0.1em] text-[#a3a3aa]">Service URL</label>
          <div className="flex gap-2">
            <input id="backend-url" readOnly value={apiUrl} className="field-control h-10 min-w-0 px-3 font-mono text-xs text-[#d4d4d8]" />
            <button type="button" onClick={copyEndpoint} className="outline-button min-h-10 shrink-0 px-3 text-xs" aria-label="Copy backend URL">{copied ? <Check className="h-4 w-4 text-[#adc59b]" /> : <Copy className="h-4 w-4" />}</button>
          </div>
          <p className="mt-3 text-[11px] leading-5 text-[#77777d]">Set <code className="rounded bg-[#1b1b1b] px-1.5 py-0.5 font-mono text-[#c7ae7b]">NEXT_PUBLIC_API_URL</code> in the frontend environment and restart/rebuild to change this value. This screen does not mutate runtime API configuration.</p>
        </section>

        <section className="app-surface p-5 sm:p-6">
          <div className="flex items-center gap-3 border-b border-[#292929] pb-4">
            <span className="flex h-8 w-8 items-center justify-center rounded border border-[#4c3b25] bg-[#1d1811] text-[#d6a45c]"><Shield className="h-4 w-4" /></span>
            <h2 className="text-sm font-medium text-[#e9e9eb]">Processing boundaries</h2>
          </div>
          <ul className="mt-4 space-y-3 text-xs leading-5 text-[#96969d]">
            <li className="flex gap-2"><LockKeyhole className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#ad8b54]" />Files are submitted to the configured backend for processing; use a trusted service endpoint.</li>
            <li className="flex gap-2"><Shield className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#ad8b54]" />This application does not currently provide sign-in or account controls.</li>
            <li className="flex gap-2"><Server className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#ad8b54]" />The service exposes steganography and forensic analysis APIs; AI analysis and persisted history are not currently exposed.</li>
          </ul>
        </section>
      </div>
      {(copied || copyError) && (
        <Toast
          message={copyError ?? "Backend URL copied."}
          tone={copyError ? "error" : "success"}
          onDismiss={() => {
            setCopied(false);
            setCopyError(null);
          }}
        />
      )}
    </div>
  );
}
