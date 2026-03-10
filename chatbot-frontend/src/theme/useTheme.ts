import { useContext } from "react";
import { ThemeContext, type ResolvedTheme, type ThemePreference } from "./ThemeProvider";

type UseThemeValue = {
  theme: ThemePreference;
  resolvedTheme: ResolvedTheme;
  setTheme: (theme: ThemePreference) => void;
};

export const useTheme = (): UseThemeValue => {
  const context = useContext(ThemeContext);
  if (!context) {
    throw new Error("useTheme must be used within ThemeProvider");
  }
  return context;
};

export type { ThemePreference, ResolvedTheme };
