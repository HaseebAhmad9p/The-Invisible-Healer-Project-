export const isAdminEnabled = () => {
  const flag = import.meta.env.VITE_ADMIN_ENABLED;
  if (import.meta.env.PROD) {
    return flag === "true";
  }
  if (flag === undefined) {
    return true;
  }
  return flag === "true";
};

export const ADMIN_ACCESS_DENIED_MESSAGE = "This account does not have admin access.";

const readAllowedAdminUserIds = () => {
  const nextPublic = import.meta.env.NEXT_PUBLIC_ADMIN_ALLOWED_USER_IDS;
  if (typeof nextPublic === "string" && nextPublic.trim()) {
    return nextPublic;
  }

  const viteValue = import.meta.env.VITE_ADMIN_ALLOWED_USER_IDS;
  if (typeof viteValue === "string" && viteValue.trim()) {
    return viteValue;
  }

  return "";
};

export const getAllowedAdminUserIds = () =>
  Array.from(
    new Set(
      readAllowedAdminUserIds()
        .split(",")
        .map((value) => value.trim())
        .filter(Boolean),
    ),
  );

export const isAllowedAdminUserId = (userId: string | null | undefined) => {
  const normalizedUserId = (userId ?? "").trim();
  if (!normalizedUserId) {
    return false;
  }

  const allowedUserIds = getAllowedAdminUserIds();
  if (allowedUserIds.length === 0) {
    return false;
  }

  return allowedUserIds.includes(normalizedUserId);
};
