import Link from "next/link";
import { ArrowRight, Database, History, Shield } from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";

export default function HistoryPage() {
  return (
    <div>
      <PageHeader
        title="Operation history"
        description="Review previous embedding, extraction, and analysis operations."
        breadcrumbs={[{ label: "Overview", href: "/dashboard" }, { label: "History" }]}
      />
      <section className="app-surface max-w-3xl p-6 sm:p-8">
        <div className="flex flex-col items-center py-10 text-center">
          <span className="flex h-12 w-12 items-center justify-center rounded border border-[#303030] bg-[#151515] text-[#85858c]"><History className="h-5 w-5" /></span>
          <h2 className="mt-5 text-sm font-medium text-[#d8d8dc]">No history is available</h2>
          <p className="mt-2 max-w-md text-xs leading-5 text-[#898990]">The backend does not expose a history or audit-log endpoint, so completed operations are not listed or reconstructed here.</p>
          <Link href="/dashboard" className="outline-button mt-5 min-h-9 px-3 text-xs">Return to overview <ArrowRight className="h-3.5 w-3.5" /></Link>
        </div>
        <div className="flex flex-col gap-3 border-t border-[#292929] pt-4 text-[11px] text-[#77777d] sm:flex-row sm:items-center sm:justify-between">
          <span className="flex items-center gap-2"><Shield className="h-3.5 w-3.5 text-[#a98a57]" />No stored session records</span>
          <span className="flex items-center gap-2"><Database className="h-3.5 w-3.5 text-[#77777d]" />History API unavailable</span>
        </div>
      </section>
    </div>
  );
}
