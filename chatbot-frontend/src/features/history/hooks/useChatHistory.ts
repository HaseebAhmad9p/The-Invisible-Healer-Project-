import { useCallback, useEffect, useState } from "react";
import { historyApi } from "../api/historyApi";
import type { HistoryEntry } from "@/shared/types/api";

export const useChatHistory = (refreshKey = 0) => {
  const [history, setHistory] = useState<HistoryEntry[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadTick, setReloadTick] = useState(0);

  const reload = useCallback(() => {
    setReloadTick((prev) => prev + 1);
  }, []);

  const renameSession = useCallback(async (sessionId: string, title: string | null) => {
    await historyApi.updateSession(sessionId, { title });
    reload();
  }, [reload]);

  const setSessionPinned = useCallback(async (sessionId: string, isPinned: boolean) => {
    await historyApi.updateSession(sessionId, { is_pinned: isPinned });
    reload();
  }, [reload]);

  const deleteSession = useCallback(async (sessionId: string) => {
    await historyApi.deleteSession(sessionId);
    setHistory((prev) => prev.filter((item) => item.id !== sessionId));
    reload();
  }, [reload]);

  useEffect(() => {
    let isMounted = true;
    setIsLoading(true);
    setError(null);
    historyApi
      .fetchHistory()
      .then((entries) => {
        if (!isMounted) return;
        setHistory(entries);
      })
      .catch((err) => {
        if (!isMounted) return;
        const message = err instanceof Error ? err.message : "Unable to load chat history.";
        setError(message);
        setHistory([]);
      })
      .finally(() => {
        if (!isMounted) return;
        setIsLoading(false);
      });

    return () => {
      isMounted = false;
    };
  }, [refreshKey, reloadTick]);

  return {
    history,
    isLoading,
    error,
    reload,
    renameSession,
    setSessionPinned,
    deleteSession,
  };
};
