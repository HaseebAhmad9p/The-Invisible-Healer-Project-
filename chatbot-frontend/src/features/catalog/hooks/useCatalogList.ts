import { useCallback, useEffect, useRef, useState } from "react";
import { useDebounce } from "@/shared/hooks/useDebounce";

type LoadStatus = "idle" | "loading" | "loaded" | "error";

type CatalogListState<T> = {
  items: T[];
  status: LoadStatus;
  error?: string;
};

type UseCatalogListOptions = {
  debounceMs?: number;
  initialQuery?: string;
};

const getErrorMessage = (error: unknown, fallback: string) => {
  if (error && typeof error === "object" && "message" in error) {
    return String((error as { message?: unknown }).message || fallback);
  }
  return fallback;
};

export const useCatalogList = <T,>(
  fetcher: (query?: string) => Promise<T[]>,
  options: UseCatalogListOptions = {},
) => {
  const { debounceMs = 300, initialQuery = "" } = options;
  const [query, setQuery] = useState(initialQuery);
  const debouncedQuery = useDebounce(query, debounceMs);
  const [state, setState] = useState<CatalogListState<T>>({ items: [], status: "idle" });
  const requestRef = useRef(0);

  const load = useCallback(
    async (search?: string) => {
      const requestId = requestRef.current + 1;
      requestRef.current = requestId;
      setState((prev) => ({ ...prev, status: "loading", error: undefined }));

      try {
        const trimmed = search?.trim();
        const items = await fetcher(trimmed ? trimmed : undefined);
        if (requestRef.current !== requestId) return;
        setState({ items, status: "loaded" });
      } catch (error) {
        if (requestRef.current !== requestId) return;
        setState((prev) => ({
          ...prev,
          status: "error",
          error: getErrorMessage(error, "Unable to load list."),
        }));
      }
    },
    [fetcher],
  );

  useEffect(() => {
    void load(debouncedQuery);
  }, [debouncedQuery, load]);

  return {
    ...state,
    query,
    setQuery,
    reload: () => load(debouncedQuery),
  };
};
