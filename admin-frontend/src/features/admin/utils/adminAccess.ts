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
