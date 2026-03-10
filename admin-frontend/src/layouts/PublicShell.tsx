import type { ReactNode } from "react";

type PublicShellProps = {
  children: ReactNode;
  title?: ReactNode;
  actions?: ReactNode;
  nav?: ReactNode;
  footer?: ReactNode;
};

const PublicShell = ({ children, title, actions, nav, footer }: PublicShellProps) => {
  return (
    <div className="public-shell min-h-screen bg-background text-foreground flex flex-col">
      {nav}
      {(title || actions) && (
        <div className="w-full">
          <div className="max-w-6xl mx-auto px-6 py-6 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            {title}
            {actions}
          </div>
        </div>
      )}
      <div className="flex-1 min-h-0">{children}</div>
      {footer && (
        <footer className="border-t border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))]">
          <div className="max-w-6xl mx-auto px-6 py-10">{footer}</div>
        </footer>
      )}
    </div>
  );
};

export default PublicShell;
