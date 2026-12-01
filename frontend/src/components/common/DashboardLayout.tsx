"use client";

import { ReactNode, useState } from "react";
import { usePathname } from "next/navigation";
import { Sidebar } from "./Sidebar";
import { Header } from "./Header";
import { GenerativeTree } from "../ui/generative-tree";

export function DashboardLayout({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);

  /* ── Landing page — no shell, no background tree (page.tsx owns it) ── */
  if (pathname === "/") return <>{children}</>;

  /* ── All inner workspace pages share a scrollable tree background ── */
  return (
    <div className="flex min-h-screen bg-[#0A0A0A] text-[#F5F5F5]">
      <Sidebar
        mobileOpen={mobileOpen}
        collapsed={collapsed}
        onCollapseToggle={() => setCollapsed((v) => !v)}
        onMobileClose={() => setMobileOpen(false)}
      />
      <div className="relative isolate flex min-w-0 flex-1 flex-col">
        <GenerativeTree
          windStrength={0.72}
          windSpeed={0.75}
          particleAmount={38}
          opacity={0.34}
          className="z-0"
        />
        <div className="relative z-10 flex min-h-screen flex-1 flex-col">
          <Header onMobileMenuToggle={() => setMobileOpen((v) => !v)} />
          <main className="mx-auto w-full max-w-[1500px] flex-1 px-4 py-6 sm:px-6 lg:px-9 lg:py-9">
          {children}
          </main>
        </div>
      </div>
    </div>
  );
}
