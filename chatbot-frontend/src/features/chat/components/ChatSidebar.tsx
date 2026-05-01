import { useMemo, useState } from "react";
import { ChevronLeft, ChevronRight, LogOut, PenSquare, Pin, PinOff, Plus, Settings, Sparkles, Trash2, User } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import type { HistoryEntry } from "@/shared/types/api";
import { cn } from "@/lib/utils";
import { NavLink } from "@/shared/components/NavLink";
import type { PrescriptionPreview } from "../api/prescriptionApi";
import { useAuth } from "@/features/auth/context/AuthContext";

export type ChatSidebarContext = {
  isLoading?: boolean;
  prescriptionPreview?: PrescriptionPreview | null;
  onOpenPrescription?: () => void;
};

type ChatSidebarProps = {
  entries: HistoryEntry[];
  context?: ChatSidebarContext;
  onNewChat?: () => void;
  onSelectSession?: (sessionId: string) => void;
  onRenameSession?: (sessionId: string, title: string | null) => Promise<void> | void;
  onDeleteSession?: (sessionId: string) => Promise<void> | void;
  onTogglePinSession?: (sessionId: string, isPinned: boolean) => Promise<void> | void;
  activeSessionId?: string;
  isCollapsed?: boolean;
  onToggleCollapse?: () => void;
  historyLoading?: boolean;
  historyError?: string | null;
  onRetryHistory?: () => void;
};

const NAV_ITEMS = [
  { to: "/health-issues", label: "Health Issues", description: "Browse conditions and diagnoses." },
  { to: "/symptoms", label: "Symptoms", description: "Explore signs and sensations." },
  { to: "/remedies", label: "Remedies", description: "View supportive care options." },
  { to: "/products", label: "Products", description: "Discover recommended products." },
  { to: "/categories", label: "Categories", description: "Review system categories and notes." },
  { to: "/foods", label: "Foods", description: "Explore food profiles and guidance." },
  { to: "/doctors", label: "Doctors", description: "Find doctors by department and issue." },
  { to: "/blogs", label: "Blogs", description: "Read full articles and updates." },
];

const groupEntries = (items: HistoryEntry[]) => {
  const groups: Record<string, HistoryEntry[]> = {};
  items.forEach((entry) => {
    const key = entry.time || "Recent";
    if (!groups[key]) groups[key] = [];
    groups[key].push(entry);
  });
  return groups;
};

