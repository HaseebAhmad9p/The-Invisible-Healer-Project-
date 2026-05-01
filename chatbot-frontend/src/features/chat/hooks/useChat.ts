import { useCallback, useEffect, useRef, useState } from "react";
import { chatApi } from "../api/chatApi";
import { prescriptionApi, type PrescriptionPreview } from "../api/prescriptionApi";
import { historyApi } from "@/features/history/api/historyApi";
import type { ChatMessage } from "@/shared/types/api";
import type { ChatActionId, ChatApiResponse, QuestionnaireResponse } from "../types";

export type CaseType = 1 | 2 | null;

/**
 * Generate a unique session ID.
 * Uses crypto.randomUUID() if available, falls back to timestamp + random.
 */
function generateSessionId(): string {
  if (typeof crypto !== "undefined" && crypto.randomUUID) {
    return `session_${crypto.randomUUID()}`;
  }
  // Fallback for older browsers
  const timestamp = Date.now().toString(36);
  const randomPart = Math.random().toString(36).substring(2, 15);
  return `session_${timestamp}_${randomPart}`;
}

/**
 * Get or create a session ID from sessionStorage.
 * This persists across page refreshes but creates new session for new tabs.
 */
function getOrCreateSessionId(): string {
  const STORAGE_KEY = "tih_session_id";

  // Guard for SSR or non-browser environments
  if (typeof window === "undefined" || typeof sessionStorage === "undefined") {
    return generateSessionId();
  }

  // Try to get existing session from sessionStorage
  try {
    const existing = sessionStorage.getItem(STORAGE_KEY);
    if (existing) {
      return existing;
    }

    // Create new session ID and store it
    const newSessionId = generateSessionId();
    sessionStorage.setItem(STORAGE_KEY, newSessionId);
    return newSessionId;
  } catch {
    // sessionStorage might be blocked (private browsing, etc.)
    return generateSessionId();
  }
}

const STORAGE_KEY = "tih_session_id";
const PRESCRIPTION_HANDOFF_PREFIX = "Please wait while I am going to suggest your prescription.";
const MAX_CHAT_MESSAGE_LENGTH = 4000;

function isPrescriptionHandoffMessage(message: string): boolean {
  const normalized = message.trim();
  return normalized.startsWith(PRESCRIPTION_HANDOFF_PREFIX) && normalized.includes("Preparing recommendations");
}

function toBriefOverview(text: string): string {
  const normalized = text.replace(/\s+/g, " ").trim();
  if (!normalized) {
    return "";
  }
  const sentences = normalized.split(/(?<=[.!?])\s+/).filter(Boolean);
  if (sentences.length >= 2) {
    return `${sentences[0]} ${sentences[1]}`.trim();
  }
  if (sentences.length === 1) {
    return sentences[0].trim();
  }
  const maxChars = 420;
  if (normalized.length <= maxChars) {
    return normalized;
  }
  const clipped = normalized.slice(0, maxChars);
  const lastSpace = clipped.lastIndexOf(" ");
  return (lastSpace > 200 ? clipped.slice(0, lastSpace) : clipped).trim();
}

function buildFollowupOverviewMessage(preview: PrescriptionPreview): string | null {
  const condition = (preview.condition_name || "your condition").trim();
  const overview = toBriefOverview(preview.condition_overview || "");
  const imageUrl = (preview.condition_image_url || "").trim();
  const videoUrl = (preview.condition_video_url || "").trim();
  const videoTitle = (preview.condition_video_title || "Condition overview video").trim();

  if (!overview && !imageUrl && !videoUrl) {
    return null;
  }

  const lines: string[] = [`Before follow-up questions, here is a brief overview of ${condition}:`];
  if (overview) {
    lines.push("", overview);
  }
  if (imageUrl) {
    lines.push("", `![${condition}](${imageUrl})`);
  }
  if (videoUrl) {
    lines.push("", `If you want more detail, watch: [${videoTitle}](${videoUrl})`);
  }
  lines.push("", "You can now continue with follow-up questions.");
  return lines.join("\n");
}

