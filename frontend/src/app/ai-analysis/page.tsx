import Link from "next/link";
import { AlertTriangle, ArrowRight, BrainCircuit, FileSearch, Info, Sparkles } from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";

export default function AiAnalysisPage() {
  return (
    <div>
      <PageHeader
        title="AI analysis"
        description="A dedicated place for assisted forensic interpretation. AI analysis is not currently exposed by this project’s backend."
        badge="Unavailable"
        breadcrumbs={[{ label: "Overview", href: "/dashboard" }, { label: "AI Analysis" }]}
      />

      <div className="grid gap-5 xl:grid-cols-[minmax(300px,0.82fr)_minmax(0,1.18fr)]">
        <section className="app-surface p-5 sm:p-6">
          <div className="flex items-center gap-3 border-b border-[#292929] pb-4">
            <span className="flex h-9 w-9 items-center justify-center rounded border border-[#4c3b25] bg-[#1d1811] text-[#d6a45c]"><BrainCircuit className="h-[18px] w-[18px]" /></span>
            <div>
              <h2 className="text-sm font-medium text-[#e9e9eb]">Analysis request</h2>
              <p className="mt-1 text-[11px] text-[#828289]">No request will be sent until a backend endpoint exists.</p>
            </div>
          </div>
          <label htmlFor="ai-analysis-prompt" className="mb-2 mt-5 block text-[11px] uppercase tracking-[0.1em] text-[#a3a3aa]">Prompt</label>
          <textarea id="ai-analysis-prompt" disabled rows={7} placeholder="AI analysis is unavailable because no corresponding API route is configured." className="field-control resize-y px-3 py-3 text-xs leading-5 placeholder:text-[#77777d]" />
          <button type="button" disabled className="outline-button mt-4 min-h-11 w-full px-4 text-xs"><Sparkles className="h-4 w-4" />Analysis unavailable</button>
          <div role="status" className="mt-4 flex items-start gap-2 rounded border border-[#5c4a2d] bg-[#211b12] p-3 text-xs leading-5 text-[#ddc48e]">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
            <p>The backend configuration contains an OpenRouter setting, but no AI analysis endpoint exists in the API routes. The key stays server-side; this interface does not call OpenRouter directly.</p>
          </div>
        </section>

        <section className="app-surface min-h-[420px] p-5 sm:p-6">
          <div className="flex items-center gap-2 border-b border-[#292929] pb-4">
            <Sparkles className="h-4 w-4 text-[#caa05e]" strokeWidth={1.7} />
            <h2 className="text-xs font-semibold uppercase tracking-[0.12em] text-[#d5d5d8]">AI response</h2>
          </div>
          <div className="flex min-h-[350px] flex-col items-center justify-center px-4 text-center">
            <span className="flex h-11 w-11 items-center justify-center rounded border border-[#303030] bg-[#151515] text-[#77777d]"><Info className="h-4 w-4" /></span>
            <p className="mt-4 text-xs font-medium text-[#c9c9ce]">No AI report available</p>
            <p className="mt-1 max-w-sm text-[11px] leading-5 text-[#77777d]">Risk summaries, findings, and recommendations will appear when a secure backend AI endpoint is implemented. No response or risk score is fabricated.</p>
            <Link href="/analyze" className="outline-button mt-5 min-h-9 px-3 text-[11px]"><FileSearch className="h-3.5 w-3.5" />Use available steganalysis <ArrowRight className="h-3.5 w-3.5" /></Link>
          </div>
        </section>
      </div>
    </div>
  );
}
