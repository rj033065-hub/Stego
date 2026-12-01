"use client";

import { useEffect, useState } from "react";
import {
  AlertCircle,
  FileSearch,
  Info,
  RefreshCw,
  ScanEye,
  Shield,
} from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";
import { LoadingSkeleton, RiskIndicator, StatusIndicator } from "@/components/common/Feedback";
import { UploadArea } from "@/components/common/UploadArea";
import { analyzeCarrier, checkAnalysisTools } from "@/lib/api";
import { AnalysisResponse } from "@/types";

const toolNames = ["exiftool", "zsteg", "steghide"];

function displayValue(value: unknown): string {
  if (typeof value === "string") return value;
  if (value === null || value === undefined) return "Not reported";
  return JSON.stringify(value, null, 2);
}

export default function AnalyzePage() {
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [toolAvailability, setToolAvailability] = useState<Record<string, boolean> | null>(null);
  const [toolsError, setToolsError] = useState<string | null>(null);
  const [analysis, setAnalysis] = useState<AnalysisResponse | null>(null);
  const [analysisError, setAnalysisError] = useState<string | null>(null);
  const [analyzing, setAnalyzing] = useState(false);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  useEffect(() => {
    let active = true;
    checkAnalysisTools()
      .then((availability) => {
        if (active) {
          setToolAvailability(availability);
          setToolsError(null);
        }
      })
      .catch((error: unknown) => {
        if (active) setToolsError(error instanceof Error ? error.message : "Tool status is unavailable.");
      });
    return () => {
      active = false;
    };
  }, []);

  const handleAnalyze = async () => {
    if (!file) return;
    setAnalyzing(true);
    setAnalysis(null);
    setAnalysisError(null);
    try {
      setAnalysis(await analyzeCarrier(file));
    } catch (error: unknown) {
      setAnalysisError(error instanceof Error ? error.message : "The backend could not analyze this carrier.");
    } finally {
      setAnalyzing(false);
    }
  };

  const resetFile = (selected: File | null) => {
    setFile(selected);
    setPreviewUrl(selected ? URL.createObjectURL(selected) : null);
    setAnalysis(null);
    setAnalysisError(null);
  };

  return (
    <div>
      <PageHeader
        title="Steganalysis"
        description="Inspect a suspect image with the configured forensic service. Results, risk assessment, and tool availability are returned by the backend."
        badge="Forensic report"
        breadcrumbs={[{ label: "Overview", href: "/dashboard" }, { label: "Steganalysis" }]}
      />

      <div className="grid gap-5 xl:grid-cols-[minmax(300px,0.78fr)_minmax(0,1.22fr)]">
        <div className="space-y-5">
          <section className="app-surface p-5 sm:p-6">
            <div className="mb-5 flex items-center gap-3 border-b border-[#292929] pb-4">
              <span className="flex h-8 w-8 items-center justify-center rounded border border-[#4c3b25] bg-[#1d1811] text-[#d6a45c]"><ScanEye className="h-4 w-4" /></span>
              <div>
                <h2 className="text-sm font-medium text-[#e9e9eb]">Evidence image</h2>
                <p className="mt-1 text-[11px] text-[#828289]">PNG, JPEG, or BMP · Up to 25 MB</p>
              </div>
            </div>
            <UploadArea
              onFileSelect={resetFile}
              selectedFile={file}
              previewUrl={previewUrl}
              disabled={analyzing}
              accept="image/png,image/jpeg,image/bmp"
              acceptedExtensions={[".png", ".jpg", ".jpeg", ".bmp"]}
              guidance="PNG / JPEG / BMP · Up to 25 MB"
            />
            <button type="button" onClick={handleAnalyze} disabled={!file || analyzing} className="gold-button mt-5 min-h-11 w-full px-4 text-xs">
              {analyzing ? <><RefreshCw className="h-4 w-4 animate-spin" />Running analysis…</> : <><FileSearch className="h-4 w-4" />Analyze image</>}
            </button>
            {analysisError && <p role="alert" className="mt-4 flex items-start gap-2 rounded border border-[#5c3430] bg-[#211311] p-3 text-xs leading-5 text-[#e8a39b]"><AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />{analysisError}</p>}
          </section>

          <section className="app-surface p-5 sm:p-6">
            <div className="flex items-center justify-between gap-3 border-b border-[#292929] pb-4">
              <div className="flex items-center gap-2">
                <Shield className="h-4 w-4 text-[#caa05e]" strokeWidth={1.7} />
                <h2 className="text-xs font-semibold uppercase tracking-[0.12em] text-[#d5d5d8]">Tool availability</h2>
              </div>
              {toolsError && <button type="button" onClick={() => { setToolsError(null); checkAnalysisTools().then(setToolAvailability).catch((error: unknown) => setToolsError(error instanceof Error ? error.message : "Tool status is unavailable.")); }} className="text-[10px] text-[#c9a96f] hover:text-[#e3bf7e]">Retry</button>}
            </div>
            {toolAvailability ? (
              <div className="mt-2 divide-y divide-[#242424]">
                {toolNames.map((tool) => (
                  <div key={tool} className="flex items-center justify-between py-3 text-xs">
                    <span className="capitalize text-[#b8b8bd]">{tool}</span>
                    <StatusIndicator status={toolAvailability[tool] ? "available" : "unavailable"} />
                  </div>
                ))}
              </div>
            ) : (
              <p className="mt-4 text-xs leading-5 text-[#88888e]">{toolsError ?? "Checking the backend for installed tools…"}</p>
            )}
          </section>
          <p className="flex items-start gap-2 px-1 text-[11px] leading-5 text-[#77777d]"><Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#9b8154]" />An unavailable tool is reported as unavailable; no result is inferred for it.</p>
        </div>

        <section className="app-surface min-h-[530px] p-5 sm:p-6">
          <div className="flex items-center justify-between gap-3 border-b border-[#292929] pb-4">
            <div className="flex items-center gap-2">
              <FileSearch className="h-4 w-4 text-[#caa05e]" strokeWidth={1.7} />
              <h2 className="text-xs font-semibold uppercase tracking-[0.12em] text-[#d5d5d8]">Analysis report</h2>
            </div>
            {analysis && <span className="text-[10px] font-mono text-[#77777d]">{analysis.format_info.filename}</span>}
          </div>

          {analysis ? (
            <div className="space-y-5 pt-5">
              <RiskIndicator level={analysis.risk_assessment.risk_level} summary={`${analysis.risk_assessment.summary} (${analysis.risk_assessment.indicator_count} finding(s))`} />

              <div>
                <h3 className="mb-2 text-[10px] font-semibold uppercase tracking-[0.12em] text-[#909097]">Evidence metadata</h3>
                <dl className="grid gap-2 sm:grid-cols-2">
                  {[
                    ["Filename", analysis.format_info.filename],
                    ["Format", analysis.format_info.extension.toUpperCase()],
                    ["File size", analysis.format_info.formatted_size],
                    ["Supported by", [analysis.format_info.is_png && "PNG", analysis.format_info.is_jpeg && "JPEG", analysis.format_info.is_bmp && "BMP"].filter(Boolean).join(", ") || "Backend-reported"],
                  ].map(([label, value]) => (
                    <div key={label} className="rounded border border-[#292929] bg-[#141414] p-3"><dt className="text-[10px] uppercase tracking-[0.1em] text-[#77777d]">{label}</dt><dd className="mt-1.5 break-words text-xs text-[#d4d4d8]">{value}</dd></div>
                  ))}
                </dl>
              </div>

              <div>
                <h3 className="mb-2 text-[10px] font-semibold uppercase tracking-[0.12em] text-[#909097]">Findings</h3>
                {analysis.risk_assessment.indicators.length ? (
                  <div className="space-y-2">
                    {analysis.risk_assessment.indicators.map((indicator, index) => (
                      <article key={`${String(indicator.type)}-${index}`} className="rounded border border-[#303030] bg-[#141414] p-3">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <h4 className="text-xs font-medium text-[#dedee1]">{displayValue(indicator.type)}</h4>
                          <span className="text-[9px] uppercase tracking-[0.1em] text-[#b99a61]">{displayValue(indicator.severity)}</span>
                        </div>
                        <p className="mt-2 text-xs leading-5 text-[#9999a0]">{displayValue(indicator.detail)}</p>
                        {indicator.channel !== undefined && <p className="mt-2 font-mono text-[10px] text-[#77777d]">Channel: {displayValue(indicator.channel)}</p>}
                      </article>
                    ))}
                  </div>
                ) : <p className="rounded border border-[#292929] bg-[#141414] p-3 text-xs text-[#929299]">The backend returned no suspicious indicators.</p>}
              </div>

              <div className="grid gap-3 lg:grid-cols-3">
                {toolNames.map((tool) => {
                  const result = analysis[tool as keyof Pick<AnalysisResponse, "exiftool" | "zsteg" | "steghide">];
                  return (
                    <details key={tool} className="group rounded border border-[#303030] bg-[#111]">
                      <summary className="cursor-pointer list-none px-3 py-3 text-xs text-[#c8c8cd] marker:hidden">
                        <span className="flex items-center justify-between capitalize">{tool}<span className="text-[#77777d] transition-transform group-open:rotate-90">›</span></span>
                      </summary>
                      <pre className="app-scrollbar max-h-56 overflow-auto border-t border-[#292929] p-3 font-mono text-[10px] leading-4 text-[#9999a0]">{displayValue(result)}</pre>
                    </details>
                  );
                })}
              </div>

              {!!analysis.risk_assessment.limitations.length && (
                <div className="rounded border border-[#39352c] bg-[#171510] p-3">
                  <h3 className="text-[10px] font-semibold uppercase tracking-[0.12em] text-[#c9aa70]">Limitations</h3>
                  <ul className="mt-2 space-y-1.5 text-[11px] leading-5 text-[#a19a8c]">{analysis.risk_assessment.limitations.map((limitation, index) => <li key={`${limitation}-${index}`}>· {limitation}</li>)}</ul>
                </div>
              )}
            </div>
          ) : (
            <div className="flex min-h-[440px] flex-col items-center justify-center px-4 text-center">
              <span className="flex h-11 w-11 items-center justify-center rounded border border-[#303030] bg-[#151515] text-[#77777d]"><ScanEye className="h-4 w-4" /></span>
              <p className="mt-4 text-xs font-medium text-[#c9c9ce]">{analyzing ? "Analysis in progress" : "No report generated"}</p>
              <p className="mt-1 max-w-xs text-[11px] leading-5 text-[#77777d]">{analyzing ? "Waiting for analysis results from the configured backend." : "Choose an image and run steganalysis to view backend findings and tool-specific output."}</p>
              {analyzing && <LoadingSkeleton className="mt-5 w-full max-w-sm text-left" />}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
