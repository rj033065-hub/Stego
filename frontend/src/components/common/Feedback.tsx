import { AlertCircle, CheckCircle2, Info, LucideIcon, X } from "lucide-react";
import { ReactNode } from "react";

type Availability = "available" | "unavailable" | "checking";

export function StatusIndicator({ status, label }: { status: Availability; label?: string }) {
  const text = label ?? (status === "checking" ? "Checking" : status === "available" ? "Available" : "Unavailable");
  return (
    <span className={`inline-flex items-center gap-2 text-xs ${
      status === "available" ? "text-[#adc59b]" : status === "checking" ? "text-[#99999f]" : "text-[#85858c]"
    }`}>
      <span className={`h-1.5 w-1.5 rounded-full ${
        status === "available" ? "bg-[#8ba779]" : status === "checking" ? "bg-[#898990]" : "bg-[#55555a]"
      }`} />
      {text}
    </span>
  );
}

export function RiskIndicator({ level, summary }: { level: string; summary: string }) {
  const normalized = level.toLowerCase();
  const tone = normalized === "high"
    ? "border-[#633b35] bg-[#211311] text-[#e8a39b]"
    : normalized === "medium"
      ? "border-[#65502e] bg-[#211b12] text-[#e0bd79]"
      : normalized === "low"
        ? "border-[#394934] bg-[#141a12] text-[#b3c79f]"
        : "border-[#393939] bg-[#171717] text-[#b2b2b8]";

  return (
    <div className={`rounded border p-4 ${tone}`}>
      <p className="text-[10px] font-semibold uppercase tracking-[0.12em]">Backend risk assessment · {level}</p>
      <p className="mt-2 text-xs leading-5">{summary}</p>
    </div>
  );
}

export function ResultsPanel({
  icon: Icon,
  title,
  children,
  className = "",
}: {
  icon: LucideIcon;
  title: string;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section className={`app-surface p-5 sm:p-6 ${className}`}>
      <div className="mb-5 flex items-center gap-2 border-b border-[#292929] pb-4">
        <Icon className="h-4 w-4 text-[#caa05e]" strokeWidth={1.7} />
        <h2 className="text-xs font-semibold uppercase tracking-[0.12em] text-[#d5d5d8]">{title}</h2>
      </div>
      {children}
    </section>
  );
}

export function LoadingSkeleton({ className = "" }: { className?: string }) {
  return (
    <div aria-label="Loading" className={`animate-pulse space-y-3 ${className}`}>
      <div className="h-3 w-1/3 rounded bg-[#292929]" />
      <div className="h-3 w-full rounded bg-[#242424]" />
      <div className="h-3 w-4/5 rounded bg-[#242424]" />
    </div>
  );
}

export function Toast({
  message,
  tone = "success",
  onDismiss,
}: {
  message: string;
  tone?: "success" | "error" | "info";
  onDismiss: () => void;
}) {
  const Icon = tone === "success" ? CheckCircle2 : tone === "error" ? AlertCircle : Info;
  const color = tone === "error" ? "text-[#e8a39b]" : tone === "success" ? "text-[#adc59b]" : "text-[#d6a45c]";

  return (
    <div role={tone === "error" ? "alert" : "status"} className="fixed bottom-5 right-5 z-50 flex max-w-[calc(100vw-2.5rem)] items-center gap-3 rounded border border-[#393939] bg-[#171717] px-4 py-3 text-xs text-[#e4e4e7] shadow-xl">
      <Icon className={`h-4 w-4 shrink-0 ${color}`} />
      <span>{message}</span>
      <button type="button" onClick={onDismiss} aria-label="Dismiss notification" className="ml-1 rounded p-1 text-[#85858c] hover:bg-[#252525] hover:text-white"><X className="h-3.5 w-3.5" /></button>
    </div>
  );
}
