import Link from "next/link";
import { AlertTriangle, ArrowRight, FileCode2, FileText, ShieldCheck } from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";

export default function ScriptHidingPage() {
  return (
    <div>
      <PageHeader
        title="Script payloads"
        description="The existing file payload endpoint supports Python and shell scripts as data embedded in PNG carriers."
        badge="File payload mode"
        breadcrumbs={[{ label: "Overview", href: "/dashboard" }, { label: "Script Payloads" }]}
      />
      <div className="grid gap-4 md:grid-cols-2">
        <section className="app-surface p-5 sm:p-6">
          <div className="flex items-center gap-3">
            <FileCode2 className="h-5 w-5 text-[#d6a45c]" strokeWidth={1.7} />
            <h2 className="text-sm font-medium text-[#e9e9eb]">Supported script files</h2>
          </div>
          <div className="mt-5 space-y-3">
            {[".py", ".sh"].map((extension) => <div key={extension} className="flex items-center gap-3 rounded border border-[#292929] bg-[#141414] p-3"><FileText className="h-4 w-4 text-[#88888e]" /><span className="font-mono text-xs text-[#d4d4d8]">{extension}</span><span className="ml-auto text-[10px] text-[#77777d]">File payload</span></div>)}
          </div>
          <Link href="/hide-data" className="gold-button mt-5 min-h-10 px-4 text-xs">Open embed workspace <ArrowRight className="h-4 w-4" /></Link>
        </section>
        <section className="app-surface p-5 sm:p-6">
          <div className="flex items-center gap-3">
            <ShieldCheck className="h-5 w-5 text-[#d6a45c]" strokeWidth={1.7} />
            <h2 className="text-sm font-medium text-[#e9e9eb]">Safety boundary</h2>
          </div>
          <div className="mt-5 flex items-start gap-3 rounded border border-[#5c4a2d] bg-[#211b12] p-4 text-xs leading-5 text-[#ddc48e]">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
            <p>Script payloads are transferred and embedded as file bytes. The frontend does not execute uploaded or recovered scripts, and does not perform script sandboxing.</p>
          </div>
          <p className="mt-4 text-xs leading-5 text-[#929299]">PDF and TXT files are supported in the same file payload workflow. The backend validates file formats and handles optional encryption.</p>
        </section>
      </div>
    </div>
  );
}
