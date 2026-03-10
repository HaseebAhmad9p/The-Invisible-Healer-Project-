import { useCallback, useEffect, useRef, useState } from "react";

type LoadStatus = "idle" | "loading" | "loaded" | "error";

type CatalogDetailState<T> = {
  data?: T;
  status: LoadStatus;
  error?: string;
};

const getErrorMessage = (error: unknown, fallback: string) => {
  if (error && typeof error === "object" && "message" in error) {
    return String((error as { message?: unknown }).message || fallback);
  }
  return fallback;
};

export const useCatalogDetail = <T,>(id: string | undefined, fetcher: (id: string) => Promise<T>) => {
  const [state, setState] = useState<CatalogDetailState<T>>({ status: "idle" });
  const requestRef = useRef(0);

  const load = useCallback(async () => {
    if (!id) {
      setState({ status: "error", error: "Missing identifier." });
      return;
    }

    const requestId = requestRef.current + 1;
    requestRef.current = requestId;
    setState((prev) => ({ ...prev, status: "loading", error: undefined }));

    try {
      const data = await fetcher(id);
      if (requestRef.current !== requestId) return;
      setState({ data, status: "loaded" });
    } catch (error) {
      if (requestRef.current !== requestId) return;
      setState((prev) => ({
        ...prev,
        status: "error",
        error: getErrorMessage(error, "Unable to load details."),
      }));
    }
  }, [id, fetcher]);

  useEffect(() => {
    void load();
  }, [load]);

  return {
    ...state,
    reload: load,
  };
};
