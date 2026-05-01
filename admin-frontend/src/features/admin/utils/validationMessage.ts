type ValidationErrors = Record<string, string | undefined>;

export const getValidationMessage = (
  errors: ValidationErrors,
  fallback = "Please fix the highlighted fields.",
): string => {
  const messages = Object.values(errors).filter(
    (value): value is string => typeof value === "string" && value.trim().length > 0,
  );

  if (messages.length === 0) {
    return fallback;
  }

  if (messages.length === 1) {
    return messages[0];
  }

  return `${messages[0]} (+${messages.length - 1} more)`;
};
