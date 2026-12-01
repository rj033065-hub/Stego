import { ReactNode } from "react";
import Link from "next/link";
import { ChevronRight } from "lucide-react";

interface PageHeaderProps {
  title: string;
  description?: string;
  badge?: string;
  breadcrumbs?: { label: string; href?: string }[];
  action?: ReactNode;
}

export function PageHeader({ title, description, badge, breadcrumbs, action }: PageHeaderProps) {
  return (
    <div className="mb-8 border-b border-[#262626] pb-6">
      {breadcrumbs && breadcrumbs.length > 0 && (
        <nav aria-label="Breadcrumb" className="mb-4 flex flex-wrap items-center gap-1.5 text-[11px] text-[#74747b]">
          {breadcrumbs.map((crumb, index) => (
            <span key={`${crumb.label}-${index}`} className="flex items-center gap-1.5">
              {index > 0 && <ChevronRight className="h-3 w-3 text-[#4c4c51]" />}
              {crumb.href ? (
                <Link href={crumb.href} className="transition-colors hover:text-[#d6a45c]">{crumb.label}</Link>
              ) : (
                <span aria-current="page" className="text-[#bebec3]">{crumb.label}</span>
              )}
            </span>
          ))}
        </nav>
      )}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="text-2xl font-semibold tracking-[-0.035em] text-[#f5f5f5] sm:text-[30px]">{title}</h1>
            {badge && <span className="rounded border border-[#594428] bg-[#1d1811] px-2 py-1 text-[10px] font-mono uppercase tracking-wide text-[#d6a45c]">{badge}</span>}
          </div>
          {description && <p className="mt-2 max-w-3xl text-sm leading-6 text-[#a1a1aa]">{description}</p>}
        </div>
        {action && <div className="shrink-0">{action}</div>}
      </div>
    </div>
  );
}
