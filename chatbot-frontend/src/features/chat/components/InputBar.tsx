import { useEffect, useMemo, useRef, useState, type ChangeEvent, type KeyboardEvent, type RefObject } from "react";
import { Paperclip, Send, Volume2 } from "lucide-react";
import { cn } from "@/lib/utils";
import { healthIssueApi, type HealthIssueSuggestion } from "@/features/chat/api/healthIssueApi";

type InputBarProps = {
  value: string;
  onChange: (value: string) => void;
  onSend: (message?: string) => void;
  inputRef?: RefObject<HTMLTextAreaElement>;
  disabled?: boolean;
  caseType?: 1 | 2 | null;
  onRetry?: () => void;
  canRetry?: boolean;
  onStop?: () => void;
  onRegenerate?: () => void;
  canRegenerate?: boolean;
  onEditLast?: () => void;
  canEditLast?: boolean;
  isEditingLast?: boolean;
  onCancelEdit?: () => void;
};

const SUGGESTION_LIMIT = 24;

const InputBar = ({
  value,
  onChange,
  onSend,
  inputRef,
  disabled,
  caseType,
  onRetry,
  canRetry,
  onStop,
  onRegenerate,
  canRegenerate,
  onEditLast,
  canEditLast,
  isEditingLast,
  onCancelEdit,
}: InputBarProps) => {
  const [suggestions, setSuggestions] = useState<HealthIssueSuggestion[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [activeIndex, setActiveIndex] = useState(0);
  const cacheRef = useRef<Map<string, HealthIssueSuggestion[]>>(new Map());

  const slashState = useMemo(() => {
    if (caseType !== 1) return null;
    const slashIndex = value.lastIndexOf("/");
    if (slashIndex < 0) return null;
    const query = value.slice(slashIndex + 1);
    if (/\s/.test(query)) return null;
    return { index: slashIndex, query };
  }, [caseType, value]);

  useEffect(() => {
    if (!slashState) {
      setSuggestions([]);
      setIsLoading(false);
      setLoadError(null);
      setActiveIndex(0);
      return;
    }

    const normalized = slashState.query.trim();
    const cacheKey = normalized.toLowerCase();

    if (cacheRef.current.has(cacheKey)) {
      setSuggestions(cacheRef.current.get(cacheKey) ?? []);
      setIsLoading(false);
      setLoadError(null);
      setActiveIndex(0);
      return;
    }

    let cancelled = false;
    const timeoutId = window.setTimeout(async () => {
      setIsLoading(true);
      setLoadError(null);
      try {
        const results = await healthIssueApi.list(normalized || undefined, SUGGESTION_LIMIT);
        if (cancelled) return;
        cacheRef.current.set(cacheKey, results);
        setSuggestions(results);
        setActiveIndex(0);
      } catch (error) {
        if (cancelled) return;
        console.error("Failed to load health issues:", error);
        setSuggestions([]);
        setLoadError("Unable to load health issues.");
      } finally {
        if (!cancelled) {
          setIsLoading(false);
        }
      }
    }, 150);

    return () => {
      cancelled = true;
      window.clearTimeout(timeoutId);
    };
  }, [slashState]);

  const applySelection = (issue: HealthIssueSuggestion) => {
    if (disabled) return;
    let replacement = issue.name;
    if (slashState) {
      const prefix = value.slice(0, slashState.index);
      const needsSpace = Boolean(prefix) && !/\s$/.test(prefix);
      replacement = `${prefix}${needsSpace ? " " : ""}${issue.name}`;
    }
    onSend(replacement);
    onChange("");
    requestAnimationFrame(() => inputRef?.current?.focus());
  };

  const handleKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (slashState && suggestions.length > 0) {
      if (event.key === "ArrowDown") {
        event.preventDefault();
        setActiveIndex((prev) => Math.min(prev + 1, suggestions.length - 1));
        return;
      }
      if (event.key === "ArrowUp") {
        event.preventDefault();
        setActiveIndex((prev) => Math.max(prev - 1, 0));
        return;
      }
      if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        applySelection(suggestions[activeIndex] ?? suggestions[0]);
        return;
      }
    }

    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      onSend();
    }
  };

  const handleChange = (event: ChangeEvent<HTMLTextAreaElement>) => onChange(event.target.value);

  const showSuggestions = Boolean(slashState);

  return (
    <div className="relative w-full">
      <div className="mb-2 flex flex-wrap gap-2">
        {canRetry && onRetry && (
          <button
            type="button"
            onClick={onRetry}
            className="rounded-full border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-800))] px-3 py-1 text-xs text-[hsl(var(--text-secondary))] hover:text-[hsl(var(--text-primary))]"
          >
            Retry
          </button>
        )}
        {disabled && onStop && (
          <button
            type="button"
            onClick={onStop}
            className="rounded-full border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-800))] px-3 py-1 text-xs text-[hsl(var(--text-secondary))] hover:text-[hsl(var(--text-primary))]"
          >
            Stop
          </button>
        )}
        {canRegenerate && onRegenerate && (
          <button
            type="button"
            onClick={onRegenerate}
            className="rounded-full border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-800))] px-3 py-1 text-xs text-[hsl(var(--text-secondary))] hover:text-[hsl(var(--text-primary))]"
          >
            Regenerate
          </button>
        )}
        {onEditLast && canEditLast && (
          <button
            type="button"
            onClick={onEditLast}
            className="rounded-full border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-800))] px-3 py-1 text-xs text-[hsl(var(--text-secondary))] hover:text-[hsl(var(--text-primary))]"
          >
            Edit last
          </button>
        )}
        {isEditingLast && onCancelEdit && (
          <button
            type="button"
            onClick={onCancelEdit}
            className="rounded-full border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-800))] px-3 py-1 text-xs text-[hsl(var(--text-secondary))] hover:text-[hsl(var(--text-primary))]"
          >
            Cancel edit
          </button>
        )}
      </div>

      {showSuggestions && (
        <div className="absolute bottom-full left-0 right-0 mb-2 rounded-2xl border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-800))] shadow-[var(--shadow-base)] backdrop-blur-md overflow-hidden">
          <div className="flex items-center justify-between px-3 py-2 text-[11px] uppercase tracking-wide text-[hsl(var(--text-tertiary))] border-b border-[hsl(var(--border-subtle))]">
            <span>Health issues</span>
            <span>Enter to select</span>
          </div>
          <div className="max-h-56 overflow-y-auto">
            {isLoading ? (
              <div className="px-3 py-3 text-xs text-[hsl(var(--text-tertiary))]">Loading...</div>
            ) : loadError ? (
              <div className="px-3 py-3 text-xs text-[hsl(var(--text-tertiary))]">{loadError}</div>
            ) : suggestions.length === 0 ? (
              <div className="px-3 py-3 text-xs text-[hsl(var(--text-tertiary))]">No matches found.</div>
            ) : (
              <div role="listbox" aria-label="Health issues">
                {suggestions.map((issue, index) => (
                  <button
                    key={issue.id}
                    type="button"
                    role="option"
                    aria-selected={index === activeIndex}
                    onMouseDown={(event) => event.preventDefault()}
                    onClick={() => applySelection(issue)}
                    className={cn(
                      "w-full text-left px-3 py-2 text-sm transition-colors",
                      index === activeIndex
                        ? "bg-[hsl(var(--surface-700))] text-[hsl(var(--text-primary))]"
                        : "text-[hsl(var(--text-secondary))] hover:bg-[hsl(var(--surface-700))]",
                    )}
                  >
                    {issue.name}
                  </button>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      <div className="w-full h-14 rounded-[var(--radius-pill)] border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-800))] shadow-[var(--shadow-base)] backdrop-blur-md px-3 flex items-center gap-2 transition focus-within:ring-2 focus-within:ring-[hsl(var(--brand-focus))] focus-within:ring-offset-2 focus-within:ring-offset-[hsl(var(--bg-app))]">
        <button
          type="button"
          aria-label="Attach"
          className="inline-flex h-10 w-10 items-center justify-center rounded-full text-[hsl(var(--text-tertiary))] hover:bg-[hsl(var(--surface-700))] hover:text-[hsl(var(--text-primary))] transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[hsl(var(--brand-focus))] disabled:opacity-60 disabled:cursor-not-allowed shrink-0"
          disabled={disabled}
        >
          <Paperclip className="w-5 h-5" />
        </button>

        <textarea
          ref={inputRef}
          value={value}
          onChange={handleChange}
          onKeyDown={handleKeyDown}
          placeholder="What do you want to know?"
          rows={1}
          className="flex-1 h-10 bg-transparent resize-none border-0 text-[15px] leading-relaxed text-[hsl(var(--text-primary))] placeholder:text-[hsl(var(--text-tertiary))] focus-visible:outline-none overflow-y-auto px-2 py-2"
          disabled={disabled}
        />

        <div className="flex items-center gap-2 shrink-0">
          <button
            type="button"
            aria-label="Text to speech"
            onClick={() => {}}
            disabled={disabled}
            className="inline-flex h-10 w-10 items-center justify-center rounded-full border border-[hsl(var(--border-subtle))] text-[hsl(var(--text-secondary))] hover:bg-[hsl(var(--surface-700))] hover:text-[hsl(var(--text-primary))] transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[hsl(var(--brand-focus))] disabled:opacity-60 disabled:cursor-not-allowed"
          >
            <Volume2 className="w-5 h-5" />
          </button>
          <button
            type="button"
            aria-label="Send"
            onClick={() => onSend()}
            disabled={disabled}
            className={cn(
              "inline-flex h-10 w-10 items-center justify-center rounded-full bg-[hsl(var(--accent-200))] text-[hsl(var(--text-inverse))]",
              "hover:bg-[hsl(var(--accent-100))] transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[hsl(var(--brand-focus))] disabled:opacity-60 disabled:cursor-not-allowed",
            )}
          >
            <Send className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );
};

export default InputBar;
