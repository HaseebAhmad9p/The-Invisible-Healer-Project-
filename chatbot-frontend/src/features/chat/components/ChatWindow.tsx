import { useEffect, useLayoutEffect, useRef, useState, type RefObject } from "react";
import InputBar from "./InputBar";
import MessageBubble from "./MessageBubble";
import type { ChatAction, ChatMessage } from "@/shared/types/api";
import type { QuestionnaireResponse } from "../types";
import QuestionnaireCard from "./QuestionnaireCard";
import type { PrescriptionPreview } from "../api/prescriptionApi";
import PrescriptionLaunchCard from "./prescription/PrescriptionLaunchCard";
import DoctorConsultationCard from "./prescription/DoctorConsultationCard";
import { ArrowDown, Loader2, Sparkles } from "lucide-react";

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
  const lastAssistantMessageId = [...messages].reverse().find((message) => message.role === "assistant")?.id;
  const bottomRef = useRef<HTMLDivElement | null>(null);
  const isNearBottomRef = useRef(true);
  const [showScrollButton, setShowScrollButton] = useState(false);

  const transcriptRef = useRef<HTMLDivElement | null>(null);
  const lastMessage = messages[messageCount - 1];

  const followLatest = () => {
    const container = chatScrollRef.current;
    if (!container) return;
    // Scroll the transcript itself, not the document or composer.
    container.scrollTop = container.scrollHeight;
  };

  useLayoutEffect(() => {
    isNearBottomRef.current = true;
    setShowScrollButton(false);
    const container = chatScrollRef.current;
    if (container) container.scrollTop = container.scrollHeight;
  }, [chatScrollRef, messageCount, lastMessage?.id, lastMessage?.content, started,
    questionnaire?.question.qid, isSending, prescriptionPreview?.ready, isPrescriptionPreparing]);

  useEffect(() => {
    const content = transcriptRef.current;
    const container = chatScrollRef.current;
    if (!content || !container || typeof ResizeObserver === "undefined") return;
    const observer = new ResizeObserver(() => {
      if (isNearBottomRef.current) container.scrollTop = container.scrollHeight;
    });
    observer.observe(content);
    observer.observe(container);
    return () => observer.disconnect();
  }, [chatScrollRef, started]);

  const handleScroll = () => {
    const el = chatScrollRef.current;
    if (!el) return;
    const distanceFromBottom = el.scrollHeight - el.scrollTop - el.clientHeight;
    const nearBottom = distanceFromBottom < 120;
    isNearBottomRef.current = nearBottom;
    setShowScrollButton(!nearBottom);
  };

  const scrollToBottom = () => {
    isNearBottomRef.current = true;
    setShowScrollButton(false);
    followLatest();
  };

  return (
    <div className="qa-chat">
      <header className="qa-chat-header">
        <h1><span className={`qa-status-dot ${isSending ? "qa-status-busy" : ""}`} aria-hidden="true" />Guided health interview</h1>
        <span className="qa-header-caption">YOUR CONVERSATION</span>
      </header>
      <div className="qa-chat-scroll" ref={chatScrollRef} onScroll={handleScroll}>
        {!started && messages.length === 0 ? (
          <div className="qa-welcome">
            <span className="qa-assistant-avatar"><Sparkles aria-hidden="true" /></span>
            <h2>What's on your mind?</h2>
            <p>Share a concern or ask a health question.<br />We'll take it one question at a time.</p>
          </div>
        ) : (
          <div ref={transcriptRef} className="qa-transcript" role="log" aria-label="Conversation" aria-live="polite" aria-relevant="additions text">
            {messages.map(message => (
              <MessageBubble key={message.id} message={message}
                disabled={isSending}
                showFollowupSuggestions={!showQuestionnaire && message.role === "assistant" && message.id === lastAssistantMessageId}
                onSuggestionClick={suggestion => onSend(suggestion)}
                onActionClick={action => onSend(action.message, { action: action.id })} />
            ))}
            {showQuestionnaire && questionnaire && onAnswer && (
              <QuestionnaireCard data={questionnaire} onAnswer={onAnswer} disabled={isSending} />
            )}
            {isSending && <div className="qa-thinking" role="status"><Loader2 size={15} className="animate-spin" aria-hidden="true" /> Preparing your response…</div>}
            {prescriptionPreview?.ready && onOpenPrescription && !isPrescriptionPreparing && (
              <div className="qa-recommendations">
                <PrescriptionLaunchCard onOpen={onOpenPrescription}
                  productCount={prescriptionPreview.products?.length || 0}
                  remedyCount={prescriptionPreview.remedies?.length || 0} />
                {prescriptionPreview.recommended_doctor && <DoctorConsultationCard doctor={prescriptionPreview.recommended_doctor} />}
              </div>
            )}
          </div>
        )}
        <div ref={bottomRef} />
      </div>
      {showScrollButton && <button type="button" onClick={scrollToBottom} className="qa-jump-latest"><ArrowDown size={15} aria-hidden="true" />Jump to latest</button>}
      <div className="qa-composer-dock">
        <InputBar value={input} onChange={onInputChange} onSend={onSend} inputRef={inputRef}
          disabled={isSending} caseType={caseType} onRetry={onRetry} canRetry={canRetry}
          onStop={onStop} onRegenerate={onRegenerate} canRegenerate={canRegenerate}
          onEditLast={onEditLast} canEditLast={canEditLast} isEditingLast={isEditingLast} onCancelEdit={onCancelEdit} />
        <p className="qa-composer-note">Educational guidance only. For medical concerns, consult a healthcare professional.</p>
      </div>
    </div>
  );
};

export default ChatWindow;