const ChatSidebar = ({
  entries,
  context,
  onNewChat,
  onSelectSession,
  onRenameSession,
  onDeleteSession,
  onTogglePinSession,
  activeSessionId,
  isCollapsed,
  onToggleCollapse,
  historyLoading,
  historyError,
  onRetryHistory,
}: ChatSidebarProps) => {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();
  const [search, setSearch] = useState("");
  const [actionSessionId, setActionSessionId] = useState<string | null>(null);

  const prescription = context?.prescriptionPreview;
  const hasPrescription = Boolean(
    prescription?.ready && ((prescription?.products?.length || 0) > 0 || (prescription?.remedies?.length || 0) > 0),
  );
  const onOpenPrescription = context?.onOpenPrescription;
  const userLabel = user?.name || user?.email?.split("@")[0] || "You";

  const filteredEntries = useMemo(() => {
    const query = search.trim().toLowerCase();
    if (!query) return entries;
    return entries.filter((entry) => {
      const title = (entry.title || "").toLowerCase();
      const preview = (entry.preview || "").toLowerCase();
      return title.includes(query) || preview.includes(query);
    });
  }, [entries, search]);

  const pinnedEntries = useMemo(
    () => filteredEntries.filter((entry) => Boolean(entry.is_pinned)),
    [filteredEntries],
  );
  const groupedRegularEntries = useMemo(
    () => groupEntries(filteredEntries.filter((entry) => !entry.is_pinned)),
    [filteredEntries],
  );

  const handleSignOut = async () => {
    await signOut();
    navigate("/login", { replace: true });
  };

  const handleRename = async (entry: HistoryEntry) => {
    if (!onRenameSession) return;
    const nextTitle = window.prompt("Rename chat", entry.title || "");
    if (nextTitle === null) return;
    setActionSessionId(entry.id);
    try {
      await onRenameSession(entry.id, nextTitle.trim() || null);
    } finally {
      setActionSessionId(null);
    }
  };

  const handleDelete = async (entry: HistoryEntry) => {
    if (!onDeleteSession) return;
    const confirmed = window.confirm(`Delete this chat?\n\n${entry.title}`);
    if (!confirmed) return;
    setActionSessionId(entry.id);
    try {
      await onDeleteSession(entry.id);
    } finally {
      setActionSessionId(null);
    }
  };

  const handleTogglePin = async (entry: HistoryEntry) => {
    if (!onTogglePinSession) return;
    setActionSessionId(entry.id);
    try {
      await onTogglePinSession(entry.id, !entry.is_pinned);
    } finally {
      setActionSessionId(null);
    }
  };

  if (isCollapsed) {
    return (
      <aside className="h-full lg:h-screen bg-[hsl(var(--surface-800))] border-b lg:border-b-0 lg:border-r border-[hsl(var(--border-subtle))] flex lg:flex-col items-center justify-between lg:justify-start px-3 py-3 gap-3">
        <button
          type="button"
          onClick={onToggleCollapse}
          className="inline-flex items-center justify-center w-9 h-9 rounded-full border border-[hsl(var(--border-subtle))] text-[hsl(var(--text-secondary))] hover:text-[hsl(var(--text-primary))]"
          aria-label="Expand sidebar"
        >
          <ChevronRight className="w-4 h-4" />
        </button>
        <button
          type="button"
          onClick={onNewChat}
          className="inline-flex items-center justify-center w-9 h-9 rounded-full bg-[hsl(var(--accent-200))] text-[hsl(var(--text-inverse))]"
          aria-label="New chat"
        >
          <Plus className="w-4 h-4" />
        </button>
        <Link
          to="/settings"
          className="inline-flex items-center justify-center w-9 h-9 rounded-full border border-[hsl(var(--border-subtle))] text-[hsl(var(--text-secondary))] hover:text-[hsl(var(--text-primary))]"
          aria-label="Settings"
        >
          <Settings className="w-4 h-4" />
        </Link>
      </aside>
    );
  }

  return (
    <aside className="h-full lg:h-screen bg-[hsl(var(--surface-800))] border-b lg:border-b-0 lg:border-r border-[hsl(var(--border-subtle))] flex flex-col min-h-0">
      <div className="flex-1 min-h-0 overflow-y-auto hide-scrollbar">
        <div className="flex items-center justify-between px-4 pt-5 pb-4">
          <div className="flex items-center gap-2 text-sm font-semibold text-[hsl(var(--text-primary))]">
            <Sparkles className="w-5 h-5 text-[hsl(var(--accent-200))]" />
            <span>Invisible Healer</span>
          </div>
          <button
            type="button"
            onClick={onToggleCollapse}
            className="inline-flex items-center justify-center w-9 h-9 rounded-full border border-[hsl(var(--border-subtle))] text-[hsl(var(--text-secondary))] hover:text-[hsl(var(--text-primary))]"
            aria-label="Collapse sidebar"
          >
            <ChevronLeft className="w-4 h-4" />
          </button>
        </div>

        <div className="px-4 pb-4">
          <button
            type="button"
            onClick={onNewChat}
            className="w-full inline-flex items-center justify-center gap-2 rounded-full bg-[hsl(var(--accent-200))] text-[hsl(var(--text-inverse))] h-11 text-sm font-medium shadow-[var(--shadow-brand)] hover:bg-[hsl(var(--accent-100))] transition-colors"
          >
            <Plus className="w-4 h-4" />
            New chat
          </button>
        </div>

        <div className="px-4 pb-4">
          <input
            type="search"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search chats..."
            className="w-full h-10 rounded-xl border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-700))] px-3 text-sm text-[hsl(var(--text-primary))] placeholder:text-[hsl(var(--text-tertiary))] outline-none focus:ring-2 focus:ring-[hsl(var(--brand-focus))]"
          />
        </div>

        <div className="px-4 pb-4 space-y-4">
          <button
            type="button"
            onClick={hasPrescription ? onOpenPrescription : undefined}
            disabled={!hasPrescription}
            className={cn(
              "w-full rounded-2xl border p-4 shadow-[var(--shadow-base)] text-left transition-colors",
              hasPrescription
                ? "border-[hsl(var(--accent-200)/0.4)] bg-[hsl(var(--surface-700))] hover:border-[hsl(var(--accent-200))] cursor-pointer"
                : "border-[hsl(var(--border-default))] bg-[hsl(var(--surface-700))] cursor-default",
            )}
          >
            <p className="text-xs font-semibold uppercase tracking-wide text-[hsl(var(--text-secondary))] mb-2">Prescription</p>
            {hasPrescription ? (
              <p className="text-xs text-[hsl(var(--text-secondary))]">
                {prescription!.condition_name || "Your prescription"} ready. Tap to view.
              </p>
            ) : (
              <p className="text-xs text-[hsl(var(--text-tertiary))]">No prescription yet</p>
            )}
          </button>

          <div className="rounded-2xl border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-700))] p-4 shadow-[var(--shadow-base)]">
            <p className="text-xs font-semibold uppercase tracking-wide text-[hsl(var(--text-secondary))]">Library</p>
            <div className="mt-4 space-y-2">
              {NAV_ITEMS.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  className="group flex flex-col gap-1 rounded-xl border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))] px-3 py-3 text-left transition-colors"
                  activeClassName="border-[hsl(var(--accent-200))] bg-[hsl(var(--surface-600))]"
                >
                  <span className="text-sm font-medium text-[hsl(var(--text-primary))]">{item.label}</span>
                  <span className="text-xs text-[hsl(var(--text-tertiary))]">{item.description}</span>
                </NavLink>
              ))}
            </div>
          </div>

          {historyLoading && (
            <div className="rounded-2xl border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-700))] p-3 text-xs text-[hsl(var(--text-tertiary))]">
              Loading sessions...
            </div>
          )}

          {historyError && (
            <div className="rounded-2xl border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-700))] p-3 text-xs text-[hsl(var(--text-tertiary))] space-y-2">
              <p>{historyError}</p>
              {onRetryHistory && (
                <button
                  type="button"
                  onClick={onRetryHistory}
                  className="rounded-full border border-[hsl(var(--border-default))] px-3 py-1 text-xs text-[hsl(var(--text-secondary))] hover:text-[hsl(var(--text-primary))]"
                >
                  Retry
                </button>
              )}
            </div>
          )}

          {pinnedEntries.length > 0 && (
            <div className="space-y-2">
              <p className="text-xs uppercase tracking-wide text-[hsl(var(--text-tertiary))] px-2">Pinned</p>
              <div className="space-y-2">
                {pinnedEntries.map((item) => (
                  <div key={item.id} className="relative">
                    <button
                      type="button"
                      onClick={() => onSelectSession?.(item.id)}
                      className={cn(
                        "w-full text-left rounded-xl px-3 py-3 pr-24 border border-[hsl(var(--border-subtle))]",
                        activeSessionId === item.id
                          ? "bg-[hsl(var(--surface-600))] border-[hsl(var(--accent-200)/0.7)]"
                          : "bg-[hsl(var(--surface-900))] hover:border-[hsl(var(--border-default))]",
                        "transition-colors text-[hsl(var(--text-primary))] text-sm",
                      )}
                    >
                      <div className="text-sm font-medium overflow-hidden text-ellipsis whitespace-nowrap">{item.title}</div>
                      <div className="text-xs text-[hsl(var(--text-tertiary))] overflow-hidden text-ellipsis whitespace-nowrap">{item.preview}</div>
                    </button>
                    <div className="absolute right-2 top-2 flex items-center gap-1">
                      <button
                        type="button"
                        onClick={(event) => {
                          event.stopPropagation();
                          void handleTogglePin(item);
                        }}
                        className="p-1 rounded-md hover:bg-[hsl(var(--surface-700))]"
                      >
                        <PinOff className="w-3.5 h-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={(event) => {
                          event.stopPropagation();
                          void handleRename(item);
                        }}
                        className="p-1 rounded-md hover:bg-[hsl(var(--surface-700))]"
                      >
                        <PenSquare className="w-3.5 h-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={(event) => {
                          event.stopPropagation();
                          void handleDelete(item);
                        }}
                        className="p-1 rounded-md hover:bg-[hsl(var(--surface-700))]"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {Object.entries(groupedRegularEntries).map(([label, items]) => (
            <div key={label} className="space-y-2">
              <p className="text-xs uppercase tracking-wide text-[hsl(var(--text-tertiary))] px-2">{label}</p>
              <div className="space-y-2">
                {items.map((item) => (
                  <div key={item.id} className="relative">
                    <button
                      type="button"
                      onClick={() => onSelectSession?.(item.id)}
                      className={cn(
                        "w-full text-left rounded-xl px-3 py-3 pr-24 border border-[hsl(var(--border-subtle))]",
                        activeSessionId === item.id
                          ? "bg-[hsl(var(--surface-600))] border-[hsl(var(--accent-200)/0.7)]"
                          : "bg-[hsl(var(--surface-900))] hover:border-[hsl(var(--border-default))]",
                        "transition-colors text-[hsl(var(--text-primary))] text-sm",
                      )}
                    >
                      <div className="text-sm font-medium overflow-hidden text-ellipsis whitespace-nowrap">{item.title}</div>
                      <div className="text-xs text-[hsl(var(--text-tertiary))] overflow-hidden text-ellipsis whitespace-nowrap">{item.preview}</div>
                    </button>
                    <div className="absolute right-2 top-2 flex items-center gap-1">
                      <button
                        type="button"
                        onClick={(event) => {
                          event.stopPropagation();
                          void handleTogglePin(item);
                        }}
                        className="p-1 rounded-md hover:bg-[hsl(var(--surface-700))]"
                      >
                        <Pin className="w-3.5 h-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={(event) => {
                          event.stopPropagation();
                          void handleRename(item);
                        }}
                        className="p-1 rounded-md hover:bg-[hsl(var(--surface-700))]"
                      >
                        <PenSquare className="w-3.5 h-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={(event) => {
                          event.stopPropagation();
                          void handleDelete(item);
                        }}
                        className="p-1 rounded-md hover:bg-[hsl(var(--surface-700))]"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                    {actionSessionId === item.id && <p className="absolute bottom-1 right-3 text-[10px] text-[hsl(var(--text-tertiary))]">Saving...</p>}
                  </div>
                ))}
              </div>
            </div>
          ))}

          {!historyLoading && filteredEntries.length === 0 && (
            <div className="rounded-2xl border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-700))] p-4 text-xs text-[hsl(var(--text-tertiary))]">
              {search.trim() ? "No chats matched your search." : "No sessions yet. Start chatting to see your history."}
            </div>
          )}
        </div>
      </div>

      <div className="mt-auto px-4 py-4 border-t border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))] flex items-center justify-between shrink-0">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-full bg-[hsl(var(--surface-700))] border border-[hsl(var(--border-subtle))] flex items-center justify-center">
            <User className="w-4 h-4 text-[hsl(var(--text-secondary))]" />
          </div>
          <div>
            <p className="text-sm text-[hsl(var(--text-primary))] truncate max-w-[140px]">{userLabel}</p>
            <p className="text-xs text-[hsl(var(--text-tertiary))] truncate max-w-[140px]">{user?.email || "Online"}</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Link
            to="/settings"
            className="w-8 h-8 rounded-full border border-[hsl(var(--border-subtle))] flex items-center justify-center text-[hsl(var(--text-tertiary))] hover:text-[hsl(var(--text-primary))]"
            aria-label="Settings"
          >
            <Settings className="w-4 h-4" />
          </Link>
          <button
            type="button"
            onClick={() => void handleSignOut()}
            className="w-8 h-8 rounded-full border border-[hsl(var(--border-subtle))] flex items-center justify-center text-[hsl(var(--text-tertiary))] hover:text-[hsl(var(--text-primary))]"
            aria-label="Sign out"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </div>
    </aside>
  );
};

export default ChatSidebar;
