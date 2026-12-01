import { LucideIcon } from "lucide-react";
import { ReactNode } from "react";

interface EmptyStateProps {
  icon: LucideIcon;
  title: string;
  description: string;
  action?: ReactNode;
}

export function EmptyState({ icon: Icon, title, description, action }: EmptyStateProps) {
  return (
    <div className="flex flex-col items-center justify-center rounded border border-[#292929] bg-[#141414] p-8 text-center">
      <span className="mb-3 flex h-11 w-11 items-center justify-center rounded border border-[#303030] bg-[#191919] text-[#caa05e]">
        <Icon className="h-[18px] w-[18px]" strokeWidth={1.7} />
      </span>
      <h3 className="mb-1 text-sm font-medium text-[#e2e2e4]">{title}</h3>
      <p className="mb-4 max-w-sm text-xs leading-5 text-[#898990]">{description}</p>
      {action && <div>{action}</div>}
    </div>
  );
}
