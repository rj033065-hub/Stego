"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  ArrowUpRight,
  FileSearch,
  FileUp,
  Fingerprint,
  ScanEye,
  Server,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";
import { StatusIndicator } from "@/components/common/Feedback";
import { checkAnalysisTools, checkHealth } from "@/lib/api";
import { HealthResponse } from "@/types";

const operations = [
  {
    title: "Embed data",
    detail: "Conceal text or a supported file inside a PNG carrier.",
    href: "/hide-data",
    icon: FileUp,
    tag: "Available",
  },
  {
    title: "Extract data",
    detail: "Recover and verify a hidden message or file payload.",
    href: "/extract",
    icon: FileSearch,
    tag: "Available",
  },
  {
    title: "Steganalysis",
    detail: "Inspect metadata and run the forensic tools available on your backend.",
    href: "/analyze",
    icon: ScanEye,
    tag: "Backend tools",
  },
  {
    title: "AI analysis",
    detail: "AI interpretation is not yet exposed by a backend endpoint.",
    href: "/ai-analysis",
    icon: Sparkles,
    tag: "Unavailable",
  },
];

export default function DashboardPage() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthLoading, setHealthLoading] = useState(true);
  const [toolAvailability, setToolAvailability] = useState<Record<string, boolean> | null>(null);

  useEffect(() => {
    let active = true;
    Promise.allSettled([checkHealth(), checkAnalysisTools()]).then(([healthResult, toolsResult]) => {
      if (!active) return;
      if (healthResult.status === "fulfilled") setHealth(healthResult.value);
      if (toolsResult.status === "fulfilled") setToolAvailability(toolsResult.value);
      setHealthLoading(false);
    });
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="relative isolate">
      <div className="relative z-10">
      <PageHeader
        title="Welcome to your workspace"
        description="A focused environment for image steganography, payload recovery, and defensive forensic inspection."
        breadcrumbs={[{ label: "Overview" }]}
      />

      <section className="mb-9 rounded border border-[#3b3326] bg-[linear-gradient(110deg,#17140f,#111111_58%)] p-5 sm:p-7">
        <div className="flex flex-col gap-5 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-start gap-4">
            <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded border border-[#574328] bg-[#211b12] text-[#d6a45c]"><Fingerprint className="h-5 w-5" /></span>
            <div>
              <p className="text-sm font-medium text-[#eeeef0]">Image intelligence, without the noise.</p>
              <p className="mt-1.5 max-w-2xl text-xs leading-5 text-[#a1a1aa]">Operations are sent to the configured backend. This workspace does not invent activity records or retain a local operation history.</p>
            </div>
          </div>
          <Link href="/hide-data" className="gold-button min-h-10 shrink-0 px-4 text-xs">Start an operation <ArrowUpRight className="h-4 w-4" /></Link>
        </div>
      </section>

      <section className="mb-10">
        <div className="mb-4 flex items-end justify-between gap-4">
          <div>
            <p className="eyebrow">Operations</p>
            <h2 className="mt-2 text-lg font-medium tracking-tight text-[#ededee]">Choose a module</h2>
          </div>
          <span className="hidden text-[11px] text-[#74747b] sm:block">Select a tool to continue</span>
        </div>
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          {operations.map(({ title, detail, href, icon: Icon, tag }) => (
            <Link key={href} href={href} className="group app-surface flex min-h-[190px] flex-col justify-between p-5 transition-colors hover:border-[#594428] hover:bg-[#15130f]">
              <div>
                <div className="flex items-center justify-between">
                  <Icon className="h-[18px] w-[18px] text-[#caa05e]" strokeWidth={1.7} />
                  <span className={`text-[9px] uppercase tracking-[0.12em] ${tag === "Unavailable" ? "text-[#77777d]" : "text-[#a58b60]"}`}>{tag}</span>
                </div>
                <h3 className="mt-6 text-sm font-medium text-[#e5e5e7]">{title}</h3>
                <p className="mt-2 text-xs leading-5 text-[#929299]">{detail}</p>
              </div>
              <span className="mt-5 flex items-center justify-between border-t border-[#292929] pt-3 text-[11px] text-[#929299] group-hover:text-[#d6a45c]">
                Open module <ArrowUpRight className="h-3.5 w-3.5 transition-transform group-hover:-translate-y-0.5 group-hover:translate-x-0.5" />
              </span>
            </Link>
          ))}
        </div>
      </section>

      <div className="grid gap-4 lg:grid-cols-[1fr_1.15fr]">
        <section className="app-surface p-5 sm:p-6">
          <div className="flex items-center gap-2 border-b border-[#292929] pb-4">
            <Server className="h-4 w-4 text-[#caa05e]" strokeWidth={1.7} />
            <h2 className="text-xs font-semibold uppercase tracking-[0.12em] text-[#d5d5d8]">System status</h2>
          </div>
          <dl className="mt-2 divide-y divide-[#242424] text-xs">
            <div className="flex items-center justify-between gap-3 py-3">
              <dt className="text-[#909097]">Backend API</dt>
              <dd><StatusIndicator status={healthLoading ? "checking" : health ? "available" : "unavailable"} label={healthLoading ? "Checking" : health ? `${health.status} · v${health.version}` : "Unavailable"} /></dd>
            </div>
            <div className="flex items-center justify-between gap-3 py-3">
              <dt className="text-[#909097]">Carrier method</dt>
              <dd className="text-[#d5d5d8]">PNG · RGB LSB</dd>
            </div>
            <div className="flex items-center justify-between gap-3 py-3">
              <dt className="text-[#909097]">Payload integrity</dt>
              <dd className="text-[#d5d5d8]">CRC32 validation</dd>
            </div>
          </dl>
          <div className="mt-4 flex items-center gap-2 border-t border-[#292929] pt-4 text-[11px] text-[#77777d]">
            <ShieldCheck className="h-3.5 w-3.5 text-[#a98a57]" />
            Availability shown is reported by the configured service.
          </div>
        </section>

        <section className="app-surface p-5 sm:p-6">
          <div className="flex items-center justify-between gap-3 border-b border-[#292929] pb-4">
            <div className="flex items-center gap-2">
              <ScanEye className="h-4 w-4 text-[#caa05e]" strokeWidth={1.7} />
              <h2 className="text-xs font-semibold uppercase tracking-[0.12em] text-[#d5d5d8]">Forensic tool availability</h2>
            </div>
            <Link href="/analyze" className="text-[11px] text-[#c9a96f] hover:text-[#e3bf7e]">Open analysis</Link>
          </div>
          {toolAvailability ? (
            <div className="mt-2 divide-y divide-[#242424]">
              {Object.entries(toolAvailability).map(([tool, available]) => (
                <div key={tool} className="flex items-center justify-between py-3 text-xs">
                  <span className="capitalize text-[#b8b8bd]">{tool}</span>
                  <StatusIndicator status={available ? "available" : "unavailable"} label={available ? "Available" : "Not installed"} />
                </div>
              ))}
            </div>
          ) : (
            <div className="flex min-h-[142px] items-center gap-3 text-xs text-[#8c8c93]">
              <span className="h-1.5 w-1.5 rounded-full bg-[#55555a]" />
              {healthLoading ? "Checking backend-reported tool status…" : "Tool status is unavailable while the backend is offline."}
            </div>
          )}
          <div className="mt-2 border-t border-[#292929] pt-4 text-[11px] text-[#77777d]">No recent operations are available. History is not stored by the backend.</div>
        </section>
      </div>
      </div>
    </div>
  );
}
