import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";

export type ColorTheme = "green" | "blue";

type ColorThemeContextValue = {
  colorTheme: ColorTheme;
  setColorTheme: (value: ColorTheme) => void;
};

const ColorThemeContext = createContext<ColorThemeContextValue | undefined>(undefined);

const COLOR_THEME_KEY = "color-theme";
const COLOR_THEME_CLASSES = ["theme-green", "theme-blue"];

export const ColorThemeProvider = ({ children }: { children: ReactNode }) => {
  const [colorTheme, setColorTheme] = useState<ColorTheme>("green");

  // Load saved palette on mount
  useEffect(() => {
    const saved = localStorage.getItem(COLOR_THEME_KEY);
    if (saved === "green" || saved === "blue") {
      setColorTheme(saved);
    }
  }, []);

  // Apply class to <html> and persist
  useEffect(() => {
    const root = document.documentElement;
    COLOR_THEME_CLASSES.forEach((cls) => root.classList.remove(cls));
    root.classList.add(`theme-${colorTheme}`);
    localStorage.setItem(COLOR_THEME_KEY, colorTheme);
  }, [colorTheme]);

  const value = useMemo(
    () => ({
      colorTheme,
      setColorTheme,
    }),
    [colorTheme]
  );

  return <ColorThemeContext.Provider value={value}>{children}</ColorThemeContext.Provider>;
};

export const useColorTheme = () => {
  const ctx = useContext(ColorThemeContext);
  if (!ctx) {
    throw new Error("useColorTheme must be used within a ColorThemeProvider");
  }
  return ctx;
};
