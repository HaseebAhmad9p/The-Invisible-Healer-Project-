import { Sparkles, User } from "lucide-react";
import type { ChatMessage } from "@/shared/types/api";

type MessageBubbleProps = {
  message: ChatMessage;
};

const MessageBubble = ({ message }: MessageBubbleProps) => {
  const isUser = message.role === "user";

  return (
    <div className={`flex items-start gap-3 message-animate ${isUser ? "flex-row-reverse" : ""}`}>
      <div
        className={`w-10 h-10 rounded-full flex items-center justify-center flex-shrink-0 ${
          isUser ? "bg-[hsl(var(--surface-600))]" : "bg-accent/10"
        }`}
      >
        {isUser ? <User className="w-5 h-5 text-primary" /> : <Sparkles className="w-5 h-5 text-accent" />}
      </div>
      <div
        className={`max-w-[720px] ${
          isUser
            ? "bg-[hsl(var(--surface-600))] text-foreground rounded-[12px] px-4 py-3 shadow-[var(--shadow-medium)]"
            : "text-foreground assistant-glow"
        }`}
      >
        <p className="text-sm leading-relaxed">{message.content}</p>
      </div>
    </div>
  );
};

export default MessageBubble;
