import type { ReactNode } from "react";
import { useChatHistory } from "@/features/history/hooks/useChatHistory";
import SessionShell from "@/layouts/SessionShell";

type CatalogShellProps = {
  title: string;
  subtitle?: string;
  actions?: ReactNode;
  children: ReactNode;
};

const CatalogShell = ({ title, subtitle, actions, children }: CatalogShellProps) => {
  const { history } = useChatHistory();

  return (
    <SessionShell entries={history}>
      <div className="h-full min-h-0 overflow-y-auto">
        <div className="max-w-6xl mx-auto px-6 py-8 space-y-6">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="space-y-1">
              <h1 className="text-2xl font-semibold text-[hsl(var(--text-primary))]">{title}</h1>
              {subtitle && <p className="text-sm text-[hsl(var(--text-secondary))]">{subtitle}</p>}
            </div>
            {actions}
          </div>
          {children}
        </div>
      </div>
    </SessionShell>
  );
};

export default CatalogShell;
