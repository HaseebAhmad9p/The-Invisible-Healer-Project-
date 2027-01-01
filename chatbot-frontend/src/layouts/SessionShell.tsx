import { useEffect, useRef, useState, type ReactNode } from "react";
import ChatSidebar, { type ChatSidebarContext } from "@/features/chat/components/ChatSidebar";
import type { HistoryEntry } from "@/shared/types/api";
import { cn } from "@/lib/utils";
import { BookOpen, HeartPulse, History, MessageSquare, Settings, Sparkles } from "lucide-react";
import { Link } from "react-router-dom";
import "@/features/chat/components/InterviewWorkspace.css";

type SessionShellProps = {
  children: ReactNode;
  variant?: "default" | "interview";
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
  variant = "default",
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
  const [drawerOpen, setDrawerOpen] = useState(false);
  const drawerRef = useRef<HTMLDivElement>(null);
  const drawerToggleRef = useRef<HTMLButtonElement>(null);
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState<boolean>(() => {
    if (typeof window === "undefined") return false;
    return window.localStorage.getItem(SIDEBAR_COLLAPSED_STORAGE_KEY) === "1";
  });

  useEffect(() => {
    if (typeof window === "undefined") return;
    window.localStorage.setItem(SIDEBAR_COLLAPSED_STORAGE_KEY, isSidebarCollapsed ? "1" : "0");
  }, [isSidebarCollapsed]);

  useEffect(() => {
    if (!drawerOpen) return;
    const drawerToggle = drawerToggleRef.current;
    drawerRef.current?.querySelector<HTMLButtonElement>('button[aria-label="Collapse sidebar"]')?.focus();
    const dismiss = (event: KeyboardEvent) => {
      if (event.key === "Escape") setDrawerOpen(false);
    };
    document.addEventListener("keydown", dismiss);
    return () => {
      document.removeEventListener("keydown", dismiss);
      if (drawerToggle?.isConnected) drawerToggle.focus();
    };
  }, [drawerOpen]);

  if (variant === "interview") {
    return <div className="qa-workspace">
      <div className="qa-frame">
        <nav className="qa-rail" aria-label="Chat navigation">
          <Link to="/" className="qa-rail-brand" aria-label="The Invisible Healer home" title="Home"><Sparkles aria-hidden="true" /></Link>
          <div className="qa-rail-links">
            <button type="button" onClick={() => { onNewChat?.(); setDrawerOpen(false); }} aria-label="New chat" title="New chat"><MessageSquare aria-hidden="true" /></button>
            <button ref={drawerToggleRef} type="button" onClick={() => setDrawerOpen(value => !value)} aria-label="Chat history and library" aria-expanded={drawerOpen} aria-controls="qa-history-drawer" title="Chat history"><History aria-hidden="true" /></button>
            <Link to="/health-issues" aria-label="Health library" title="Health library"><BookOpen aria-hidden="true" /></Link>
            <Link to="/symptoms" aria-label="Explore symptoms" title="Explore symptoms"><HeartPulse aria-hidden="true" /></Link>
          </div>
          <Link to="/settings" className="qa-rail-settings" aria-label="Settings" title="Settings"><Settings aria-hidden="true" /></Link>
        </nav>
        {drawerOpen && <>
          <button type="button" className="qa-drawer-backdrop" aria-label="Close chat history" onClick={() => setDrawerOpen(false)} />
          <div ref={drawerRef} id="qa-history-drawer" className="qa-drawer" role="region" aria-label="Chat history and library">
            <ChatSidebar entries={entries} context={context}
              onNewChat={() => { onNewChat?.(); setDrawerOpen(false); }}
              onSelectSession={id => { onSelectSession?.(id); setDrawerOpen(false); }}
              onRenameSession={onRenameSession} onDeleteSession={onDeleteSession}
              onTogglePinSession={onTogglePinSession} activeSessionId={activeSessionId}
              isCollapsed={false} onToggleCollapse={() => setDrawerOpen(false)}
              historyLoading={historyLoading} historyError={historyError} onRetryHistory={onRetryHistory} />
          </div>
        </>}
        <div className="qa-main">{children}</div>
      </div>
    </div>;
  }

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
