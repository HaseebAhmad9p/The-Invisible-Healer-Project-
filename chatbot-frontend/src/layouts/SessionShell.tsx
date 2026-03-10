import { useEffect, useState, type ReactNode } from "react";
import ChatSidebar, { type ChatSidebarContext } from "@/features/chat/components/ChatSidebar";
import type { HistoryEntry } from "@/shared/types/api";
import { cn } from "@/lib/utils";

type SessionShellProps = {
  children: ReactNode;
  title?: ReactNode;
  actions?: ReactNode;
  entries?: HistoryEntry[];
  context?: ChatSidebarContext;
  onNewChat?: () => void;
  onSelectSession?: (sessionId: string) => void;
  onRenameSession?: (sessionId: string, title: string | null) => Promise<void> | void;
  onDeleteSession?: (sessionId: string) => Promise<void> | void;
  onTogglePinSession?: (sessionId: string, isPinned: boolean) => Promise<void> | void;
  activeSessionId?: string;
  historyLoading?: boolean;
  historyError?: string | null;
  onRetryHistory?: () => void;
};

const SIDEBAR_COLLAPSED_STORAGE_KEY = "tih_sidebar_collapsed";

const SessionShell = ({
  children,
  title,
  actions,
  entries = [],
  context,
  onNewChat,
  onSelectSession,
  onRenameSession,
  onDeleteSession,
  onTogglePinSession,
  activeSessionId,
  historyLoading,
  historyError,
  onRetryHistory,
}: SessionShellProps) => {
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState<boolean>(() => {
    if (typeof window === "undefined") return false;
    return window.localStorage.getItem(SIDEBAR_COLLAPSED_STORAGE_KEY) === "1";
  });

  useEffect(() => {
    if (typeof window === "undefined") return;
    window.localStorage.setItem(SIDEBAR_COLLAPSED_STORAGE_KEY, isSidebarCollapsed ? "1" : "0");
  }, [isSidebarCollapsed]);

  return (
    <div className="h-screen w-screen overflow-hidden bg-background">
      <div className="flex h-full flex-col lg:flex-row">
        <div
          className={cn(
            "w-full lg:shrink-0 transition-all duration-200",
            isSidebarCollapsed ? "h-[72px] lg:h-full lg:w-[88px]" : "h-[42vh] max-h-[420px] lg:h-full lg:w-[320px]",
          )}
        >
          <ChatSidebar
            entries={entries}
            context={context}
            onNewChat={onNewChat}
            onSelectSession={onSelectSession}
            onRenameSession={onRenameSession}
            onDeleteSession={onDeleteSession}
            onTogglePinSession={onTogglePinSession}
            activeSessionId={activeSessionId}
            isCollapsed={isSidebarCollapsed}
            onToggleCollapse={() => setIsSidebarCollapsed((prev) => !prev)}
            historyLoading={historyLoading}
            historyError={historyError}
            onRetryHistory={onRetryHistory}
          />
        </div>

        <div className="flex-1 h-full min-h-0 overflow-hidden">
          <div className="flex h-full flex-col">
            {(title || actions) && (
              <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between px-6 py-6">
                {title}
                {actions}
              </div>
            )}
            <div className="flex-1 min-h-0">{children}</div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default SessionShell;
