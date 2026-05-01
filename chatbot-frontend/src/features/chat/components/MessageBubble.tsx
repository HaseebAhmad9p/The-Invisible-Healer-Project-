import { ArrowRight, BookOpen, Check, Copy, Sparkles, User } from "lucide-react";
import { useState } from "react";
import type { ChatAction, ChatMessage } from "@/shared/types/api";
import { cn } from "@/lib/utils";

type MessageBubbleProps = {
  message: ChatMessage;
  showFollowupSuggestions?: boolean;
  onSuggestionClick?: (suggestion: string) => void;
  onActionClick?: (action: ChatAction) => void;
};

const escapeHtml = (value: string) =>
  value
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");

const isSafeHref = (href: string) => {
  if (href.startsWith("/")) return true;
  if (href.startsWith("http://") || href.startsWith("https://")) return true;
  if (href.startsWith("data:image/")) return true;
  return false;
};

const renderAssistantMessage = (content: string) => {
  const tokenRegex = /!\[([^\]]*)\]\(([^)]+)\)|\[([^\]]+)\]\(([^)]+)\)/g;
  let html = "";
  let lastIndex = 0;
  let match: RegExpExecArray | null = null;

  while ((match = tokenRegex.exec(content)) !== null) {
    const [fullMatch, imageAlt, imageUrl, linkLabel, linkUrl] = match;
    html += escapeHtml(content.slice(lastIndex, match.index));
    if (imageUrl) {
      const safeImageUrl = isSafeHref(imageUrl) ? imageUrl : "";
      if (safeImageUrl) {
        html += `<img src="${escapeHtml(safeImageUrl)}" alt="${escapeHtml(imageAlt || "image")}" class="chat-inline-image" />`;
      } else {
        html += escapeHtml(imageAlt || "image");
      }
    } else {
      const safeUrl = isSafeHref(linkUrl) ? linkUrl : "";
      if (safeUrl) {
        html += `<a href="${escapeHtml(safeUrl)}" class="chat-link">${escapeHtml(linkLabel)}</a>`;
      } else {
        html += escapeHtml(linkLabel);
      }
    }
    lastIndex = match.index + fullMatch.length;
  }

  html += escapeHtml(content.slice(lastIndex));
  html = html.replace(/\n/g, "<br />");
  return html;
};

const MessageBubble = ({ message, showFollowupSuggestions = false, onSuggestionClick, onActionClick }: MessageBubbleProps) => {
  const isUser = message.role === "user";
  const assistantHtml = !isUser ? renderAssistantMessage(message.content) : "";
  const citations = !isUser ? message.citations ?? [] : [];
  const actions = !isUser ? message.actions ?? [] : [];
  const [copied, setCopied] = useState(false);

  const copyMessage = async () => {
    try {
      if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(message.content);
      } else {
        const textarea = document.createElement("textarea");
        textarea.value = message.content;
        textarea.style.position = "fixed";
        textarea.style.opacity = "0";
        document.body.appendChild(textarea);
        textarea.focus();
        textarea.select();
        document.execCommand("copy");
        document.body.removeChild(textarea);
      }
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1200);
    } catch (error) {
      console.error("Failed to copy message:", error);
    }
  };

  return (
    <div className={`w-full flex ${isUser ? "justify-end" : "justify-start"} message-appear`}>
      <div className={cn("flex items-end gap-3 max-w-[min(92%,760px)]", isUser ? "flex-row-reverse" : "")}>
        <div
          className={cn(
            "w-9 h-9 rounded-full flex items-center justify-center border border-[hsl(var(--border-subtle))] flex-shrink-0",
            isUser ? "bg-[hsl(var(--surface-600))]" : "bg-[hsl(var(--surface-700))]",
          )}
        >
          {isUser ? <User className="w-4 h-4 text-[hsl(var(--text-secondary))]" /> : <Sparkles className="w-5 h-5 text-[hsl(var(--accent-200))]" />}
        </div>
        <div
          className={cn(
            "chat-message px-4 py-3 rounded-2xl text-sm leading-relaxed shadow-[var(--shadow-base)] border text-[hsl(var(--text-primary))] relative",
            isUser
              ? "bg-[hsl(var(--surface-600))] border-[hsl(var(--border-default))] rounded-br-md"
              : "bg-[hsl(var(--surface-700))] border-[hsl(var(--border-subtle))] rounded-bl-md assistant-glow",
          )}
        >
          {!isUser && (
            <button
              type="button"
              onClick={copyMessage}
              className="absolute -top-3 -right-3 inline-flex h-7 w-7 items-center justify-center rounded-full border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-800))] text-[hsl(var(--text-secondary))] hover:text-[hsl(var(--text-primary))]"
              aria-label={copied ? "Copied" : "Copy assistant message"}
              title={copied ? "Copied" : "Copy"}
            >
              {copied ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
            </button>
          )}
          {isUser ? message.content : <span dangerouslySetInnerHTML={{ __html: assistantHtml }} />}

          {!isUser && citations.length > 0 && (
            <div className="mt-3 flex flex-wrap gap-2 border-t border-[hsl(var(--border-subtle))] pt-3">
              {citations.map((citation) => (
                <span
                  key={`${citation.source_path}-${citation.chunk_type}`}
                  className="inline-flex max-w-full items-center gap-1.5 rounded-full border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-800))] px-2.5 py-1 text-[11px] text-[hsl(var(--text-secondary))]"
                  title={citation.source_path}
                >
                  <BookOpen className="h-3 w-3 shrink-0" />
                  <span className="truncate">{citation.title}</span>
                </span>
              ))}
            </div>
          )}

          {!isUser && actions.length > 0 && (
            <div className="mt-3 flex flex-wrap gap-2">
              {actions.map((action) => (
                <button
                  key={action.id}
                  type="button"
                  onClick={() => onActionClick?.(action)}
                  className="inline-flex items-center gap-1.5 rounded-full bg-[hsl(var(--accent-200))] px-3 py-1.5 text-xs font-medium text-[hsl(var(--text-inverse))] transition-colors hover:bg-[hsl(var(--accent-100))]"
                >
                  {action.label}
                  <ArrowRight className="h-3.5 w-3.5" />
                </button>
              ))}
            </div>
          )}

          {!isUser && showFollowupSuggestions && (message.followupSuggestions?.length || 0) > 0 && (
            <div className="mt-3 flex flex-wrap gap-2 border-t border-[hsl(var(--border-subtle))] pt-3">
              {message.followupSuggestions?.map((suggestion) => (
                <button
                  key={suggestion}
                  type="button"
                  onClick={() => onSuggestionClick?.(suggestion)}
                  className="inline-flex items-center rounded-full border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-800))] px-3 py-1 text-xs text-[hsl(var(--text-secondary))] transition-colors hover:text-[hsl(var(--text-primary))]"
                >
                  {suggestion}
                </button>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default MessageBubble;
