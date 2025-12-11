import { useEffect, useState } from "react";
import { historyApi } from "../api/historyApi";
import type { HistoryEntry } from "@/shared/types/api";

export const useChatHistory = () => {
  const [history, setHistory] = useState<HistoryEntry[]>(historyApi.getMockHistory());
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    let isMounted = true;
    historyApi.fetchHistory().then((entries) => {
      if (isMounted) {
        setHistory(entries);
        setIsLoading(false);
      }
    });

    return () => {
      isMounted = false;
    };
  }, []);

  return { history, isLoading };
};
