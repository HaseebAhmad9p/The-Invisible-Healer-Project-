import { useCallback, useEffect, useRef, useState } from "react";
import { chatApi } from "../api/chatApi";
import type { ChatMessage } from "@/shared/types/api";

const useChat = () => {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [started, setStarted] = useState(false);
  const [showTitle, setShowTitle] = useState(false);
  const [heroVisible, setHeroVisible] = useState(true);
  const [isSending, setIsSending] = useState(false);
  const chatScrollRef = useRef<HTMLDivElement | null>(null);

  const activateExperience = useCallback(() => {
    setStarted((prev) => {
      if (!prev) {
        window.setTimeout(() => setShowTitle(true), 320);
        window.setTimeout(() => setHeroVisible(false), 480);
      }
      return true;
    });
  }, []);

  const sendMessage = useCallback(async () => {
    const trimmed = input.trim();
    if (!trimmed || isSending) {
      return;
    }

    activateExperience();
    setIsSending(true);
    const userMessage: ChatMessage = { id: Date.now(), role: "user", content: trimmed };
    setMessages((prev) => [...prev, userMessage]);
    setInput("");

    try {
      const assistantMessage = await chatApi.sendMessage(trimmed);
      setMessages((prev) => [...prev, assistantMessage]);
    } finally {
      setIsSending(false);
    }
  }, [activateExperience, input, isSending]);

  useEffect(() => {
    if (chatScrollRef.current) {
      chatScrollRef.current.scrollTo({ top: chatScrollRef.current.scrollHeight, behavior: "smooth" });
    }
  }, [messages]);

  return {
    messages,
    input,
    setInput,
    sendMessage,
    started,
    showTitle,
    heroVisible,
    chatScrollRef,
    isSending,
  };
};

export default useChat;