function looksLikeEncodedPayload(text: string): boolean {
  const candidate = text.trim();
  if (!candidate) return false;

  const lowered = candidate.toLowerCase();
  if (
    lowered.startsWith("data:image/") ||
    lowered.startsWith("data:application/") ||
    lowered.startsWith("data:audio/") ||
    lowered.startsWith("data:video/")
  ) {
    return true;
  }

  const compact = candidate.replace(/\s+/g, "");
  if (compact.length < 1200) return false;

  const sample = compact.slice(0, 5000);
  const allowedChars = sample.match(/[A-Za-z0-9+/=_-]/g)?.length ?? 0;
  const allowedRatio = allowedChars / Math.max(sample.length, 1);
  const whitespaceRatio = (candidate.length - compact.length) / Math.max(candidate.length, 1);
  return allowedRatio > 0.97 && whitespaceRatio < 0.02;
}

const useChat = () => {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [started, setStarted] = useState(false);
  const [showTitle, setShowTitle] = useState(false);
  const [heroVisible, setHeroVisible] = useState(true);
  const [isSending, setIsSending] = useState(false);
  const [questionnaire, setQuestionnaire] = useState<QuestionnaireResponse | null>(null);
  const [prescriptionPreview, setPrescriptionPreview] = useState<PrescriptionPreview | null>(null);
  const [isPrescriptionOpen, setIsPrescriptionOpen] = useState(false);
  const [isPrescriptionPreparing, setIsPrescriptionPreparing] = useState(false);
  const [hasPresentedPrescription, setHasPresentedPrescription] = useState(false);
  const [hasShownFollowupOverview, setHasShownFollowupOverview] = useState(false);
  const [selectedCase, setSelectedCase] = useState<CaseType>(1);
  const [sessionId, setSessionId] = useState(() => getOrCreateSessionId());
  const [historyVersion, setHistoryVersion] = useState(0);
  const [lastFailedMessage, setLastFailedMessage] = useState<string | null>(null);
  const [editingMessageId, setEditingMessageId] = useState<number | null>(null);
  const [lastFailedSessionId, setLastFailedSessionId] = useState<string | null>(null);
  const chatScrollRef = useRef<HTMLDivElement | null>(null);
  const inputRef = useRef<HTMLTextAreaElement | null>(null);
  const prescriptionTimerRef = useRef<number | null>(null);
  const abortControllerRef = useRef<AbortController | null>(null);

  const activateExperience = useCallback(() => {
    setStarted((prev) => {
      if (!prev) {
        window.setTimeout(() => setShowTitle(true), 320);
        window.setTimeout(() => setHeroVisible(false), 480);
      }
      return true;
    });
  }, []);

  const handleResponse = useCallback((response: ChatApiResponse) => {
    if (response.mode === "questionnaire") {
      setQuestionnaire(response);
      return;
    }

    setQuestionnaire(null);
    const content = response.message.trim();
    if (!content || isPrescriptionHandoffMessage(content)) {
      return;
    }
    const assistantMessage: ChatMessage = {
      id: Date.now(),
      role: "assistant",
      content,
      followupSuggestions:
        response.mode === "normal" && Array.isArray(response.followup_suggestions)
          ? response.followup_suggestions.filter((item) => typeof item === "string" && item.trim().length > 0).slice(0, 4)
          : undefined,
      citations:
        response.mode === "normal" && Array.isArray(response.citations)
          ? response.citations.filter((item) => item && typeof item.title === "string" && item.title.trim().length > 0).slice(0, 5)
          : undefined,
      actions:
        response.mode === "normal" && Array.isArray(response.actions)
          ? response.actions
              .filter(
                (item) =>
                  item &&
                  item.id === "start_guided_care" &&
                  typeof item.label === "string" &&
                  item.label.trim().length > 0 &&
                  typeof item.message === "string" &&
                  item.message.trim().length > 0,
              )
              .slice(0, 2)
          : undefined,
    };
    setMessages((prev) => [...prev, assistantMessage]);
  }, []);

  useEffect(() => {
    return () => {
      if (prescriptionTimerRef.current) {
        window.clearTimeout(prescriptionTimerRef.current);
      }
      if (abortControllerRef.current) {
        abortControllerRef.current.abort();
      }
    };
  }, []);

  const refreshPrescriptionPreview = useCallback(async (targetSessionId: string): Promise<PrescriptionPreview | null> => {
    try {
      const preview = await prescriptionApi.getPreview(targetSessionId);
      if (preview.ready && ((preview.products?.length || 0) > 0 || (preview.remedies?.length || 0) > 0)) {
        setPrescriptionPreview(preview);
        return preview;
      } else {
        setPrescriptionPreview(null);
        setIsPrescriptionOpen(false);
        setIsPrescriptionPreparing(false);
        setHasPresentedPrescription(false);
        setHasShownFollowupOverview(false);
        return null;
      }
    } catch {
      setPrescriptionPreview(null);
      setIsPrescriptionOpen(false);
      setIsPrescriptionPreparing(false);
      setHasShownFollowupOverview(false);
      return null;
    }
  }, []);

  const selectCase = useCallback((caseNumber: 1 | 2) => {
    setSelectedCase(caseNumber);
    activateExperience();

    // Add initial greeting based on case
    if (caseNumber === 1) {
      if (prescriptionTimerRef.current) {
        window.clearTimeout(prescriptionTimerRef.current);
        prescriptionTimerRef.current = null;
      }
      setPrescriptionPreview(null);
      setIsPrescriptionOpen(false);
      setIsPrescriptionPreparing(false);
      setHasPresentedPrescription(false);
      setHasShownFollowupOverview(false);
      const welcomeMessage: ChatMessage = {
        id: Date.now(),
        role: "assistant",
        content: "I understand you know your health issue. Please tell me what condition you're dealing with (e.g., \"I have a cold\" or \"headache\"), and I'll help you with remedies and recommendations.",
      };
      setMessages([welcomeMessage]);
    }
  }, [activateExperience]);

  const sendMessage = useCallback(async (overrideMessage?: string, options?: { appendUser?: boolean; action?: ChatActionId }) => {
    const appendUser = options?.appendUser ?? true;
    const draft = overrideMessage ?? input;
    const trimmed = draft.trim();
    if (!trimmed || isSending) return;

    if (trimmed.length > MAX_CHAT_MESSAGE_LENGTH) {
      const tooLongMessage: ChatMessage = {
        id: Date.now(),
        role: "assistant",
        content: `Your message is too long (${trimmed.length} chars). Please keep it under ${MAX_CHAT_MESSAGE_LENGTH} characters.`,
      };
      setMessages((prev) => [...prev, tooLongMessage]);
      return;
    }

    if (looksLikeEncodedPayload(trimmed)) {
      const encodedWarning: ChatMessage = {
        id: Date.now(),
        role: "assistant",
        content: "That looks like encoded/binary content (for example image/base64 text). Please send a normal text question.",
      };
      setMessages((prev) => [...prev, encodedWarning]);
      return;
    }

    activateExperience();
    setIsSending(true);
    setLastFailedMessage(null);

    const editingTargetId = editingMessageId;
    setMessages((prev) => {
      let next = prev;
      if (editingTargetId !== null) {
        const editIndex = next.findIndex((message) => message.id === editingTargetId);
        if (editIndex >= 0) {
          next = next.slice(0, editIndex);
        }
      }
      if (!appendUser) {
        const lastUserIndex = next.map((message) => message.role).lastIndexOf("user");
        if (lastUserIndex >= 0) {
          next = next.slice(0, lastUserIndex + 1);
        }
      } else {
        const userMessage: ChatMessage = { id: Date.now(), role: "user", content: trimmed };
        next = [...next, userMessage];
      }
      return next;
    });
    setEditingMessageId(null);
    if (overrideMessage === undefined) {
      setInput("");
    }

    try {
      const controller = new AbortController();
      abortControllerRef.current = controller;

      const response = await chatApi.sendMessage(sessionId, trimmed, {
        signal: controller.signal,
        action: options?.action,
      });
      handleResponse(response);
      if (response.mode !== "questionnaire") {
        const preview = await refreshPrescriptionPreview(sessionId);
        if (preview && !hasPresentedPrescription) {
          setHasPresentedPrescription(true);
          setIsPrescriptionPreparing(true);
          if (prescriptionTimerRef.current) {
            window.clearTimeout(prescriptionTimerRef.current);
          }
          prescriptionTimerRef.current = window.setTimeout(() => {
            setIsPrescriptionPreparing(false);
            setIsPrescriptionOpen(true);
          }, 3000);
        }
      }
      setHistoryVersion((prev) => prev + 1);
    } catch (error) {
      if (error instanceof DOMException && error.name === "AbortError") {
        return;
      }
      console.error("Failed to send message:", error);
      setQuestionnaire(null);
      setLastFailedMessage(trimmed);
      const errorMessage: ChatMessage = {
        id: Date.now(),
        role: "assistant",
        content: "Sorry, I couldn't process that. Please try again.",
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      abortControllerRef.current = null;
      setIsSending(false);
    }
  }, [
    activateExperience,
    editingMessageId,
    handleResponse,
    hasPresentedPrescription,
    input,
    isSending,
    refreshPrescriptionPreview,
    sessionId,
  ]);

  const stopGenerating = useCallback(() => {
    if (!isSending || !abortControllerRef.current) {
      return;
    }
    abortControllerRef.current.abort();
    abortControllerRef.current = null;
    setIsSending(false);
  }, [isSending]);

  const retryLastFailedMessage = useCallback(() => {
    if (!lastFailedMessage || isSending) {
      return;
    }
    void sendMessage(lastFailedMessage);
  }, [isSending, lastFailedMessage, sendMessage]);

  const regenerateLastResponse = useCallback(() => {
    if (isSending) return;
    const lastUser = [...messages].reverse().find((message) => message.role === "user");
    if (!lastUser) return;
    void sendMessage(lastUser.content, { appendUser: false });
  }, [isSending, messages, sendMessage]);

  const editLastUserMessage = useCallback(() => {
    if (isSending) return;
    const lastUser = [...messages].reverse().find((message) => message.role === "user");
    if (!lastUser) return;
    setInput(lastUser.content);
    setEditingMessageId(lastUser.id);
    inputRef.current?.focus();
  }, [isSending, messages]);

  const cancelEditLastUserMessage = useCallback(() => {
    setEditingMessageId(null);
  }, []);

  const sendAnswer = useCallback(
    (answer: string) => {
      if (!answer) return;
      void sendMessage(answer);
    },
    [sendMessage],
  );

  const handlePrescriptionOpenChange = useCallback((open: boolean) => {
    if (!open && isPrescriptionOpen && prescriptionPreview?.ready && !hasShownFollowupOverview) {
      const intro = buildFollowupOverviewMessage(prescriptionPreview);
      if (intro) {
        setMessages((prev) => [
          ...prev,
          {
            id: Date.now(),
            role: "assistant",
            content: intro,
          },
        ]);
      }
      setHasShownFollowupOverview(true);
    }
    setIsPrescriptionOpen(open);
  }, [hasShownFollowupOverview, isPrescriptionOpen, prescriptionPreview]);

  const startNewSession = useCallback(() => {
    // Generate new session ID
    const newSessionId = generateSessionId();

    // Update sessionStorage
    try {
      sessionStorage.setItem(STORAGE_KEY, newSessionId);
    } catch {
      // Ignore if sessionStorage is blocked
    }

    if (prescriptionTimerRef.current) {
      window.clearTimeout(prescriptionTimerRef.current);
      prescriptionTimerRef.current = null;
    }

    // Reset all state back to hero screen
    setSessionId(newSessionId);
    setMessages([]);
    setInput("");
    setStarted(false);
    setShowTitle(false);
    setHeroVisible(true);
    setQuestionnaire(null);
    setPrescriptionPreview(null);
    setIsPrescriptionOpen(false);
    setIsPrescriptionPreparing(false);
    setHasPresentedPrescription(false);
    setHasShownFollowupOverview(false);
    setSelectedCase(1);
    setLastFailedMessage(null);
    setEditingMessageId(null);
    setLastFailedSessionId(null);
    setHistoryVersion((prev) => prev + 1);
  }, []);

  const loadSession = useCallback(
    async (targetSessionId: string) => {
      const nextSessionId = targetSessionId.trim();
      if (!nextSessionId || nextSessionId === sessionId) {
        return;
      }

      setIsSending(true);
      setSessionId(nextSessionId);
      setInput("");
      setStarted(true);
      setShowTitle(true);
      setHeroVisible(false);
      setQuestionnaire(null);
      setPrescriptionPreview(null);
      setIsPrescriptionOpen(false);
      setIsPrescriptionPreparing(false);
      setHasPresentedPrescription(false);
      setHasShownFollowupOverview(false);
      setLastFailedSessionId(null);
      setLastFailedMessage(null);
      setEditingMessageId(null);

      try {
        sessionStorage.setItem(STORAGE_KEY, nextSessionId);
      } catch {
        // Ignore if sessionStorage is blocked.
      }

      try {
        const sessionHistory = await historyApi.fetchSession(nextSessionId);
        const restoredMessages: ChatMessage[] = (sessionHistory.turns || [])
          .filter((turn) => turn.role === "user" || turn.role === "assistant")
          .map((turn, index) => {
            const parsedTimestamp = Date.parse(turn.timestamp);
            const fallbackId = Date.now() + index;
            return {
              id: Number.isFinite(parsedTimestamp) ? parsedTimestamp + index : fallbackId,
              role: turn.role,
              content: turn.content,
            };
          });
        setMessages(restoredMessages);
        const preview = await refreshPrescriptionPreview(nextSessionId);
        setHasPresentedPrescription(Boolean(preview?.ready));
      } catch (error) {
        console.error("Failed to load chat session:", error);
        setLastFailedSessionId(nextSessionId);
        setMessages([
          {
            id: Date.now(),
            role: "assistant",
            content: "I could not load that chat session right now. Please try again.",
          },
        ]);
      } finally {
        setHistoryVersion((prev) => prev + 1);
        setIsSending(false);
      }
    },
    [refreshPrescriptionPreview, sessionId],
  );

  const retryLoadSession = useCallback(() => {
    if (!lastFailedSessionId || isSending) return;
    void loadSession(lastFailedSessionId);
  }, [isSending, lastFailedSessionId, loadSession]);

  const canRegenerate = messages.some((message) => message.role === "user") && !isSending;
  const canEditLastUserMessage = canRegenerate;

  return {
    messages,
    input,
    setInput,
    sendMessage,
    sendAnswer,
    started,
    showTitle,
    heroVisible,
    questionnaire,
    prescriptionPreview,
    isPrescriptionOpen,
    isPrescriptionPreparing,
    handlePrescriptionOpenChange,
    chatScrollRef,
    inputRef,
    isSending,
    stopGenerating,
    retryLastFailedMessage,
    hasFailedMessageToRetry: Boolean(lastFailedMessage),
    regenerateLastResponse,
    canRegenerate,
    editLastUserMessage,
    canEditLastUserMessage,
    isEditingLastUserMessage: editingMessageId !== null,
    cancelEditLastUserMessage,
    sessionId,
    historyVersion,
    selectedCase,
    selectCase,
    startNewSession,
    loadSession,
    retryLoadSession,
    hasFailedSessionLoad: Boolean(lastFailedSessionId),
  };
};

export default useChat;
