"use client";

import { Menu } from "lucide-react";
import { usePathname } from "next/navigation";
import { BackendStatus } from "./BackendStatus";

interface HeaderProps {
  onMobileMenuToggle?: () => void;
}

const pageTitles: Record<string, string> = {
  "/dashboard": "Overview",
  "/hide-data": "Embed Data",
  "/extract": "Extract Data",
  "/analyze": "Steganalysis",
  "/ai-analysis": "AI Analysis",
  "/history": "History",
  "/settings": "Settings",
  "/script-hiding": "Script Payloads",
};

export function Header({ onMobileMenuToggle }: HeaderProps) {
  const pathname = usePathname();
  const title = pageTitles[pathname] ?? "Forensic Workspace";

  return (
    <header className="sticky top-0 z-30 flex min-h-[68px] w-full items-center justify-between border-b border-[#252525] bg-[#0a0a0a]/95 px-4 backdrop-blur-md sm:px-6 lg:px-9">
      <div className="flex min-w-0 items-center gap-3">
        <button
          type="button"
          onClick={onMobileMenuToggle}
          className="rounded p-2 text-[#a1a1aa] hover:bg-[#1a1a1a] hover:text-white md:hidden"
          aria-label="Open navigation"
        >
          <Menu className="h-5 w-5" />
        </button>
        <div className="min-w-0">
          <p className="truncate text-sm font-medium text-[#e4e4e7]">{title}</p>
          <p className="mt-0.5 hidden text-[10px] font-mono uppercase tracking-[0.14em] text-[#69696f] sm:block">
            Secure forensic workspace <span className="px-1.5 text-[#414146]">/</span> Local session
          </p>
        </div>
      </div>
      <BackendStatus />
    </header>
  );
}
