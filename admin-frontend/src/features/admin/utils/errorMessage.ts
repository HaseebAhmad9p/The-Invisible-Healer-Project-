import type { ApiError } from "@/shared/types/api";

export const getErrorMessage = (error: unknown, fallback: string) => {
  if (error && typeof error === "object" && "message" in error) {
    const message = (error as ApiError).message;
    if (typeof message === "string" && message.trim()) {
      return message;
    }
  }
  return fallback;
};
