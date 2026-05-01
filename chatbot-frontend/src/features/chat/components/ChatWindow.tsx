import { useEffect, useRef, useState, type RefObject } from "react";
import InputBar from "./InputBar";
import MessageBubble from "./MessageBubble";
import type { ChatAction, ChatMessage } from "@/shared/types/api";
import type { QuestionnaireResponse } from "../types";
import QuestionnaireCard from "./QuestionnaireCard";
import type { PrescriptionPreview } from "../api/prescriptionApi";
import PrescriptionLaunchCard from "./prescription/PrescriptionLaunchCard";
import DoctorConsultationCard from "./prescription/DoctorConsultationCard";
import { ArrowDown, Sparkles } from "lucide-react";

type ChatWindowProps = {
  messages: ChatMessage[];
  input: string;
  onInputChange: (value: string) => void;
  onSend: (message?: string, options?: { action?: ChatAction["id"] }) => void;
  started: boolean;
  showTitle: boolean;
  heroVisible: boolean;
  chatScrollRef: RefObject<HTMLDivElement>;
  inputRef?: RefObject<HTMLTextAreaElement>;
  isSending?: boolean;
  caseType?: 1 | 2 | null;
  questionnaire?: QuestionnaireResponse | null;
  onAnswer?: (answer: string) => void;
  prescriptionPreview?: PrescriptionPreview | null;
  onOpenPrescription?: () => void;
  isPrescriptionPreparing?: boolean;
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
  caseType,
  questionnaire,
  onAnswer,
  prescriptionPreview,
  onOpenPrescription,
  isPrescriptionPreparing,
  onRetry,
  canRetry,
  onStop,
  onRegenerate,
  canRegenerate,
  onEditLast,
  canEditLast,
  isEditingLast,
  onCancelEdit,
}: ChatWindowProps) => {
  const showQuestionnaire = Boolean(questionnaire);
  const messageCount = messages.length;
  const hasMessages = messageCount > 0;
  const lastAssistantMessageId = [...messages].reverse().find((message) => message.role === "assistant")?.id;
  const bottomRef = useRef<HTMLDivElement | null>(null);
  const isNearBottomRef = useRef(true);
  const [showScrollButton, setShowScrollButton] = useState(false);

  useEffect(() => {
    if (messageCount === 0 && !showQuestionnaire) return;
    if (isNearBottomRef.current) {
      bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
    }
  }, [messageCount, showQuestionnaire, questionnaire?.question.qid]);

  const handleScroll = () => {
    const el = chatScrollRef.current;
    if (!el) return;
    const distanceFromBottom = el.scrollHeight - el.scrollTop - el.clientHeight;
    const nearBottom = distanceFromBottom < 120;
    isNearBottomRef.current = nearBottom;
    setShowScrollButton(!nearBottom);
  };

  const scrollToBottom = () => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  };

  // Hero / landing state — logo centered with input below
  if (!started) {
    return (
      <div className="relative flex flex-col items-center justify-center h-full min-h-0 session-chat-surface">
        <div className="flex flex-col items-center gap-6 w-full max-w-[680px] px-4">
          <div className="flex flex-col items-center gap-3">
            <div className="w-14 h-14 rounded-2xl bg-[hsl(var(--surface-700))] border border-[hsl(var(--border-subtle))] shadow-[var(--shadow-base)] flex items-center justify-center">
              <Sparkles className="w-7 h-7 text-[hsl(var(--accent-200))]" />
            </div>
            <p className="text-xl text-[hsl(var(--text-primary))] font-medium">
              How can I help you today?
            </p>
          </div>
          <div className="w-full">
            <InputBar
              value={input}
              onChange={onInputChange}
              onSend={onSend}
              inputRef={inputRef}
              disabled={isSending}
              caseType={caseType}
              onRetry={onRetry}
              canRetry={canRetry}
              onStop={onStop}
              onRegenerate={onRegenerate}
              canRegenerate={canRegenerate}
              onEditLast={onEditLast}
              canEditLast={canEditLast}
              isEditingLast={isEditingLast}
              onCancelEdit={onCancelEdit}
            />
          </div>
        </div>
      </div>
    );
  }

  // Active chat state — messages with input pinned to bottom
  return (
    <div className="relative flex flex-col h-full min-h-0 session-chat-surface">
      <div className="flex flex-col flex-1 min-h-0">
        <div
          className="relative flex-1 min-h-0 overflow-y-auto hide-scrollbar"
          ref={chatScrollRef}
          onScroll={handleScroll}
        >
          <div className="max-w-[920px] w-full mx-auto px-5 sm:px-6 lg:px-8 py-8 space-y-6 pb-44">
            {showQuestionnaire && questionnaire && onAnswer && (
              <div className="card-premium p-4 w-full">
                <QuestionnaireCard data={questionnaire} onAnswer={onAnswer} disabled={isSending} />
              </div>
            )}

            {messages.map((message) => (
              <MessageBubble
                key={message.id}
                message={message}
                showFollowupSuggestions={message.role === "assistant" && message.id === lastAssistantMessageId}
                onSuggestionClick={(suggestion) => onSend(suggestion)}
                onActionClick={(action) => onSend(action.message, { action: action.id })}
              />
            ))}

            {prescriptionPreview?.ready && onOpenPrescription && !isPrescriptionPreparing && (
              <div className="pt-1 space-y-3">
                <PrescriptionLaunchCard
                  onOpen={onOpenPrescription}
                  productCount={prescriptionPreview.products?.length || 0}
                  remedyCount={prescriptionPreview.remedies?.length || 0}
                />
                {prescriptionPreview.recommended_doctor && (
                  <DoctorConsultationCard doctor={prescriptionPreview.recommended_doctor} />
                )}
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          {showScrollButton && (
            <button
              type="button"
              onClick={scrollToBottom}
              className="fixed right-6 bottom-28 z-20 inline-flex items-center gap-2 rounded-full border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-700))] px-3 py-2 text-xs text-[hsl(var(--text-secondary))] shadow-[var(--shadow-base)] backdrop-blur hover:text-[hsl(var(--text-primary))] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[hsl(var(--brand-focus))]"
            >
              <ArrowDown className="w-4 h-4" />
              Jump to latest
            </button>
          )}
        </div>
      </div>

      <div className="w-full max-w-[920px] mx-auto px-4 pb-4 pt-3 sticky bottom-0 z-10 bg-gradient-to-t from-[hsl(var(--background))] via-[hsl(var(--background))]/95 to-transparent backdrop-blur">
        <InputBar
          value={input}
          onChange={onInputChange}
          onSend={onSend}
          inputRef={inputRef}
          disabled={isSending}
          caseType={caseType}
          onRetry={onRetry}
          canRetry={canRetry}
          onStop={onStop}
          onRegenerate={onRegenerate}
          canRegenerate={canRegenerate}
          onEditLast={onEditLast}
          canEditLast={canEditLast}
          isEditingLast={isEditingLast}
          onCancelEdit={onCancelEdit}
        />
      </div>

    </div>
  );
};

export default ChatWindow;
