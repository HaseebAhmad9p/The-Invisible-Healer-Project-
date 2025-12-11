import type { RefObject } from "react";
import { Sparkles } from "lucide-react";
import InputBar from "./InputBar";
import MessageBubble from "./MessageBubble";
import type { ChatMessage } from "@/shared/types/api";

type ChatWindowProps = {
  messages: ChatMessage[];
  input: string;
  onInputChange: (value: string) => void;
  onSend: () => void;
  started: boolean;
  showTitle: boolean;
  heroVisible: boolean;
  chatScrollRef: RefObject<HTMLDivElement>;
  inputRef?: RefObject<HTMLInputElement>;
  isSending?: boolean;
};

const ChatWindow = ({
  messages,
  input,
  onInputChange,
  onSend,
  started,
  showTitle,
  heroVisible,
  chatScrollRef,
  inputRef,
  isSending,
}: ChatWindowProps) => {
  return (
    <div className="relative min-h-[620px] pb-28 overflow-hidden">
      {(!started || heroVisible) && (
        <div
          className={`absolute inset-0 flex flex-col items-center justify-center gap-4 pointer-events-none ${
            started ? "hero-brand-exit" : "hero-brand-enter"
          }`}
        >
          <div className="flex items-center gap-2 text-[hsl(var(--text-primary))] drop-shadow-[0_0_18px_rgba(0,0,0,0.25)]">
            <Sparkles className="w-8 h-8 text-[hsl(var(--accent-100))]" />
            <p className="text-[20px] font-semibold">The Invisible Healer</p>
          </div>
        </div>
      )}

      <div className={`hero-input-wrapper ${started ? "hero-input-bottom" : "hero-input-centered"}`}>
        <InputBar value={input} onChange={onInputChange} onSend={onSend} inputRef={inputRef} disabled={isSending} />
      </div>

      {started && (
        <div className="flex flex-col gap-4 min-h-[620px] chat-container-appear">
          {showTitle && (
            <div className="text-[26px] font-medium text-[#e1e8f0] drop-shadow-[0_0_18px_rgba(255,255,255,0.08)] chat-title-appear">
              Discussion on topic
            </div>
          )}
          <div className="card-premium p-4 space-y-4 flex-1">
            <div className="min-h-[420px] max-h-[520px] overflow-y-auto space-y-4" ref={chatScrollRef}>
              {messages.map((message) => (
                <MessageBubble key={message.id} message={message} />
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default ChatWindow;
