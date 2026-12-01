"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  ChevronLeft,
  ChevronRight,
  FileSearch,
  FileUp,
  LayoutDashboard,
  ScanEye,
  Settings,
  Shield,
  Sparkles,
  X,
} from "lucide-react";

interface SidebarProps {
  mobileOpen?: boolean;
  collapsed?: boolean;
  onMobileClose?: () => void;
  onCollapseToggle?: () => void;
}

const navItems = [
  { name: "Overview", href: "/dashboard", icon: LayoutDashboard },
  { name: "Embed Data", href: "/hide-data", icon: FileUp },
  { name: "Extract Data", href: "/extract", icon: FileSearch },
  { name: "Steganalysis", href: "/analyze", icon: ScanEye },
  { name: "AI Analysis", href: "/ai-analysis", icon: Sparkles, unavailable: true },
  { name: "Settings", href: "/settings", icon: Settings },
];

export function Sidebar({
  mobileOpen = false,
  collapsed = false,
  onMobileClose,
  onCollapseToggle,
}: SidebarProps) {
  const pathname = usePathname();

  const content = (
    <div className="flex h-full flex-col border-r border-[#262626] bg-[#0e0e0e]">
      <div className={`flex h-[72px] items-center border-b border-[#262626] ${collapsed ? "justify-between px-5 md:justify-center md:px-2" : "justify-between px-5"}`}>
        <Link href="/dashboard" onClick={onMobileClose} className="flex min-w-0 items-center gap-3">
          <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded border border-[#5c4528] bg-[#1d1811] text-[#d6a45c]">
            <Shield className="h-[18px] w-[18px]" strokeWidth={1.7} />
          </span>
          <span className={`min-w-0 ${collapsed ? "hidden" : ""}`}>
            <span className="block truncate text-[13px] font-semibold tracking-wide text-[#f5f5f5]">StegoForensics</span>
            <span className="mt-1 block text-[9px] font-medium tracking-[0.18em] text-[#77736c]">SECURE WORKSPACE</span>
          </span>
          {collapsed && (
            <span className="min-w-0 md:hidden">
              <span className="block truncate text-[13px] font-semibold tracking-wide text-[#f5f5f5]">StegoForensics</span>
              <span className="mt-1 block text-[9px] font-medium tracking-[0.18em] text-[#77736c]">SECURE WORKSPACE</span>
            </span>
          )}
        </Link>
        {onMobileClose && (
          <button type="button" onClick={onMobileClose} className="p-2 text-[#a1a1aa] hover:text-white md:hidden" aria-label="Close navigation">
            <X className="h-5 w-5" />
          </button>
        )}
      </div>

      <nav aria-label="Main navigation" className="app-scrollbar flex-1 space-y-1 overflow-y-auto px-3 py-6">
        <p className={`px-3 pb-3 text-[10px] font-medium uppercase tracking-[0.16em] text-[#65656b] ${collapsed ? "hidden md:block" : ""}`}>Workspace</p>
        {navItems.map(({ name, href, icon: Icon, unavailable }) => {
          const active = pathname === href || (href !== "/dashboard" && pathname.startsWith(`${href}/`));
          return (
            <Link
              key={href}
              href={href}
              onClick={onMobileClose}
              title={collapsed ? name : undefined}
              aria-current={active ? "page" : undefined}
              className={`group relative flex min-h-11 items-center gap-3 rounded px-3 text-[13px] transition-colors ${
                active
                  ? "bg-[#211b12] text-[#e2b66f]"
                  : "text-[#a1a1aa] hover:bg-[#181818] hover:text-[#f5f5f5]"
              } ${collapsed ? "md:justify-center" : ""}`}
            >
              {active && <span className="absolute inset-y-2 left-0 w-[2px] bg-[#c58b3a]" />}
              <Icon className={`h-[17px] w-[17px] shrink-0 ${active ? "text-[#d6a45c]" : "text-[#77777d] group-hover:text-[#c7a46d]"}`} strokeWidth={1.7} />
              <span className={`flex-1 ${collapsed ? "md:hidden" : ""}`}>{name}</span>
              {!collapsed && unavailable && <span className="rounded border border-[#38312a] px-1.5 py-0.5 text-[9px] uppercase tracking-wide text-[#858078]">Off</span>}
            </Link>
          );
        })}
      </nav>

      {!collapsed && (
        <div className="border-t border-[#262626] p-4">
          <div className="flex items-center gap-2.5 rounded border border-[#292929] bg-[#141414] px-3 py-3">
            <span className="h-1.5 w-1.5 rounded-full bg-[#a1a1aa]" />
            <div className="min-w-0">
              <p className="text-[11px] text-[#d4d4d8]">Local processing</p>
              <p className="mt-0.5 truncate text-[10px] text-[#6f6f76]">No account connected</p>
            </div>
          </div>
        </div>
      )}
    </div>
  );

  return (
    <>
      <aside className={`sticky top-0 hidden h-screen shrink-0 transition-[width] duration-200 md:block ${collapsed ? "w-[76px]" : "w-[248px]"}`}>
        {content}
        <button
          type="button"
          onClick={onCollapseToggle}
          className="absolute -right-3 top-[83px] z-20 hidden h-6 w-6 items-center justify-center rounded-full border border-[#343434] bg-[#151515] text-[#a1a1aa] hover:text-[#d6a45c] md:flex"
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {collapsed ? <ChevronRight className="h-3.5 w-3.5" /> : <ChevronLeft className="h-3.5 w-3.5" />}
        </button>
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex md:hidden">
          <button type="button" aria-label="Close navigation" onClick={onMobileClose} className="absolute inset-0 bg-black/70" />
          <div className="relative z-10 h-full w-[min(84vw,280px)] shadow-2xl">{content}</div>
        </div>
      )}
    </>
  );
}
